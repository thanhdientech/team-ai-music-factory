#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
usesuno_auto_downloader.py — Tool Tự Động Tải Nhạc Suno 0 Lượt Tải (0/60 Quota)
Thuộc Team 17 (team-ai-music-factory), dùng chung cho mọi Team Kênh (Team 12, 14, 17, 4, 5).

Cơ chế an toàn (Omni-Browser Controller v3.0):
  1. Đăng ký phiên Agent độc lập (--agent usesuno_dl_bot --mode silent) -> tự mở TAB NỀN RIÊNG,
     KHÔNG đè tab người dùng hay Agent khác, tự xếp hàng đợi FIFO nếu profile bận.
  2. Điều hướng tới https://usesuno.com/tools/downloader/, dán link https://suno.com/song/<uuid>,
     bấm Download options -> Audio -> chọn đúng định dạng (wav / mp3 / original).
  3. Tôn trọng ranh giới chống bot: nếu gặp CAPTCHA/Turnstile sẽ dừng báo người dùng xử lý
     (tuyệt đối không cố vượt CAPTCHA).
  4. Tự bắt file tải xong trong Downloads, di chuyển vào --out-dir (nếu truyền), chạy ffprobe +
     tính SHA-256, xuất manifest JSON, và tự động nhả khóa + gỡ Chrome Debugger (Anti-OOM).
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BRIDGE_URL = "http://127.0.0.1:8766"
USESUNO_URL = "https://usesuno.com/tools/downloader/"
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# Exact unique button text snippets on usesuno.com/tools/downloader/ modal (avoids 'Faster than MP3' ambiguity!)
FORMAT_BUTTON_MATCH = {
    "wav": "Uncompressed for editing",
    "mp3": "Most compatible",
    "original": "Original audio",
}
FORMAT_EXTS = {
    "wav": (".wav",),
    "mp3": (".mp3",),
    "original": (".m4a", ".mp3", ".ogg", ".opus", ".aac", ".wav"),
}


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
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return {"error": r.stderr.strip()[:200]}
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
            if m not in seen:
                seen.add(m)
                urls.append(m)
    return urls


def wait_for_download(dl_dir: str, since_ts: float, exts: tuple[str, ...], timeout_sec: float = 45.0) -> str | None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        candidates = []
        try:
            search_dirs = [dl_dir]
            for entry in os.listdir(dl_dir):
                sub = os.path.join(dl_dir, entry)
                if os.path.isdir(sub):
                    search_dirs.append(sub)
            for cur_dir in search_dirs:
                for name in os.listdir(cur_dir):
                    low = name.lower()
                    if low.endswith((".crdownload", ".tmp", ".part")):
                        continue
                    if not low.endswith(exts):
                        continue
                    fp = os.path.join(cur_dir, name)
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
            # Wait briefly to confirm file size stabilized
            s1 = os.path.getsize(best)
            time.sleep(0.8)
            if os.path.exists(best) and os.path.getsize(best) == s1 and s1 > 10_000:
                return best
        time.sleep(1.2)
    return None


def download_one_song(
    profile: str,
    agent_id: str,
    tab_id: int,
    song_url: str,
    fmt: str,
    dl_dir: str,
    out_dir: str | None,
    wait_sec: float,
) -> dict:
    song_id = song_url.rstrip("/").split("/")[-1]
    print(f"\n[*] Đang tải [{fmt.upper()}] (0/60 Suno quota): {song_url}", flush=True)

    # 1. Navigate cleanly to usesuno.com/tools/downloader/ on our isolated tab
    nav = bridge_post("/action", {
        "action": "navigate",
        "url": USESUNO_URL,
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "active": False,
        "mode": "silent",
        "timeout": 30,
    })
    if nav.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Navigate failed: {nav.get('error')}"}
    time.sleep(1.5)

    # 2. Type URL into textarea
    typed = bridge_post("/action", {
        "action": "type",
        "selector": "textarea",
        "value": song_url,
        "clear": True,
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if typed.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Type URL failed: {typed.get('error')}"}
    time.sleep(0.5)

    # 3. Click 'Download options'
    clk1 = bridge_post("/action", {
        "action": "click",
        "text": "Download options",
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if clk1.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Click 'Download options' failed: {clk1.get('error')}"}

    # 4. Wait until 'Audio' button appears in DOM (or detect CAPTCHA -> stop cleanly!)
    audio_ready = False
    deadline = time.time() + 20.0
    while time.time() < deadline:
        time.sleep(1.5)
        dom = bridge_post("/action", {
            "action": "read_dom",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
        btns = dom.get("buttons") or []
        joined = " | ".join(str(b) for b in btns).lower()
        if any(k in joined for k in ("verify you are human", "captcha", "turnstile")):
            return {
                "url": song_url,
                "song_id": song_id,
                "status": "blocked_captcha",
                "error": "Phát hiện CAPTCHA/xác minh người thật trên usesuno.com — vui lòng xác minh thủ công trên trình duyệt!",
            }
        if any("audio" in str(b).lower() and "choose format" in str(b).lower() for b in btns):
            audio_ready = True
            break

    if not audio_ready:
        return {"url": song_url, "song_id": song_id, "status": "error", "error": "Không thấy nút Audio sau 20s (bài có thể chưa public hoặc trang tải chậm)."}

    # 5. Click 'Audio' to open format modal
    clk_aud = bridge_post("/action", {
        "action": "click",
        "text": "CHOOSE FORMAT",
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if clk_aud.get("status") != "ok":
        # Fallback match 'Audio'
        clk_aud = bridge_post("/action", {
            "action": "click",
            "text": "Audio",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
    if clk_aud.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Click Audio failed: {clk_aud.get('error')}"}
    time.sleep(1.0)

    # 6. Click exact format button (Uncompressed for editing = WAV | Most compatible = MP3 | Original audio = M4A)
    since_ts = time.time()
    btn_text = FORMAT_BUTTON_MATCH[fmt]
    clk_fmt = bridge_post("/action", {
        "action": "click",
        "text": btn_text,
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    if clk_fmt.get("status") != "ok":
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Click format '{fmt}' ({btn_text}) failed: {clk_fmt.get('error')}"}

    # 6b. On a fresh browser profile, usesuno.com shows a one-time "Before You Download" notice modal.
    time.sleep(1.0)
    dom_after = bridge_post("/action", {
        "action": "read_dom",
        "profile": profile,
        "agent_id": agent_id,
        "tabId": tab_id,
        "mode": "silent",
    })
    btns_after = [str(b).lower() for b in (dom_after.get("buttons") or [])]
    if any("continue download" in b for b in btns_after):
        bridge_post("/action", {
            "action": "click",
            "text": "Skip this notice",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })
        time.sleep(0.3)
        bridge_post("/action", {
            "action": "click",
            "text": "Continue download",
            "profile": profile,
            "agent_id": agent_id,
            "tabId": tab_id,
            "mode": "silent",
        })

    # 7. Wait for file to land in Downloads
    downloaded = wait_for_download(dl_dir, since_ts=since_ts, exts=FORMAT_EXTS[fmt], timeout_sec=wait_sec)
    if not downloaded:
        return {"url": song_url, "song_id": song_id, "status": "error", "error": f"Hết thời gian chờ ({wait_sec:.0f}s) file tải xong trong {dl_dir}"}

    final_path = downloaded
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        clean_name = os.path.basename(downloaded).replace(" - usesuno.com", "")
        dst = os.path.join(os.path.abspath(out_dir), clean_name)
        if os.path.exists(dst):
            stem, ext = os.path.splitext(clean_name)
            dst = os.path.join(os.path.abspath(out_dir), f"{stem}_{song_id[:8]}{ext}")
        shutil.move(downloaded, dst)
        final_path = dst

    info = probe_audio(final_path)
    digest = sha256_file(final_path)
    print(f"[+] ✅ TẢI XONG: {final_path} ({os.path.getsize(final_path)/1024**2:.2f} MB | {info.get('duration_sec')}s | {info.get('codec')} {info.get('sample_rate')}Hz)", flush=True)
    return {
        "url": song_url,
        "song_id": song_id,
        "status": "ok",
        "format_requested": fmt,
        "file_path": final_path,
        "sha256": digest,
        "ffprobe": info,
        "suno_quota_used": 0,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Tự động tải nhạc Suno (0/60 lượt tải) qua usesuno.com dùng Omni-Browser v3.0"
    )
    parser.add_argument("--profile", "-p", default="my_suno", help="Tên Profile Chrome trên Bridge (mặc định: 'my_suno')")
    parser.add_argument("--agent", "-a", default="usesuno_dl_bot", help="Agent ID để mở tab nền riêng không đè tab người dùng")
    parser.add_argument("--url", "-u", action="append", default=[], help="Link bài hát Suno (có thể truyền nhiều --url)")
    parser.add_argument("--links-file", "-f", default=None, help="Đường dẫn file LINK_TAI_NHAC_0_QUOTA.txt chứa danh sách link")
    parser.add_argument("--format", choices=["wav", "mp3", "original"], default="wav", help="Định dạng tải: wav (lossless 48kHz), mp3, hoặc original (.m4a nhanh nhất)")
    parser.add_argument("--out-dir", "-o", default=None, help="Thư mục đích lưu file nhạc (mặc định giữ nguyên trong Downloads)")
    parser.add_argument("--downloads-dir", default=os.path.join(os.environ.get("USERPROFILE", ""), "Downloads"), help="Thư mục Chrome Downloads")
    parser.add_argument("--wait-sec", type=float, default=55.0, help="Thời gian tối đa (giây) chờ mỗi bài tải xong")
    parser.add_argument("--keep-tab", action="store_true", help="Giữ lại tab usesuno.com sau khi chạy xong (mặc định tự đóng tab + gỡ debugger)")
    parser.add_argument("--manifest-out", default=None, help="Tùy chọn lưu kết quả JSON + SHA-256 ra file")
    args = parser.parse_args()

    urls = extract_suno_urls(args.url, args.links_file)
    if not urls:
        print("[-] Không tìm thấy link Suno hợp lệ nào! Truyền --url https://suno.com/song/<id> hoặc --links-file <path>")
        sys.exit(1)

    print(f"=== USESUNO AUTO DOWNLOADER (0/60 SUNO QUOTA) | Profile='{args.profile}' | {len(urls)} bài | Format={args.format.upper()} ===")

    # Acquire isolated background tab via Omni-Browser v3.0
    acq = bridge_post("/session/acquire", {
        "profile": args.profile,
        "agent_id": args.agent,
        "mode": "silent",
        "url": USESUNO_URL,
        "wait_timeout": 120,
        "ttl": 240,
    })
    if acq.get("status") != "ok" or not acq.get("tabId"):
        print(f"[-] Không mở được phiên tab riêng trên profile '{args.profile}': {acq.get('error')}")
        sys.exit(1)

    tab_id = acq["tabId"]
    print(f"[+] 🔒 Đã mở tab nền riêng #{tab_id} trên profile '{acq.get('profile')}' (không đè tab đang dùng)")

    results = []
    try:
        for idx, u in enumerate(urls, 1):
            print(f"\n--- [{idx}/{len(urls)}] ---")
            r = download_one_song(
                profile=args.profile,
                agent_id=args.agent,
                tab_id=tab_id,
                song_url=u,
                fmt=args.format,
                dl_dir=args.downloads_dir,
                out_dir=args.out_dir,
                wait_sec=args.wait_sec,
            )
            results.append(r)
            if r.get("status") == "blocked_captcha":
                print(f"[!] {r['error']}")
                break
            if idx < len(urls):
                time.sleep(2.0)
    finally:
        rel = bridge_post("/session/release", {
            "profile": args.profile,
            "agent_id": args.agent,
            "close_tab": (not args.keep_tab),
            "detach": True,
        }, timeout=15)
        print(f"\n[+] 🔓 Đã nhả khóa Agent '{args.agent}' (close_tab={not args.keep_tab}, detached={rel.get('detached')})")

    ok_cnt = sum(1 for r in results if r.get("status") == "ok")
    summary = {
        "status": "ok" if ok_cnt == len(urls) else ("partial" if ok_cnt > 0 else "error"),
        "total": len(urls),
        "downloaded": ok_cnt,
        "suno_quota_used": 0,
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
