#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
suno_zero_quota_downloader.py — Tool Tự Động Tải Nhạc Suno 0 Lượt Tải (0/60 Quota, v2.1.0)
Thuộc Team 17 (team-ai-music-factory), dùng chung cho mọi Team Kênh.

Cơ chế an toàn (Omni-Browser Controller v3.0):
  1. Đăng ký phiên Agent độc lập (--agent suno0q_dl_bot --mode silent) -> tự mở TAB NỀN RIÊNG,
     KHÔNG đè tab người dùng hay Agent khác, tự xếp hàng đợi FIFO nếu profile bận.
  2. Chuỗi nguồn tải ngoài tự động (0/60 lượt Suno):
     - Nguồn chính:  https://masteraudio.pro/tools/suno-downloader (WAV 24-bit, M4A, MP3 320)
     - Dự phòng 1:   https://sunodownload.io/
     - Dự phòng 2:   https://suno-down.com/
     Nếu toàn bộ nguồn ngoài lỗi -> DỪNG LẠI (KHÔNG tự tải trực tiếp trên suno.com):
       * Nhạc nền BGM / không lời -> chuyển sang Google Flow Music (https://www.flowmusic.app/)
       * Nhạc có lời (Vocal)      -> hỏi người dùng thật trước khi dùng lượt tải chính chủ Suno.
  3. Tôn trọng ranh giới chống bot: gặp CAPTCHA/Turnstile sẽ dừng báo người dùng xử lý.
  4. Gom thư mục logic 2 ngăn khớp tên 1-1:
       <out_dir>/01_Nhac_Audio/<TenBai>_<id8>.<ext>
       <out_dir>/02_Ho_So_Phap_Ly/<TenBai>_<id8>/00..06_*
       <out_dir>/00_MUC_LUC_BAI_HAT.html
"""

import argparse
import hashlib
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BRIDGE_URL = "http://127.0.0.1:8766"
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

PROVIDERS = {
    "masteraudio": {
        "id": "masteraudio",
        "label": "MasterAudio.pro",
        "url": "https://masteraudio.pro/tools/suno-downloader",
        "input_selector": "input[type='text']",
        "fetch_text": "Fetch Song",
        "format_buttons": {"wav": "WAV", "mp3": "MP3 320", "original": "M4A"},
    },
    "sunodownload": {
        "id": "sunodownload",
        "label": "SunoDownload.io",
        "url": "https://sunodownload.io/",
        "input_selector": "input[type='url']",
        "fetch_text": "Download",
        "format_buttons": {"wav": "WAV", "mp3": "MP3", "original": "M4A"},
    },
    "sunodown": {
        "id": "sunodown",
        "label": "Suno-Down.com",
        "url": "https://suno-down.com/",
        "input_selector": "input",
        "fetch_text": "Download",
        "format_buttons": {"wav": "WAV", "mp3": "MP3", "original": "M4A"},
    },
}
AUTO_PROVIDER_ORDER = ["masteraudio", "sunodownload", "sunodown"]

FORMAT_EXTS = {
    "wav": (".wav",),
    "mp3": (".mp3",),
    "original": (".m4a", ".mp3", ".ogg", ".opus", ".aac", ".wav"),
}

UI_HEADING_BLACKLIST = (
    "suno song url",
    "suno downloader",
    "recent downloads",
    "bulk download",
    "master audio pro",
    "free unlimited",
)


def bridge_post(path: str, payload: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(
        f"{BRIDGE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"status": "error", "error": f"HTTP {e.code}: {e.reason}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_audio(path: str) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,bit_rate,size:stream=codec_name,sample_rate,channels",
        "-of", "json", path,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        return {"size_bytes": os.path.getsize(path), "note": "ffprobe not installed"}
    if r.returncode != 0:
        return {"error": r.stderr.strip()[:200], "size_bytes": os.path.getsize(path)}
    try:
        d = json.loads(r.stdout)
        fmt = d.get("format") or {}
        st = (d.get("streams") or [{}])[0]
        return {
            "codec": st.get("codec_name"),
            "sample_rate": int(st["sample_rate"]) if st.get("sample_rate") else None,
            "channels": st.get("channels"),
            "duration_sec": round(float(fmt.get("duration") or 0), 3),
            "bit_rate": int(fmt["bit_rate"]) if fmt.get("bit_rate") else None,
            "size_bytes": int(fmt.get("size") or os.path.getsize(path)),
        }
    except Exception as e:
        return {"error": str(e)}


def sanitize_slug(raw: str) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(raw or ""))
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:96] or "suno_track"


def clean_base_filename(filename: str) -> str:
    base = os.path.basename(filename or "suno_track.wav")
    base = re.sub(r"^MAP-", "", base, flags=re.I)
    base = re.sub(r"\s*-\s*(?:usesuno\.com|masteraudio\.pro)(?=\.[a-z0-9]+$)", "", base, flags=re.I)
    return base.strip()


def extract_suno_urls(single_urls: list[str], links_file: str | None) -> list[str]:
    raw_lines = list(single_urls or [])
    if links_file:
        with open(links_file, "r", encoding="utf-8-sig") as f:
            raw_lines.extend(f.readlines())
    seen = set()
    urls = []
    rx = re.compile(r"https?://suno\.com/(?:song|s)/[A-Za-z0-9_-]+")
    for line in raw_lines:
        for m in rx.findall(line):
            clean = m.rstrip("/")
            if clean not in seen:
                seen.add(clean)
                urls.append(clean)
    return urls


def wait_for_download(dl_dir: str, since_ts: float, exts: tuple[str, ...], timeout_sec: float = 90.0) -> str | None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        candidates = []
        try:
            for root, _dirs, files in os.walk(dl_dir):
                rel_depth = os.path.relpath(root, dl_dir).count(os.sep) if root != dl_dir else 0
                if rel_depth > 3:
                    continue
                for name in files:
                    low = name.lower()
                    if low.endswith((".crdownload", ".tmp", ".part")):
                        continue
                    if not low.endswith(exts):
                        continue
                    fp = os.path.join(root, name)
                    if not os.path.isfile(fp):
                        continue
                    mt = os.path.getmtime(fp)
                    if mt >= since_ts - 2.0:
                        candidates.append((mt, fp))
        except OSError:
            pass
        if candidates:
            candidates.sort(reverse=True)
            best = candidates[0][1]
            s1 = os.path.getsize(best)
            time.sleep(0.9)
            if os.path.exists(best) and os.path.getsize(best) == s1 and s1 > 10_000:
                return best
        time.sleep(1.2)
    return None


def download_one_song_via_provider(
    provider_id: str,
    profile: str,
    agent_id: str,
    tab_id: int,
    song_url: str,
    fmt: str,
    dl_dir: str,
    out_base_dir: str,
    wait_sec: float,
) -> dict:
    prov = PROVIDERS[provider_id]
    song_id = song_url.rstrip("/").split("/")[-1]
    print(f"[*] Đang tải [{fmt.upper()}] qua {prov['label']} (0/60 Suno quota): {song_url}", flush=True)

    sep = "&" if "?" in prov["url"] else "?"
    fresh_url = f"{prov['url']}{sep}t={int(time.time() * 1000)}"
    nav = bridge_post("/action", {
        "action": "navigate",
        "url": fresh_url,
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "active": False,
        "mode": "silent",
        "timeout": 30,
    })
    if nav.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Navigate failed: {nav.get('error')}"}
    time.sleep(1.5)

    typed = bridge_post("/action", {
        "action": "type",
        "selector": prov["input_selector"],
        "value": song_url,
        "clear": True,
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if typed.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Type URL failed: {typed.get('error')}"}
    time.sleep(0.5)

    clk_fetch = bridge_post("/action", {
        "action": "click",
        "text": prov["fetch_text"],
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if clk_fetch.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Click '{prov['fetch_text']}' failed: {clk_fetch.get('error')}"}

    target_btn = prov["format_buttons"][fmt]
    ready = False
    is_sunodl_dialog = (provider_id == "sunodownload")
    deadline = time.time() + 26.0
    while time.time() < deadline:
        time.sleep(1.5)
        if is_sunodl_dialog:
            dlg_dom = bridge_post("/action", {
                "action": "read_dom",
                "selector": "[role='dialog']",
                "profile": profile,
                "agent_id": agent_id,
                "tabId": tab_id,
                "mode": "silent",
            })
            dlg_txt = str(dlg_dom.get("text") or "").lower()
            if any(k in dlg_txt for k in ("verify you are human", "captcha", "turnstile")):
                return {
                    "url": song_url,
                    "song_id": song_id,
                    "provider": provider_id,
                    "status": "blocked_captcha",
                    "error": f"Phát hiện CAPTCHA trên {prov['label']} — vui lòng tự xác minh trên trình duyệt!",
                }
            if "download file" in dlg_txt and ("parsed successfully" in dlg_txt or "filename" in dlg_txt):
                ready = True
                break
        else:
            dom = bridge_post("/action", {
                "action": "read_dom",
                "profile": profile,
                "agent_id": agent_id,
                "tabId": tab_id,
                "mode": "silent",
            })
            btns = [str(b).strip() for b in (dom.get("buttons") or [])]
            joined = " | ".join(btns).lower()
            if any(k in joined for k in ("verify you are human", "captcha", "turnstile")):
                return {
                    "url": song_url,
                    "song_id": song_id,
                    "provider": provider_id,
                    "status": "blocked_captcha",
                    "error": f"Phát hiện CAPTCHA trên {prov['label']} — vui lòng tự xác minh trên trình duyệt!",
                }
            if any(target_btn.lower() in b.lower() and "bulk" not in b.lower() for b in btns):
                ready = True
                break

    if not ready:
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Không thấy nút/modal tải '{target_btn}' trên {prov['label']} sau 26s."}

    # Read clean song title before clicking download
    detected_title = ""
    if not is_sunodl_dialog:
        head_dom = bridge_post("/action", {
            "action": "read_dom",
            "selector": "h2,h3",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
        cand = str(head_dom.get("text") or "").strip()
        if cand and not any(bad in cand.lower() for bad in UI_HEADING_BLACKLIST):
            detected_title = cand

    since_ts = time.time()
    if is_sunodl_dialog:
        if fmt == "wav":
            bridge_post("/action", {
                "action": "type",
                "selector": "[role='dialog'] select#format",
                "value": "wav",
                "profile": profile,
                "agent_id": agent_id,
                "tabId": tab_id,
                "mode": "silent",
            })
            time.sleep(0.5)
        clk_fmt = bridge_post("/action", {
            "action": "click",
            "selector": "[role='dialog'] button.bg-gradient-to-r",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
        if clk_fmt.get("status") != "ok":
            clk_fmt = bridge_post("/action", {
                "action": "click",
                "selector": "[role='dialog'] form button:last-of-type",
                "profile": profile,
                "agent_id": agent_id,
                "tabId": tab_id,
                "mode": "silent",
            })
    else:
        clk_fmt = bridge_post("/action", {
            "action": "click",
            "text": target_btn,
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
    if clk_fmt.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Click '{target_btn}' failed: {clk_fmt.get('error')}"}

    downloaded = wait_for_download(dl_dir, since_ts=since_ts, exts=FORMAT_EXTS[fmt], timeout_sec=wait_sec)
    if not downloaded:
        return {"url": song_url, "song_id": song_id, "provider": provider_id, "status": "error", "error": f"Hết thời gian chờ ({wait_sec:.0f}s) file tải xong từ {prov['label']}"}

    # Logical folder layout: <out_base_dir>/01_Nhac_Audio/<TenBai>_<id8>.<ext>
    audio_dir = Path(os.path.abspath(out_base_dir)) / "01_Nhac_Audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(downloaded).suffix.lower() or (".m4a" if fmt == "original" else f".{fmt}")
    stem = sanitize_slug(detected_title) if detected_title else sanitize_slug(Path(clean_base_filename(downloaded)).stem)
    short_id = song_id[:8]
    final_name = f"{stem}_{short_id}{ext}" if short_id not in stem else f"{stem}{ext}"
    dst = audio_dir / final_name
    if os.path.abspath(downloaded) != str(dst):
        shutil.move(downloaded, str(dst))
    final_path = str(dst)

    info = probe_audio(final_path)
    digest = sha256_file(final_path)
    print(f"[+] ✅ TẢI XONG ({prov['label']}): {final_path} ({os.path.getsize(final_path)/1024**2:.2f} MB | {info.get('duration_sec')}s | {info.get('codec')} {info.get('sample_rate')}Hz)", flush=True)
    return {
        "url": song_url,
        "song_id": song_id,
        "title": detected_title or stem,
        "provider": provider_id,
        "status": "ok",
        "format_requested": fmt,
        "file_path": final_path,
        "sha256": digest,
        "ffprobe": info,
        "suno_quota_used": 0,
    }


def build_legal_viewer_html(summary_proof: dict, dispute_letter: str, lyrics_text: str, raw_clip: dict, raw_billing: dict) -> str:
    esc = lambda v: html_lib.escape("" if v is None else str(v), quote=True)
    is_ok = summary_proof.get("ownership_reason") == "subscribed" and summary_proof.get("billing_active") is True
    badge_cls = "badge-ok" if is_ok else "badge-warn"
    badge_txt = "ĐỦ QUYỀN THƯƠNG MẠI (Suno Pro/Premier Chính Chủ)" if is_ok else "CẦN ĐĂNG NHẬP SUNO / KIỂM TRA GÓI TRẢ PHÍ"
    dur_val = summary_proof.get("duration_sec")
    dur_str = f"{float(dur_val):.1f} giây" if dur_val else "—"
    sz = int(summary_proof.get("audio_file_size_bytes") or 0)
    size_str = f"{sz / 1048576:.2f} MB ({sz:,} bytes)" if sz else "—"
    clip_ex = json.dumps({
        "id": raw_clip.get("id") or summary_proof.get("song_id"),
        "title": raw_clip.get("title") or summary_proof.get("suno_title"),
        "handle": raw_clip.get("handle") or summary_proof.get("suno_handle"),
        "created_at": raw_clip.get("created_at") or summary_proof.get("created_at_utc"),
        "major_model_version": raw_clip.get("major_model_version"),
        "ownership": raw_clip.get("ownership") or summary_proof.get("ownership") or {},
        "is_download_unlocked": raw_clip.get("is_download_unlocked"),
    }, ensure_ascii=False, indent=2)
    bill_ex = json.dumps({
        "plan": raw_billing.get("plan") or {"name": summary_proof.get("billing_plan")},
        "is_active": raw_billing.get("is_active") if "is_active" in raw_billing else summary_proof.get("billing_active"),
        "subscription_type": raw_billing.get("subscription_type"),
    }, ensure_ascii=False, indent=2)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Hồ Sơ Pháp Lý 5 Lớp — {esc(summary_proof.get('suno_title'))}</title>
<style>
  :root {{ --bg:#0b1120; --card:#111827; --card2:#1e293b; --border:#263449; --text:#f1f5f9; --muted:#94a3b8; --ok:#10b981; --warn:#f59e0b; --blue:#38bdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px 16px 48px; background:var(--bg); color:var(--text); font-family:"Segoe UI",system-ui,sans-serif; font-size:14px; line-height:1.55; }}
  .wrap {{ max-width:920px; margin:0 auto; display:flex; flex-direction:column; gap:16px; }}
  .hero {{ background:linear-gradient(135deg,#0f172a,#111827); border:1px solid var(--border); border-radius:14px; padding:20px 22px; display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }}
  .hero h1 {{ margin:0 0 4px; font-size:20px; }}
  .hero .sub {{ color:var(--muted); font-size:13px; margin:0; }}
  .badge {{ padding:7px 12px; border-radius:999px; font-weight:700; font-size:12px; white-space:nowrap; }}
  .badge-ok {{ background:rgba(16,185,129,.16); border:1px solid rgba(16,185,129,.5); color:#34d399; }}
  .badge-warn {{ background:rgba(245,158,11,.16); border:1px solid rgba(245,158,11,.5); color:#fbbf24; }}
  .actions {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:12px; }}
  .btn {{ background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 13px; font-size:13px; font-weight:600; cursor:pointer; }}
  .btn-ok {{ background:var(--ok); color:#042016; border-color:var(--ok); }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 20px; }}
  .card h2 {{ margin:0 0 12px; font-size:16px; color:#e0f2fe; border-bottom:1px solid var(--border); padding-bottom:8px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:10px; }}
  .kv {{ background:#070c17; border:1px solid var(--border); border-radius:8px; padding:10px 12px; }}
  .kv .k {{ font-size:11.5px; color:var(--muted); margin-bottom:2px; }}
  .kv .v {{ font-weight:600; word-break:break-word; }}
  .kv a {{ color:var(--blue); text-decoration:none; }}
  pre {{ margin:0; background:#070c17; border:1px solid var(--border); border-radius:8px; padding:12px 14px; overflow-x:auto; white-space:pre-wrap; font-family:Consolas,monospace; font-size:12.5px; color:#e2e8f0; }}
  details {{ background:#070c17; border:1px solid var(--border); border-radius:8px; padding:10px 12px; }}
  summary {{ cursor:pointer; font-weight:600; color:var(--blue); }}
  .toast {{ display:none; margin-left:8px; color:#34d399; font-weight:600; font-size:12.5px; }}
  @media print {{ body {{ background:#fff; color:#111; }} .hero,.card,.kv,pre,details {{ background:#fff !important; color:#111 !important; border-color:#cbd5e1 !important; }} .actions {{ display:none !important; }} }}
</style>
</head>
<body>
<div class="wrap">
  <section class="hero">
    <div>
      <h1>HỒ SƠ PHÁP LÝ 5 LỚP — BẢN QUYỀN NHẠC SUNO</h1>
      <p class="sub">Bài hát: <strong>{esc(summary_proof.get('suno_title'))}</strong> · Tốn <code>0/60</code> lượt Suno · Nguồn: <code>{esc(summary_proof.get('download_mode'))}</code></p>
      <div class="actions">
        <button class="btn btn-ok" onclick="copyDispute()">Copy Thư Kháng Cáo (Tiếng Anh)</button>
        <button class="btn" onclick="window.print()">In / Lưu thành PDF (Ctrl+P)</button>
        <span id="copyToast" class="toast">Đã copy vào Clipboard!</span>
      </div>
    </div>
    <span class="badge {badge_cls}">{badge_txt}</span>
  </section>
  <section class="card">
    <h2>1. Tóm tắt Chứng cứ Sở hữu Thương mại</h2>
    <div class="grid">
      <div class="kv"><div class="k">Tên bài hát &amp; UUID</div><div class="v">{esc(summary_proof.get('suno_title'))}<br/><code>{esc(summary_proof.get('song_id'))}</code></div></div>
      <div class="kv"><div class="k">Link chính chủ trên Suno</div><div class="v"><a href="{esc(summary_proof.get('suno_url'))}" target="_blank" rel="noopener">{esc(summary_proof.get('suno_url'))}</a></div></div>
      <div class="kv"><div class="k">Cờ bản quyền Suno</div><div class="v"><code>ownership_reason = "{esc(summary_proof.get('ownership_reason'))}"</code></div></div>
      <div class="kv"><div class="k">Gói trả phí</div><div class="v">{esc(summary_proof.get('billing_plan'))} · Active: <code>{esc(summary_proof.get('billing_active'))}</code></div></div>
      <div class="kv"><div class="k">Handle &amp; Model</div><div class="v">@{esc(summary_proof.get('suno_handle'))} · {esc(summary_proof.get('major_model_version') or 'Suno')}</div></div>
      <div class="kv"><div class="k">Thời gian tạo (UTC) &amp; Thời lượng</div><div class="v">{esc(summary_proof.get('created_at_utc'))} · {esc(dur_str)}</div></div>
      <div class="kv"><div class="k">File âm thanh &amp; Dung lượng</div><div class="v">{esc(summary_proof.get('audio_file_name'))}<br/>{esc(size_str)}</div></div>
      <div class="kv"><div class="k">SHA-256</div><div class="v"><code>{esc(summary_proof.get('audio_sha256') or '—')}</code></div></div>
    </div>
  </section>
  <section class="card">
    <h2>2. Thư Kháng Cáo Tiếng Anh Điền Sẵn</h2>
    <pre id="disputeText">{esc(dispute_letter)}</pre>
  </section>
  <section class="card">
    <h2>3. Lời Bài Hát Gốc &amp; Dữ Liệu Kỹ Thuật</h2>
    <details open><summary>Lời Bài Hát Gốc</summary><pre style="margin-top:8px">{esc(lyrics_text)}</pre></details>
    <details style="margin-top:10px"><summary>Trích đoạn JSON Suno (Ownership &amp; Billing)</summary><pre style="margin-top:8px">{esc(clip_ex)}\n\n{esc(bill_ex)}</pre></details>
  </section>
</div>
<script>
function copyDispute() {{
  navigator.clipboard.writeText(document.getElementById("disputeText").innerText).then(() => {{
    const t = document.getElementById("copyToast");
    t.style.display = "inline";
    setTimeout(() => {{ t.style.display = "none"; }}, 2500);
  }});
}}
</script>
</body>
</html>"""


def fetch_and_save_legal_pack(
    profile: str,
    agent_id: str,
    tab_id: int,
    song_url: str,
    out_base_dir: str,
    audio_path: str | None = None,
    sha256_hex: str | None = None,
    ffprobe_info: dict | None = None,
    provider_used: str = "masteraudio",
    channel_name: str = "",
    account_email: str = "",
    invoice_number: str = "",
    receipt_number: str = "",
    skip_navigate: bool = False,
    cached_billing: dict | None = None,
) -> dict:
    """Pull 100% Read-Only Suno API evidence (0/60 quota) and save under 02_Ho_So_Phap_Ly/<TenBai>_<id8>/."""
    song_id = song_url.rstrip("/").split("/")[-1]
    print(f"[*] 🛡️ Đang kéo Khung Pháp Lý 5 Lớp (0/60 lượt Suno) cho {song_id}...", flush=True)

    if not skip_navigate:
        nav = bridge_post("/action", {
            "action": "navigate",
            "url": song_url,
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "active": False,
            "mode": "silent",
            "timeout": 30,
        })
        if nav.get("status") != "ok":
            return {"status": "error", "error": f"Navigate suno.com failed: {nav.get('error')}"}
        time.sleep(2.2)

    def suno_api(subop: str) -> dict:
        r = bridge_post("/action", {
            "action": "suno_premier_api",
            "subop": subop,
            "songId": song_id,
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
            "timeout": 30,
        })
        return (r.get("result") or {}) if isinstance(r, dict) else {}

    clip_res = suno_api("get_clip_full")
    if cached_billing is not None:
        raw_billing = cached_billing
    else:
        bill_res = suno_api("get_billing_info")
        raw_billing = bill_res.get("billing") if isinstance(bill_res.get("billing"), dict) else {}
    lyr_res = suno_api("get_aligned_lyrics")

    raw_clip = clip_res.get("raw") if isinstance(clip_res.get("raw"), dict) else {}
    aligned_words = lyr_res.get("aligned_words")
    logged_in = bool(clip_res.get("ok") and raw_clip)

    ownership = raw_clip.get("ownership") or {}
    meta = raw_clip.get("metadata") or {}
    audio_name = os.path.basename(audio_path) if audio_path else f"{song_id}.wav"
    audio_size = os.path.getsize(audio_path) if (audio_path and os.path.isfile(audio_path)) else 0
    suno_title = raw_clip.get("title") or os.path.splitext(audio_name)[0] or song_id
    created_at = raw_clip.get("created_at") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    billing_plan = ((raw_billing.get("plan") or {}).get("name")) or "Suno Pro / Premier"
    billing_active = raw_billing.get("is_active")
    suno_handle = raw_clip.get("handle") or "your_suno_handle"
    ownership_reason = ownership.get("ownership_reason") or ("check_raw_clip_metadata" if logged_in else "login_suno_required")
    lyrics_text = meta.get("prompt") or "(Không có lời hoặc nhạc không lời / chưa đăng nhập Suno)"

    folder_name = f"{sanitize_slug(suno_title)}_{song_id[:8]}"
    legal_dir = Path(os.path.abspath(out_base_dir)) / "02_Ho_So_Phap_Ly" / folder_name
    legal_dir.mkdir(parents=True, exist_ok=True)

    summary_proof = {
        "schema": "team-ai-music-factory-5layer-legal-v2.1",
        "suno_quota_used": 0,
        "download_mode": f"zero_quota_external_{provider_used}",
        "suno_api_logged_in": logged_in,
        "song_id": song_id,
        "suno_title": suno_title,
        "suno_url": song_url,
        "suno_handle": suno_handle,
        "major_model_version": raw_clip.get("major_model_version"),
        "created_at_utc": created_at,
        "duration_sec": meta.get("duration") or (ffprobe_info or {}).get("duration_sec"),
        "tags_style": meta.get("tags"),
        "make_instrumental": meta.get("make_instrumental"),
        "audio_file_name": audio_name,
        "audio_file_size_bytes": audio_size,
        "audio_sha256": sha256_hex or "PENDING_AUDIO_FILE",
        "ffprobe": ffprobe_info or {},
        "ownership": ownership,
        "ownership_reason": ownership_reason,
        "is_download_unlocked": raw_clip.get("is_download_unlocked"),
        "billing_plan": billing_plan,
        "billing_active": billing_active,
        "channel_name": channel_name or "(Điền tên kênh của bạn)",
        "account_email": account_email or "(Điền email tài khoản Suno trả phí)",
        "invoice_number": invoice_number or "(Đính kèm PDF hóa đơn Stripe Suno)",
        "receipt_number": receipt_number or "(Đính kèm PDF biên lai Stripe Suno)",
        "aligned_lyrics_word_count": len(aligned_words) if isinstance(aligned_words, list) else 0,
        "archived_at_utc": now_iso,
    }

    dispute_letter = (
        "Subject: Commercial License & Ownership Proof — Original Paid Suno Audio Track\n\n"
        "Hello YouTube Copyright / Content ID Review Team,\n\n"
        f"The music and original human-authored lyrics used in this video were created directly by us under an active paid {billing_plan} subscription, "
        "which grants full commercial ownership and monetization rights under Suno's Terms of Service.\n\n"
        "Verification Details:\n"
        f"- Account Email / Handle: {summary_proof['account_email']} / @{suno_handle}\n"
        f"- Subscription Active: {billing_active} | Plan: {billing_plan}\n"
        f"- Invoice #: {summary_proof['invoice_number']} | Receipt #: {summary_proof['receipt_number']}\n"
        f'- Server Ownership Flag: ownership_reason = "{ownership_reason}" | is_download_unlocked = {summary_proof["is_download_unlocked"]}\n'
        f"- Track Title / UUID: {suno_title} / {song_id}\n"
        f"- Original Suno URL: {song_url}\n"
        f"- Created UTC: {created_at}\n"
        f"- Audio File / Size: {audio_name} ({audio_size:,} bytes)\n"
        f"- Audio SHA-256: {summary_proof['audio_sha256']}\n"
        f"- Archived UTC: {now_iso}\n\n"
        "Full Stripe Invoice & Receipt PDFs, raw Suno API ownership records (01_raw_clip_metadata.json & 02_raw_billing_snapshot.json), "
        "aligned lyrics timestamps, and original human-authored lyrics are archived in this legal bundle and available upon request. "
        "Please release this claim promptly.\n\n"
        f"Thank you,\n{summary_proof['channel_name']}\n"
    )

    lyrics_doc = (
        "# ORIGINAL LYRICS & AUTHORSHIP RECORD\n"
        f"# Track: {suno_title}\n"
        f"# Suno URL: {song_url}\n"
        f"# Created UTC: {created_at}\n"
        f"# Archived UTC: {now_iso}\n"
        f"# Ownership Flag: {ownership_reason}\n"
        "# ==================================================\n\n"
        f"{lyrics_text}\n"
    )

    saved_files = []
    if raw_clip:
        (legal_dir / "01_raw_clip_metadata.json").write_text(json.dumps(raw_clip, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append("01_raw_clip_metadata.json")
    if raw_billing:
        (legal_dir / "02_raw_billing_snapshot.json").write_text(json.dumps(raw_billing, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append("02_raw_billing_snapshot.json")
    if aligned_words:
        (legal_dir / "03_aligned_lyrics.json").write_text(json.dumps(aligned_words, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append("03_aligned_lyrics.json")
    (legal_dir / "04_HUMAN_LYRICS_ORIGINAL.txt").write_text(lyrics_doc, encoding="utf-8")
    saved_files.append("04_HUMAN_LYRICS_ORIGINAL.txt")
    (legal_dir / "05_LEGAL_SUMMARY_PROOF.json").write_text(json.dumps(summary_proof, ensure_ascii=False, indent=2), encoding="utf-8")
    saved_files.append("05_LEGAL_SUMMARY_PROOF.json")
    (legal_dir / "06_CONTENT_ID_DISPUTE_READY_EN.txt").write_text(dispute_letter, encoding="utf-8")
    saved_files.append("06_CONTENT_ID_DISPUTE_READY_EN.txt")
    (legal_dir / "00_HO_SO_PHAP_LY_XEM_NHANH.html").write_text(
        build_legal_viewer_html(summary_proof, dispute_letter, lyrics_text, raw_clip, raw_billing), encoding="utf-8"
    )
    saved_files.insert(0, "00_HO_SO_PHAP_LY_XEM_NHANH.html")

    print(f"[+] 🛡️ ĐÃ LƯU PHÁP LÝ 5 LỚP ({len(saved_files)} file | own={ownership_reason}): {legal_dir}", flush=True)
    return {
        "status": "ok",
        "legal_dir": str(legal_dir),
        "logged_in": logged_in,
        "ownership_reason": ownership_reason,
        "billing_plan": billing_plan,
        "billing_active": billing_active,
        "files": saved_files,
    }


def write_batch_index_html(out_base_dir: str, results: list[dict]) -> str:
    base = Path(os.path.abspath(out_base_dir))
    rows = []
    for idx, r in enumerate(results, 1):
        title = html_lib.escape(str(r.get("title") or r.get("song_id") or ""))
        sid = html_lib.escape(str(r.get("song_id") or ""))
        fp = r.get("file_path")
        if fp and os.path.isfile(fp):
            rel_aud = os.path.relpath(fp, base).replace("\\", "/")
            sz_mb = os.path.getsize(fp) / 1048576
            aud_html = f'<audio controls preload="none" src="{html_lib.escape(rel_aud)}" style="height:30px;width:220px"></audio><div class="sub">{html_lib.escape(os.path.basename(fp))} ({sz_mb:.2f} MB)</div>'
        else:
            aud_html = f'<span class="miss">{html_lib.escape(str(r.get("error") or "Chưa có file"))}</span>'
        leg = r.get("legal") or {}
        if leg.get("legal_dir"):
            rel_leg = os.path.relpath(os.path.join(leg["legal_dir"], "00_HO_SO_PHAP_LY_XEM_NHANH.html"), base).replace("\\", "/")
            leg_html = f'<span class="badge">{html_lib.escape(str(leg.get("ownership_reason") or "ok"))}</span><div class="sub"><a href="{html_lib.escape(rel_leg)}" target="_blank">Mở Hồ Sơ Pháp Lý →</a></div>'
        else:
            leg_html = '<span class="sub">—</span>'
        rows.append(f"<tr><td>{idx}</td><td><strong>{title}</strong><div class='sub'><code>{sid}</code></div></td><td>{aud_html}</td><td>{leg_html}</td></tr>")

    doc = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8" /><title>Mục Lục Nhạc Suno 0-Quota</title>
<style>
  body {{ margin:0; padding:24px 16px; background:#0b1120; color:#f1f5f9; font-family:"Segoe UI",system-ui,sans-serif; font-size:13.5px; }}
  .wrap {{ max-width:1080px; margin:0 auto; }}
  table {{ width:100%; border-collapse:collapse; background:#111827; border:1px solid #263449; }}
  th,td {{ padding:11px 12px; border-bottom:1px solid #1e293b; text-align:left; vertical-align:middle; }}
  th {{ background:#070c17; color:#94a3b8; font-size:12px; text-transform:uppercase; }}
  .sub {{ font-size:11.5px; color:#94a3b8; margin-top:4px; }}
  code {{ background:#1e293b; padding:1px 5px; border-radius:4px; color:#cbd5e1; font-size:11px; }}
  a {{ color:#38bdf8; text-decoration:none; font-weight:600; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; background:rgba(16,185,129,.16); border:1px solid rgba(16,185,129,.45); color:#34d399; font-size:11px; font-weight:700; }}
  .miss {{ color:#fbbf24; font-size:12px; }}
</style></head><body><div class="wrap">
<h1>Mục Lục Nhạc &amp; Hồ Sơ Pháp Lý (0/60 Lượt Suno)</h1>
<p class="sub">Nhạc: <code>01_Nhac_Audio/</code> · Pháp lý: <code>02_Ho_So_Phap_Ly/</code></p>
<table><thead><tr><th>#</th><th>Bài hát &amp; UUID</th><th>Nghe nhanh / Audio</th><th>Pháp lý 5 lớp</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
</div></body></html>"""
    out = base / "00_MUC_LUC_BAI_HAT.html"
    out.write_text(doc, encoding="utf-8")
    return str(out)


def main():
    parser = argparse.ArgumentParser(
        description="Tự động tải nhạc Suno (0/60 lượt) qua MasterAudio.pro + tự dự phòng nguồn ngoài + Pháp Lý 5 Lớp (v2.1.0)"
    )
    parser.add_argument("--profile", "-p", default="my_suno", help="Tên Profile Chrome trên Omni-Browser Bridge (mặc định: 'my_suno')")
    parser.add_argument("--agent", "-a", default="suno0q_dl_bot", help="Agent ID để mở tab nền riêng")
    parser.add_argument("--url", "-u", action="append", default=[], help="Link bài hát Suno (có thể truyền nhiều --url)")
    parser.add_argument("--links-file", "-f", default=None, help="File .txt/.csv chứa danh sách link Suno")
    parser.add_argument("--format", choices=["wav", "mp3", "original"], default="wav", help="Định dạng: wav (24-bit/48kHz), original (M4A nhanh nhất), hoặc mp3 (320 kbps)")
    parser.add_argument("--provider", choices=["auto", "masteraudio", "sunodownload", "sunodown"], default="auto", help="Nguồn tải ngoài (mặc định auto: MasterAudio -> SunoDownload -> SunoDown)")
    parser.add_argument("--out-dir", "-o", default=None, help="Thư mục dự án đích (tự gom vào 01_Nhac_Audio/ và 02_Ho_So_Phap_Ly/)")
    parser.add_argument("--downloads-dir", default=os.path.join(os.path.expanduser("~"), "Downloads"), help="Thư mục Chrome Downloads")
    parser.add_argument("--wait-sec", type=float, default=90.0, help="Thời gian tối đa (giây) chờ mỗi bài tải xong (mặc định 90s)")
    parser.add_argument("--with-legal", action="store_true", help="Kéo kèm Khung Pháp Lý 5 Lớp (0/60 lượt Suno)")
    parser.add_argument("--legal-only", action="store_true", help="Chỉ kéo Khung Pháp Lý 5 Lớp (không tải file âm thanh)")
    parser.add_argument("--channel-name", default="", help="Tên kênh điền vào thư kháng cáo Content ID")
    parser.add_argument("--account-email", default="", help="Email tài khoản Suno trả phí")
    parser.add_argument("--invoice-number", default="", help="Số Hóa đơn Stripe Suno (Invoice #)")
    parser.add_argument("--receipt-number", default="", help="Số Biên lai Stripe Suno (Receipt #)")
    parser.add_argument("--keep-tab", action="store_true", help="Giữ lại tab sau khi chạy xong")
    parser.add_argument("--manifest-out", default=None, help="Lưu kết quả JSON + SHA-256 ra file")
    args = parser.parse_args()

    urls = extract_suno_urls(args.url, args.links_file)
    if not urls:
        print("[-] Không tìm thấy link Suno hợp lệ! Truyền --url https://suno.com/song/<id> hoặc --links-file <path>")
        sys.exit(1)

    chain = AUTO_PROVIDER_ORDER if args.provider == "auto" else [args.provider]
    out_base = args.out_dir or os.path.join(args.downloads_dir, "Suno_0_Quota")
    mode_lbl = "LEGAL-ONLY" if args.legal_only else f"{args.format.upper()}{'+LEGAL' if args.with_legal else ''}"
    print(f"=== SUNO 0-QUOTA DOWNLOADER v2.1.0 | Profile='{args.profile}' | {len(urls)} bài | Mode={mode_lbl} | Sources={' -> '.join(chain)} ===")

    def acquire_fresh_tab(initial_url: str) -> int:
        a = bridge_post("/session/acquire", {
            "profile": args.profile,
            "agent_id": args.agent,
            "mode": "silent",
            "url": initial_url,
            "wait_timeout": 120,
            "ttl": 300,
        })
        if a.get("status") != "ok" or not a.get("tabId"):
            raise RuntimeError(f"Không mở được tab nền riêng trên '{args.profile}': {a.get('error')}")
        return a["tabId"]

    def release_tab(close_tab: bool = True) -> dict:
        return bridge_post("/session/release", {
            "profile": args.profile,
            "agent_id": args.agent,
            "close_tab": close_tab,
            "detach": True,
        }, timeout=15)

    results = []
    if not args.legal_only:
        for idx, u in enumerate(urls, 1):
            print(f"\n--- [PHA 1 - AUDIO {idx}/{len(urls)}] ---", flush=True)
            final_res = None
            for prov_id in chain:
                tid = None
                try:
                    p_url = PROVIDERS[prov_id]["url"]
                    tid = acquire_fresh_tab(f"{p_url}?t={int(time.time() * 1000)}")
                    final_res = download_one_song_via_provider(
                        provider_id=prov_id,
                        profile=args.profile,
                        agent_id=args.agent,
                        tab_id=tid,
                        song_url=u,
                        fmt=args.format,
                        dl_dir=args.downloads_dir,
                        out_base_dir=out_base,
                        wait_sec=args.wait_sec,
                    )
                except Exception as exc:
                    final_res = {"url": u, "song_id": u.rstrip("/").split("/")[-1], "provider": prov_id, "status": "error", "error": str(exc)}
                finally:
                    if tid is not None:
                        release_tab(close_tab=(not args.keep_tab))
                if final_res.get("status") in ("ok", "blocked_captcha"):
                    break
                print(f"[-] ⚠️ {PROVIDERS[prov_id]['label']} lỗi ({final_res.get('error')}) -> chuyển nguồn dự phòng kế tiếp...", flush=True)

            if final_res.get("status") == "error":
                final_res["error"] = (
                    "Tất cả nguồn ngoài đều lỗi — ĐÃ DỪNG (KHÔNG tải trực tiếp suno.com, giữ 0/60 lượt). "
                    "Nhạc nền/không lời -> dùng Google Flow Music (https://www.flowmusic.app/); "
                    f"nhạc có lời -> hỏi người dùng thật trước khi tải trên suno.com. Chi tiết: {final_res.get('error')}"
                )
                print(f"[-] ⛔ {final_res['error']}", flush=True)
            results.append(final_res)
            if final_res.get("status") == "blocked_captcha":
                print(f"[!] {final_res['error']}")
                break
            if idx < len(urls):
                time.sleep(1.0)
    else:
        for u in urls:
            results.append({"url": u, "song_id": u.rstrip("/").split("/")[-1], "status": "pending_legal", "suno_quota_used": 0})

    if args.with_legal or args.legal_only:
        targets = [r for r in results if args.legal_only or r.get("status") == "ok"]
        if targets:
            print(f"\n=== [PHA 2 - KHUNG PHÁP LÝ 5 LỚP ({len(targets)} bài | 0/60 lượt Suno)] ===", flush=True)
            suno_tid = None
            try:
                suno_tid = acquire_fresh_tab("https://suno.com/create")
                time.sleep(2.5)
                bill_r = bridge_post("/action", {
                    "action": "suno_premier_api",
                    "subop": "get_billing_info",
                    "profile": args.profile,
                    "agent_id": args.agent,
                    "tabId": suno_tid,
                    "mode": "silent",
                    "timeout": 30,
                })
                cached_billing = ((bill_r.get("result") or {}).get("billing")) if isinstance(bill_r, dict) else None
                for r in targets:
                    leg = fetch_and_save_legal_pack(
                        profile=args.profile,
                        agent_id=args.agent,
                        tab_id=suno_tid,
                        song_url=r["url"],
                        out_base_dir=out_base,
                        audio_path=r.get("file_path"),
                        sha256_hex=r.get("sha256"),
                        ffprobe_info=r.get("ffprobe"),
                        provider_used=r.get("provider") or "masteraudio",
                        channel_name=args.channel_name,
                        account_email=args.account_email,
                        invoice_number=args.invoice_number,
                        receipt_number=args.receipt_number,
                        skip_navigate=True,
                        cached_billing=cached_billing,
                    )
                    r["legal"] = leg
                    if args.legal_only:
                        r["status"] = leg.get("status", "error")
            except Exception as exc:
                print(f"[-] Lỗi Pha 2 Pháp Lý: {exc}", flush=True)
            finally:
                if suno_tid is not None:
                    release_tab(close_tab=(not args.keep_tab))

    os.makedirs(out_base, exist_ok=True)
    index_path = write_batch_index_html(out_base, results)
    ok_cnt = sum(1 for r in results if r.get("status") == "ok")
    summary = {
        "status": "ok" if ok_cnt == len(urls) else ("partial" if ok_cnt > 0 else "error"),
        "total": len(urls),
        "downloaded": ok_cnt,
        "suno_quota_used": 0,
        "index_html": index_path,
        "results": results,
    }
    if args.manifest_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.manifest_out)), exist_ok=True)
        with open(args.manifest_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    print("\n=== TỔNG KẾT ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    sys.exit(0 if ok_cnt == len(urls) else 1)


if __name__ == "__main__":
    main()
