"""
Antigravity Omni-Browser Bridge Server (Multi-Profile & Multi-Agent Safe Coordination v3.0)
Dual Architecture:
- WebSocket Server on port 8765: Connects to multiple Chrome Extensions across different profiles without overwriting sockets
- HTTP REST API Server on port 8766:
  * Hybrid Multi-Agent Coordination per Profile:
    - Isolated Agent Tab: Automatically opens a dedicated background tab per agent_id (zero overwrite of human/other-agent tabs)
    - Smart FIFO Queue & Lock:
      * silent mode: up to MAX_CONCURRENT_SILENT (2) agents concurrently on separate tabs; #3+ auto-wait in FIFO queue
      * normal mode: exclusive profile lock (MAX_CONCURRENT_NORMAL = 1); incoming agents auto-wait in FIFO queue
    - Anti-OOM Auto-Detach: Automatically sends cdp_detach on release / TTL expiry / tab close
    - 100% backward compatible with legacy /action callers without agent_id
"""

import asyncio
from collections import deque
import json
import uuid
import sys
import base64
import os
import time
from aiohttp import web
import websockets

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BRIDGE_VERSION = "3.0.0"
WS_PORT = 8765
HTTP_PORT = 8766

MAX_CONCURRENT_SILENT = 2
MAX_CONCURRENT_NORMAL = 1
DEFAULT_SESSION_TTL = 120.0
DEFAULT_WAIT_TIMEOUT = 120.0
REAPER_INTERVAL_SEC = 5.0

READ_ONLY_ACTIONS = {"get_tabs", "ping", "get_console_logs"}
PASSTHROUGH_UTILITY_ACTIONS = {"cdp_detach", "detach_debugger", "reload_extension"}

ws_registry = {}
tab_to_ws = {}
pending_responses = {}
_last_global_probe_ts = 0.0

# Multi-Agent Coordination State
profile_coordinators = {}  # canonical_profile -> ProfileCoordinator
tab_owners = {}            # tab_id (int) -> (canonical_profile, agent_id)


def _canonical_profile_key(profile_name: str) -> str:
    return (str(profile_name or "default").strip().lower().replace("profile ", "") or "default")


class ProfileCoordinator:
    """Per-profile Hybrid Multi-Agent Coordinator: Isolated Tabs + Strict FIFO Queue."""

    def __init__(self, profile_key: str):
        self.profile_key = profile_key
        self.cond = asyncio.Condition()
        self.active = {}       # agent_id -> session dict
        self.wait_queue = deque()  # deque of {"ticket", "agent_id", "mode", "enqueued_at"}

    def _can_grant_locked(self, agent_id: str, mode: str, ticket: str | None) -> bool:
        # 1. Existing active agent refreshing or upgrading
        if agent_id in self.active:
            cur_mode = self.active[agent_id]["mode"]
            if mode == "silent" or cur_mode == "normal":
                return True
            # Upgrading silent -> normal requires no other active agents
            return len(self.active) == 1

        # 2. Strict FIFO fairness: if queue has entries, only the head ticket can proceed
        if self.wait_queue and self.wait_queue[0]["ticket"] != ticket:
            return False

        # 3. Concurrency limits
        if mode == "normal":
            return len(self.active) == 0
        # silent mode: no active normal agent, and below MAX_CONCURRENT_SILENT
        has_normal = any(s["mode"] == "normal" for s in self.active.values())
        if has_normal:
            return False
        return len(self.active) < MAX_CONCURRENT_SILENT

    def _remove_ticket_locked(self, ticket: str):
        for idx, item in enumerate(self.wait_queue):
            if item["ticket"] == ticket:
                del self.wait_queue[idx]
                break

    def _collect_expired_locked(self, now: float) -> list:
        expired = []
        for aid, sess in list(self.active.items()):
            ttl = float(sess.get("ttl") or DEFAULT_SESSION_TTL)
            if now - float(sess.get("last_active_ts") or 0.0) > ttl:
                expired.append(self.active.pop(aid))
        return expired

    async def _cleanup_detached_sessions(self, sessions: list, close_tab: bool = False):
        for sess in sessions:
            tid = sess.get("tab_id")
            ws = sess.get("ws")
            if tid is not None:
                owner = tab_owners.get(tid)
                if owner and owner[1] == sess.get("agent_id"):
                    tab_owners.pop(tid, None)
            if tid is not None and ws in ws_registry:
                try:
                    if close_tab:
                        await _send_ws_request(ws, {"action": "close_tab", "tabId": tid}, timeout=5.0)
                    else:
                        await _send_ws_request(ws, {"action": "cdp_detach", "tabId": tid}, timeout=5.0)
                except Exception:
                    pass

    async def reap_expired(self) -> int:
        now = time.time()
        async with self.cond:
            expired = self._collect_expired_locked(now)
            if expired:
                self.cond.notify_all()
        if expired:
            print(f"  [Coordinator:{self.profile_key}] ⏱️ Auto-expired {len(expired)} idle session(s): {[s['agent_id'] for s in expired]}")
            await self._cleanup_detached_sessions(expired, close_tab=False)
        return len(expired)

    async def acquire(
        self,
        agent_id: str,
        mode: str,
        ws,
        profile_name: str,
        wait_timeout: float = DEFAULT_WAIT_TIMEOUT,
        ttl: float = DEFAULT_SESSION_TTL,
        url: str | None = None,
        new_tab: bool = False,
    ) -> dict:
        mode = "normal" if str(mode).lower() == "normal" else "silent"
        wait_timeout = max(1.0, float(wait_timeout or DEFAULT_WAIT_TIMEOUT))
        ttl = max(10.0, float(ttl or DEFAULT_SESSION_TTL))
        start_ts = time.time()
        deadline = start_ts + wait_timeout
        ticket = str(uuid.uuid4())[:8]

        reused_tab = False
        need_open_tab = False
        existing_tab_id = None
        expired_to_clean = []

        async with self.cond:
            expired_to_clean = self._collect_expired_locked(time.time())
            if expired_to_clean:
                self.cond.notify_all()

            already_active = agent_id in self.active
            if not already_active:
                self.wait_queue.append({
                    "ticket": ticket,
                    "agent_id": agent_id,
                    "mode": mode,
                    "enqueued_at": start_ts,
                })

            while not self._can_grant_locked(agent_id, mode, ticket if not already_active else None):
                remaining = deadline - time.time()
                if remaining <= 0:
                    if not already_active:
                        self._remove_ticket_locked(ticket)
                        self.cond.notify_all()
                    return {
                        "status": "error",
                        "code": "QUEUE_TIMEOUT",
                        "error": f"Hết thời gian chờ ({wait_timeout:.0f}s) hàng đợi trên profile '{profile_name}'. Agent đang giữ slot: {list(self.active.keys())}",
                        "profile": profile_name,
                        "agent_id": agent_id,
                        "active_agents": list(self.active.keys()),
                        "waiting_count": len(self.wait_queue),
                    }
                try:
                    await asyncio.wait_for(self.cond.wait(), timeout=min(remaining, 2.0))
                except asyncio.TimeoutError:
                    # Periodically re-check TTL expiration while waiting
                    exp = self._collect_expired_locked(time.time())
                    if exp:
                        expired_to_clean.extend(exp)
                        self.cond.notify_all()

            if not already_active:
                self._remove_ticket_locked(ticket)

            now = time.time()
            if agent_id in self.active:
                sess = self.active[agent_id]
                sess["mode"] = mode
                sess["last_active_ts"] = now
                sess["ttl"] = ttl
                sess["ws"] = ws
                existing_tab_id = sess.get("tab_id")
                if new_tab or existing_tab_id is None:
                    need_open_tab = True
                else:
                    reused_tab = True
            else:
                self.active[agent_id] = {
                    "agent_id": agent_id,
                    "mode": mode,
                    "tab_id": None,
                    "profile": profile_name,
                    "acquired_at": now,
                    "last_active_ts": now,
                    "ttl": ttl,
                    "ws": ws,
                }
                need_open_tab = True

            # Wake next waiter in case a 2nd silent slot is also open
            self.cond.notify_all()

        if expired_to_clean:
            asyncio.create_task(self._cleanup_detached_sessions(expired_to_clean, close_tab=False))

        waited_sec = round(time.time() - start_ts, 2)

        if need_open_tab:
            target_url = url or "about:blank"
            open_cmd = {
                "action": "open_tab",
                "url": target_url,
                "active": (mode == "normal"),
                "mode": mode,
                "wait": bool(url and str(url).startswith(("http://", "https://"))),
                "timeout": 30000,
            }
            open_res = await _send_ws_request(ws, open_cmd, timeout=35.0)
            if open_res.get("status") != "ok" or not open_res.get("tabId"):
                # Rollback slot if we were freshly acquired
                async with self.cond:
                    cur = self.active.get(agent_id)
                    if cur and cur.get("tab_id") is None:
                        self.active.pop(agent_id, None)
                        self.cond.notify_all()
                return {
                    "status": "error",
                    "code": "OPEN_TAB_FAILED",
                    "error": f"Không mở được tab riêng cho agent '{agent_id}': {open_res.get('error', 'Unknown error')}",
                    "profile": profile_name,
                    "agent_id": agent_id,
                }

            new_tid = open_res["tabId"]
            # If replacing an old tab on new_tab=True, release old tab ownership
            if existing_tab_id is not None and existing_tab_id != new_tid:
                old_owner = tab_owners.get(existing_tab_id)
                if old_owner and old_owner[1] == agent_id:
                    tab_owners.pop(existing_tab_id, None)

            async with self.cond:
                if agent_id in self.active:
                    self.active[agent_id]["tab_id"] = new_tid
                    self.active[agent_id]["last_active_ts"] = time.time()
            tab_owners[new_tid] = (self.profile_key, agent_id)
            tab_to_ws[new_tid] = ws

            print(
                f"  [Coordinator:{self.profile_key}] 🔒 ACQUIRED agent='{agent_id}' mode='{mode}' "
                f"tab=#{new_tid} waited={waited_sec}s active={len(self.active)} waiting={len(self.wait_queue)}"
            )
            return {
                "status": "ok",
                "profile": profile_name,
                "agent_id": agent_id,
                "mode": mode,
                "tabId": new_tid,
                "url": open_res.get("url", target_url),
                "title": open_res.get("title", ""),
                "reused_tab": False,
                "waited_sec": waited_sec,
                "active_agents": len(self.active),
                "waiting_count": len(self.wait_queue),
            }

        return {
            "status": "ok",
            "profile": profile_name,
            "agent_id": agent_id,
            "mode": mode,
            "tabId": existing_tab_id,
            "reused_tab": reused_tab,
            "waited_sec": waited_sec,
            "active_agents": len(self.active),
            "waiting_count": len(self.wait_queue),
        }

    async def release(self, agent_id: str, close_tab: bool = False, detach: bool = True) -> dict:
        async with self.cond:
            sess = self.active.pop(agent_id, None)
            self.cond.notify_all()

        if not sess:
            return {
                "status": "ok",
                "released": False,
                "agent_id": agent_id,
                "profile": self.profile_key,
                "message": "Agent không giữ khóa nào trên profile này",
            }

        tid = sess.get("tab_id")
        if tid is not None:
            owner = tab_owners.get(tid)
            if owner and owner[1] == agent_id:
                tab_owners.pop(tid, None)

        if detach or close_tab:
            await self._cleanup_detached_sessions([sess], close_tab=close_tab)

        print(
            f"  [Coordinator:{self.profile_key}] 🔓 RELEASED agent='{agent_id}' tab=#{tid} "
            f"close_tab={close_tab} detach={detach} active={len(self.active)} waiting={len(self.wait_queue)}"
        )
        return {
            "status": "ok",
            "released": True,
            "agent_id": agent_id,
            "profile": sess.get("profile") or self.profile_key,
            "tabId": tid,
            "closed_tab": close_tab,
            "detached": bool(detach or close_tab),
            "active_agents": len(self.active),
            "waiting_count": len(self.wait_queue),
        }

    async def on_tab_closed(self, tab_id: int):
        async with self.cond:
            for sess in self.active.values():
                if sess.get("tab_id") == tab_id:
                    sess["tab_id"] = None

    async def on_ws_disconnected(self, ws):
        async with self.cond:
            removed = []
            for aid, sess in list(self.active.items()):
                if sess.get("ws") == ws:
                    removed.append(self.active.pop(aid))
            if removed:
                self.cond.notify_all()
        for sess in removed:
            tid = sess.get("tab_id")
            if tid is not None:
                tab_owners.pop(tid, None)

    def snapshot(self) -> dict:
        now = time.time()
        return {
            "profile": self.profile_key,
            "active": [
                {
                    "agent_id": s["agent_id"],
                    "mode": s["mode"],
                    "tabId": s["tab_id"],
                    "idle_sec": round(now - float(s["last_active_ts"]), 1),
                    "ttl": s["ttl"],
                }
                for s in self.active.values()
            ],
            "waiting": [
                {
                    "position": idx + 1,
                    "agent_id": w["agent_id"],
                    "mode": w["mode"],
                    "wait_sec": round(now - float(w["enqueued_at"]), 1),
                }
                for idx, w in enumerate(self.wait_queue)
            ],
        }


def _get_coordinator(profile_name: str) -> ProfileCoordinator:
    key = _canonical_profile_key(profile_name)
    coord = profile_coordinators.get(key)
    if coord is None:
        coord = ProfileCoordinator(key)
        profile_coordinators[key] = coord
    return coord


async def _session_reaper_loop():
    while True:
        await asyncio.sleep(REAPER_INTERVAL_SEC)
        for coord in list(profile_coordinators.values()):
            try:
                await coord.reap_expired()
            except Exception as e:
                print(f"  [Reaper] Error on {coord.profile_key}: {e}")


def _load_custom_profile_map() -> dict:
    map_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_map.json")
    if os.path.exists(map_file):
        try:
            with open(map_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _infer_profile_from_meta(declared: str, email: str, tabs: list) -> str:
    em = (email or "").lower().strip()
    custom_map = _load_custom_profile_map()
    for key_sub, prof_name in (custom_map.get("email_map") or {}).items():
        if key_sub.lower() in em:
            return str(prof_name)

    for t in (tabs or []):
        u = str((t or {}).get("url") or "").lower()
        title = str((t or {}).get("title") or "").lower()
        for url_sub, prof_name in (custom_map.get("url_map") or {}).items():
            if url_sub.lower() in u or url_sub.lower() in title:
                return str(prof_name)

    dec = (declared or "default").strip() or "default"
    return dec


async def _send_ws_request(ws, cmd_dict: dict, timeout: float = 8.0) -> dict:
    req_id = str(uuid.uuid4())
    payload = dict(cmd_dict)
    payload["id"] = req_id
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    pending_responses[req_id] = fut
    try:
        await ws.send(json.dumps(payload))
        res = await asyncio.wait_for(fut, timeout=timeout)
        return res if isinstance(res, dict) else {"status": "error", "error": "Invalid response"}
    except asyncio.TimeoutError:
        return {"status": "error", "error": f"Timeout after {timeout}s"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
    finally:
        pending_responses.pop(req_id, None)


async def _probe_single_ws(ws, timeout: float = 3.0):
    if ws not in ws_registry:
        return
    res = await _send_ws_request(ws, {"action": "get_tabs"}, timeout=timeout)
    if res.get("status") == "ok" and ws in ws_registry:
        tabs = res.get("tabs") or []
        meta = ws_registry[ws]
        meta["tabs"] = tabs
        meta["last_probe_ts"] = time.time()
        if res.get("email"):
            meta["email"] = res.get("email")
        if res.get("profile") and res.get("profile") != "default":
            meta["declared_profile"] = res.get("profile")
        for t in tabs:
            tid = t.get("id")
            if tid is not None:
                tab_to_ws[tid] = ws
        inferred = _infer_profile_from_meta(meta.get("declared_profile"), meta.get("email"), tabs)
        if inferred == "67" and len(tabs) == 0 and not meta.get("email"):
            inferred = "default_headless"
        meta["inferred_profile"] = inferred


async def _probe_all_ws(timeout: float = 2.5, force: bool = False):
    global _last_global_probe_ts
    now = time.time()
    if not force and (now - _last_global_probe_ts < 3.0):
        return
    _last_global_probe_ts = now
    sockets = list(ws_registry.keys())
    if not sockets:
        return
    await asyncio.gather(*(_probe_single_ws(ws, timeout=timeout) for ws in sockets), return_exceptions=True)


def _get_active_profile_names() -> list:
    names = []
    for ws, meta in list(ws_registry.items()):
        inf = meta.get("inferred_profile") or meta.get("declared_profile") or "default"
        dec = meta.get("declared_profile") or "default"
        if inf == "default_headless":
            continue
        if inf not in names:
            names.append(inf)
        if dec != "default" and dec not in names and not (dec == "67" and len(meta.get("tabs") or []) == 0):
            names.append(dec)
    return names


def _select_best_ws(target_profile=None, tab_id=None):
    if not ws_registry:
        return None, None

    if tab_id is not None and tab_id in tab_to_ws:
        ws = tab_to_ws.get(tab_id)
        if ws in ws_registry:
            meta = ws_registry[ws]
            return ws, (meta.get("inferred_profile") or meta.get("declared_profile") or "default")

    tp = str(target_profile or "").strip().lower().replace("profile ", "")
    if tp in ("agent_profile", ""):
        tp = "default"

    # 1. Exact match on inferred_profile or conn_id
    for ws, meta in list(ws_registry.items()):
        inf = str(meta.get("inferred_profile") or "").lower().replace("profile ", "")
        cid = str(meta.get("conn_id") or "").lower()
        tabs = meta.get("tabs") or []
        if (inf == tp or cid == tp) and (len(tabs) > 0 or tp != "67"):
            return ws, (meta.get("inferred_profile") or tp)

    # 2. Exact match on declared_profile
    for ws, meta in list(ws_registry.items()):
        dec = str(meta.get("declared_profile") or "").lower().replace("profile ", "")
        tabs = meta.get("tabs") or []
        if dec == tp and (len(tabs) > 0 or tp != "67"):
            return ws, (meta.get("inferred_profile") or dec)

    # 3. Substring match on email ONLY when tp has at least 4 characters
    if len(tp) >= 4:
        for ws, meta in list(ws_registry.items()):
            em = str(meta.get("email") or "").lower()
            tabs = meta.get("tabs") or []
            if tp in em and len(tabs) > 0:
                return ws, (meta.get("inferred_profile") or tp)

    if tp == "default":
        for ws, meta in list(ws_registry.items()):
            inf = str(meta.get("inferred_profile") or "default").lower()
            if len(meta.get("tabs") or []) > 0:
                return ws, inf

    return None, None


async def _resolve_target_ws(target_profile=None, tab_id=None):
    if not ws_registry:
        return None, None
    if tab_id is not None and tab_id not in tab_to_ws:
        await _probe_all_ws(timeout=2.5, force=True)
    target_ws, target_name = _select_best_ws(target_profile=target_profile, tab_id=tab_id)
    if not target_ws:
        await _probe_all_ws(timeout=2.5, force=True)
        target_ws, target_name = _select_best_ws(target_profile=target_profile, tab_id=tab_id)
    return target_ws, target_name


async def ws_handler(websocket):
    conn_id = str(uuid.uuid4())[:8]
    ws_registry[websocket] = {
        "conn_id": conn_id,
        "declared_profile": "default",
        "inferred_profile": "default",
        "email": "",
        "version": "unknown",
        "tabs": [],
        "last_probe_ts": 0.0,
    }
    print(f"\n[+] 🟢 Chrome Extension [{conn_id}] connected from {websocket.remote_address}!")

    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                mtype = data.get("type")

                if mtype in ["HELLO", "SET_PROFILE", "HEARTBEAT"]:
                    meta = ws_registry.get(websocket)
                    if meta is not None:
                        prof = (data.get("profile") or meta.get("declared_profile") or "default").strip() or "default"
                        meta["declared_profile"] = prof
                        if data.get("email"):
                            meta["email"] = data.get("email")
                        if data.get("version"):
                            meta["version"] = str(data.get("version"))
                        if mtype in ["HELLO", "SET_PROFILE"]:
                            sample_urls = [{"url": u} for u in (data.get("sampleUrls") or [])]
                            meta["inferred_profile"] = _infer_profile_from_meta(prof, meta.get("email"), sample_urls or meta.get("tabs"))
                            asyncio.create_task(_probe_single_ws(websocket))
                            print(
                                f"  [Profile Registered] [{conn_id}] v{meta['version']} "
                                f"declared='{prof}' inferred='{meta['inferred_profile']}' (Active: {_get_active_profile_names()})"
                            )
                elif mtype == "TAB_CLOSED":
                    closed_tid = data.get("tabId")
                    if closed_tid is not None:
                        tab_to_ws.pop(closed_tid, None)
                        owner = tab_owners.pop(closed_tid, None)
                        if owner:
                            coord = profile_coordinators.get(owner[0])
                            if coord:
                                asyncio.create_task(coord.on_tab_closed(closed_tid))

                req_id = data.get("id")
                if req_id and req_id in pending_responses:
                    fut = pending_responses.get(req_id)
                    if fut and not fut.done():
                        fut.set_result(data)
                elif mtype == "HEARTBEAT":
                    await websocket.send(json.dumps({"type": "HEARTBEAT_ACK"}))
                elif mtype == "CONSOLE_LOG":
                    print(f"  [Console ({conn_id}) ({data.get('level')})] {data.get('text')}")
            except Exception as e:
                print(f"[-] Error processing message from extension [{conn_id}]: {e}")
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        ws_registry.pop(websocket, None)
        for tid, owner_ws in list(tab_to_ws.items()):
            if owner_ws == websocket:
                tab_to_ws.pop(tid, None)
        for coord in list(profile_coordinators.values()):
            await coord.on_ws_disconnected(websocket)
        print(f"\n[-] 🔴 Chrome Extension [{conn_id}] disconnected. (Remaining: {_get_active_profile_names()})")


async def send_command_to_extension(command_dict, target_profile=None, timeout=60):
    if not ws_registry:
        return {
            "status": "error",
            "error": "Chưa có Profile Chrome nào kết nối! Vui lòng mở Chrome có cài Extension.",
        }

    action = command_dict.get("action")
    tab_id = command_dict.get("tabId")

    target_ws, target_name = await _resolve_target_ws(target_profile=target_profile, tab_id=tab_id)
    if not target_ws:
        return {
            "status": "error",
            "error": f"Không tìm thấy profile '{target_profile}'. Các profile đang kết nối: {_get_active_profile_names()}",
        }

    if action == "get_tabs":
        await _probe_single_ws(target_ws, timeout=3.0)
        meta = ws_registry.get(target_ws) or {}
        enriched_tabs = []
        for t in (meta.get("tabs") or []):
            t_copy = dict(t)
            owner = tab_owners.get(t.get("id"))
            if owner:
                t_copy["owner_agent"] = owner[1]
            enriched_tabs.append(t_copy)
        return {
            "status": "ok",
            "tabs": enriched_tabs,
            "profile": meta.get("inferred_profile") or target_name,
        }

    res = await _send_ws_request(target_ws, command_dict, timeout=timeout)
    res["profile"] = target_name
    return res


async def http_status(request):
    await _probe_all_ws(timeout=2.0, force=False)
    conns = []
    for ws, meta in list(ws_registry.items()):
        tabs = meta.get("tabs") or []
        conns.append({
            "conn_id": meta.get("conn_id"),
            "declared_profile": meta.get("declared_profile"),
            "inferred_profile": meta.get("inferred_profile"),
            "email": meta.get("email", ""),
            "extension_version": meta.get("version", "unknown"),
            "tab_count": len(tabs),
            "urls": [t.get("url", "") for t in tabs[:5]],
        })
    active_profs = _get_active_profile_names()
    active_sessions = sum(len(c.active) for c in profile_coordinators.values())
    waiting_agents = sum(len(c.wait_queue) for c in profile_coordinators.values())
    return web.json_response({
        "status": "ok",
        "version": BRIDGE_VERSION,
        "extension_connected": len(active_profs) > 0,
        "active_profiles": active_profs,
        "connections": conns,
        "locks_summary": {
            "active_sessions": active_sessions,
            "waiting_agents": waiting_agents,
            "max_concurrent_silent": MAX_CONCURRENT_SILENT,
            "max_concurrent_normal": MAX_CONCURRENT_NORMAL,
        },
        "ws_port": WS_PORT,
        "http_port": HTTP_PORT,
    })


async def http_profiles(request):
    await _probe_all_ws(timeout=2.0, force=False)
    return web.json_response({
        "status": "ok",
        "profiles": _get_active_profile_names(),
    })


async def http_locks(request):
    profiles_state = {}
    for key, coord in list(profile_coordinators.items()):
        snap = coord.snapshot()
        if snap["active"] or snap["waiting"]:
            profiles_state[key] = snap
    return web.json_response({
        "status": "ok",
        "version": BRIDGE_VERSION,
        "limits": {
            "max_concurrent_silent": MAX_CONCURRENT_SILENT,
            "max_concurrent_normal": MAX_CONCURRENT_NORMAL,
            "default_ttl_sec": DEFAULT_SESSION_TTL,
            "default_wait_timeout_sec": DEFAULT_WAIT_TIMEOUT,
        },
        "profiles": profiles_state,
        "tab_owners": {str(tid): {"profile": p, "agent_id": a} for tid, (p, a) in tab_owners.items()},
    })


async def http_session_acquire(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"status": "error", "error": "Invalid JSON body"}, status=400)

    agent_id = str(body.get("agent_id") or "").strip()
    if not agent_id:
        return web.json_response({"status": "error", "error": "Thiếu agent_id!"}, status=400)

    target_profile = body.get("profile")
    mode = body.get("mode", "silent")
    url = body.get("url")
    new_tab = bool(body.get("new_tab", False))
    wait_timeout = float(body.get("wait_timeout", DEFAULT_WAIT_TIMEOUT))
    ttl = float(body.get("ttl", DEFAULT_SESSION_TTL))

    target_ws, target_name = await _resolve_target_ws(target_profile=target_profile)
    if not target_ws:
        return web.json_response({
            "status": "error",
            "error": f"Không tìm thấy profile '{target_profile}'. Các profile đang kết nối: {_get_active_profile_names()}",
        }, status=404)

    coord = _get_coordinator(target_name)
    res = await coord.acquire(
        agent_id=agent_id,
        mode=mode,
        ws=target_ws,
        profile_name=target_name,
        wait_timeout=wait_timeout,
        ttl=ttl,
        url=url,
        new_tab=new_tab,
    )
    status_code = 200 if res.get("status") == "ok" else (408 if res.get("code") == "QUEUE_TIMEOUT" else 500)
    return web.json_response(res, status=status_code)


async def http_session_release(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"status": "error", "error": "Invalid JSON body"}, status=400)

    agent_id = str(body.get("agent_id") or "").strip()
    if not agent_id:
        return web.json_response({"status": "error", "error": "Thiếu agent_id!"}, status=400)

    target_profile = body.get("profile")
    close_tab = bool(body.get("close_tab", False))
    detach = bool(body.get("detach", True))

    if target_profile:
        target_ws, target_name = await _resolve_target_ws(target_profile=target_profile)
        key = _canonical_profile_key(target_name or target_profile)
        coord = profile_coordinators.get(key)
        if not coord:
            return web.json_response({"status": "ok", "released": False, "agent_id": agent_id, "profile": key})
        res = await coord.release(agent_id=agent_id, close_tab=close_tab, detach=detach)
        return web.json_response(res)

    # Release across all profiles if profile not specified
    released_list = []
    for coord in list(profile_coordinators.values()):
        if agent_id in coord.active:
            released_list.append(await coord.release(agent_id=agent_id, close_tab=close_tab, detach=detach))
    return web.json_response({
        "status": "ok",
        "released": len(released_list) > 0,
        "agent_id": agent_id,
        "details": released_list,
    })


async def http_action(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"status": "error", "error": "Invalid JSON body"}, status=400)

    action = body.get("action")
    timeout = body.get("timeout", 60)
    target_profile = body.get("profile")
    agent_id = str(body.get("agent_id") or "").strip() or None
    mode = str(body.get("mode") or "silent").lower()
    explicit_tab_id = body.get("tabId")
    force = bool(body.get("force", False))
    wait_timeout = float(body.get("wait_timeout", DEFAULT_WAIT_TIMEOUT))
    ttl = float(body.get("ttl", DEFAULT_SESSION_TTL))

    # 1. Tab Ownership Guard (blocks cross-agent tab overwrite even for legacy callers)
    if explicit_tab_id is not None and action not in READ_ONLY_ACTIONS and not force:
        owner = tab_owners.get(explicit_tab_id)
        if owner and owner[1] != agent_id:
            return web.json_response({
                "status": "error",
                "code": "TAB_OWNED_BY_OTHER_AGENT",
                "error": (
                    f"Tab #{explicit_tab_id} đang thuộc quyền điều khiển của agent '{owner[1]}' "
                    f"(profile '{owner[0]}'). Cấm ghi đè tab của agent khác! Hãy truyền agent_id riêng để mở tab mới."
                ),
                "owner_agent": owner[1],
                "tabId": explicit_tab_id,
            }, status=409)

    if action == "upload_file" and "filePath" in body:
        file_path = body["filePath"]
        if not os.path.exists(file_path):
            return web.json_response({"status": "error", "error": f"Local file not found: {file_path}"})
        with open(file_path, "rb") as f:
            file_bytes = f.read()
        body["fileData"] = base64.b64encode(file_bytes).decode("utf-8")
        body["fileName"] = os.path.basename(file_path)

    # 2. Managed Multi-Agent Flow (when agent_id is provided)
    if agent_id and action not in READ_ONLY_ACTIONS and action not in PASSTHROUGH_UTILITY_ACTIONS:
        target_ws, target_name = await _resolve_target_ws(target_profile=target_profile, tab_id=explicit_tab_id)
        if not target_ws:
            return web.json_response({
                "status": "error",
                "error": f"Không tìm thấy profile '{target_profile}'. Các profile đang kết nối: {_get_active_profile_names()}",
            })

        coord = _get_coordinator(target_name)
        had_session_before = agent_id in coord.active and coord.active[agent_id].get("tab_id") is not None

        # Smart optimization: if first command is navigate/goto with no active tab yet, open dedicated tab directly at URL!
        if action in ("navigate", "goto") and not had_session_before and explicit_tab_id is None:
            acq = await coord.acquire(
                agent_id=agent_id,
                mode=mode,
                ws=target_ws,
                profile_name=target_name,
                wait_timeout=wait_timeout,
                ttl=ttl,
                url=body.get("url"),
                new_tab=False,
            )
            if acq.get("status") != "ok":
                return web.json_response(acq, status=408 if acq.get("code") == "QUEUE_TIMEOUT" else 500)
            acq["auto_acquired"] = True
            return web.json_response(acq)

        # Ensure slot & isolated tab before running action
        if action != "close_tab":
            acq = await coord.acquire(
                agent_id=agent_id,
                mode=mode,
                ws=target_ws,
                profile_name=target_name,
                wait_timeout=wait_timeout,
                ttl=ttl,
                url=None,
                new_tab=False,
            )
            if acq.get("status") != "ok":
                return web.json_response(acq, status=408 if acq.get("code") == "QUEUE_TIMEOUT" else 500)

            owned_tid = acq.get("tabId")
            if explicit_tab_id is None and owned_tid is not None:
                body["tabId"] = owned_tid
            if "active" not in body:
                body["active"] = (mode == "normal")
            body["mode"] = mode

            res = await _send_ws_request(target_ws, body, timeout=timeout)
            res["profile"] = target_name
            res["agent_id"] = agent_id
            res["tabId"] = body.get("tabId")
            return web.json_response(res)
        else:
            # close_tab for managed agent: close owned tab and clear pointer
            sess = coord.active.get(agent_id)
            tid_to_close = explicit_tab_id or (sess.get("tab_id") if sess else None)
            if tid_to_close is None:
                return web.json_response({"status": "error", "error": "Không có tabId để đóng"})
            body["tabId"] = tid_to_close
            res = await _send_ws_request(target_ws, body, timeout=timeout)
            tab_owners.pop(tid_to_close, None)
            await coord.on_tab_closed(tid_to_close)
            res["profile"] = target_name
            res["agent_id"] = agent_id
            return web.json_response(res)

    # 3. Legacy / Read-only Flow (100% backward compatible)
    res = await send_command_to_extension(body, target_profile=target_profile, timeout=timeout)
    return web.json_response(res)


async def start_http_server():
    app = web.Application(client_max_size=50 * 1024 * 1024)
    app.router.add_get("/status", http_status)
    app.router.add_get("/profiles", http_profiles)
    app.router.add_get("/locks", http_locks)
    app.router.add_post("/session/acquire", http_session_acquire)
    app.router.add_post("/session/release", http_session_release)
    app.router.add_post("/action", http_action)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", HTTP_PORT)
    await site.start()
    print(f"[+] 🌐 HTTP REST API listening on http://127.0.0.1:{HTTP_PORT}")


async def main():
    print("=" * 78)
    print(f"⚡ ANTIGRAVITY OMNI-BROWSER BRIDGE SERVER v{BRIDGE_VERSION} (MULTI-AGENT SAFE)")
    print(f"• WebSocket Server : ws://127.0.0.1:{WS_PORT} (Chrome Extensions)")
    print(f"• HTTP REST API    : http://127.0.0.1:{HTTP_PORT} (/status /profiles /locks /session/* /action)")
    print(f"• Concurrency Lock : silent max={MAX_CONCURRENT_SILENT} tabs | normal max={MAX_CONCURRENT_NORMAL} (FIFO Queue)")
    print("=" * 78)

    await start_http_server()
    asyncio.create_task(_session_reaper_loop())

    async with websockets.serve(
        ws_handler,
        "127.0.0.1",
        WS_PORT,
        max_size=50 * 1024 * 1024,
        compression=None,
    ):
        print(f"[+] 🚀 WebSocket Server listening on ws://127.0.0.1:{WS_PORT}")
        print("[*] Sẵn sàng! Chờ kết nối từ các Chrome Profiles...")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[*] Server stopped.")
