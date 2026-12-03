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
from datetime import datetime, timezone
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

    # 1. Navigate cleanly with cache-buster ?t= so Chrome ALWAYS performs a fresh load
    # (prevents stale "What Would You Like to Do Next?" modal & "Audio SAVED" state on song 2+)
    fresh_url = f"{USESUNO_URL}?t={int(time.time() * 1000)}"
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


def sanitize_slug(raw: str) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(raw or ""))
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:80] or "suno_track"


def fetch_and_save_legal_pack(
    profile: str,
    agent_id: str,
    tab_id: int,
    song_url: str,
    out_base_dir: str,
    audio_path: str | None = None,
    sha256_hex: str | None = None,
    ffprobe_info: dict | None = None,
    channel_name: str = "",
    account_email: str = "",
    invoice_number: str = "",
    receipt_number: str = "",
    skip_navigate: bool = False,
    cached_billing: dict | None = None,
) -> dict:
    """Pull 100% Read-Only Suno API evidence (0/60 quota) and write the 6-file 5-Layer Legal Bundle."""
    song_id = song_url.rstrip("/").split("/")[-1]
    print(f"[*] 🛡️ Đang kéo Khung Pháp Lý 5 Lớp (0/60 lượt Suno) cho {song_id}...", flush=True)

    # Navigate isolated tab to suno.com only once per batch (no cross-domain ping-pong!)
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
    legal_dir = Path(os.path.abspath(out_base_dir)) / "legal_evidence" / folder_name
    legal_dir.mkdir(parents=True, exist_ok=True)

    summary_proof = {
        "schema": "team-ai-music-factory-5layer-legal-v1.4",
        "suno_quota_used": 0,
        "download_mode": "zero_quota_external_usesuno",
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
        p1 = legal_dir / "01_raw_clip_metadata.json"
        p1.write_text(json.dumps(raw_clip, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append(p1.name)
    if raw_billing:
        p2 = legal_dir / "02_raw_billing_snapshot.json"
        p2.write_text(json.dumps(raw_billing, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append(p2.name)
    if aligned_words:
        p3 = legal_dir / "03_aligned_lyrics.json"
        p3.write_text(json.dumps(aligned_words, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_files.append(p3.name)
    p4 = legal_dir / "04_HUMAN_LYRICS_ORIGINAL.txt"
    p4.write_text(lyrics_doc, encoding="utf-8")
    saved_files.append(p4.name)
    p5 = legal_dir / "05_LEGAL_SUMMARY_PROOF.json"
    p5.write_text(json.dumps(summary_proof, ensure_ascii=False, indent=2), encoding="utf-8")
    saved_files.append(p5.name)
    p6 = legal_dir / "06_CONTENT_ID_DISPUTE_READY_EN.txt"
    p6.write_text(dispute_letter, encoding="utf-8")
    saved_files.append(p6.name)

    print(f"[+] 🛡️ ĐÃ LƯU PHÁP LÝ 5 LỚP ({len(saved_files)} file | own={ownership_reason} | plan={billing_plan}): {legal_dir}", flush=True)
    return {
        "status": "ok",
        "legal_dir": str(legal_dir),
        "logged_in": logged_in,
        "ownership_reason": ownership_reason,
        "billing_plan": billing_plan,
        "billing_active": billing_active,
        "files": saved_files,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Tự động tải nhạc Suno (0/60 lượt tải) + Khung Pháp Lý 5 Lớp qua usesuno.com dùng Omni-Browser v3.0"
    )
    parser.add_argument("--profile", "-p", default="my_suno", help="Tên Profile Chrome trên Bridge (mặc định: 'my_suno')")
    parser.add_argument("--agent", "-a", default="usesuno_dl_bot", help="Agent ID để mở tab nền riêng không đè tab người dùng")
    parser.add_argument("--url", "-u", action="append", default=[], help="Link bài hát Suno (có thể truyền nhiều --url)")
    parser.add_argument("--links-file", "-f", default=None, help="Đường dẫn file LINK_TAI_NHAC_0_QUOTA.txt chứa danh sách link")
    parser.add_argument("--format", choices=["wav", "mp3", "original"], default="wav", help="Định dạng tải: wav (lossless 48kHz), mp3, hoặc original (.m4a nhanh nhất)")
    parser.add_argument("--out-dir", "-o", default=None, help="Thư mục đích lưu file nhạc & legal_evidence/ (mặc định giữ nguyên trong Downloads)")
    parser.add_argument("--downloads-dir", default=os.path.join(os.environ.get("USERPROFILE", ""), "Downloads"), help="Thư mục Chrome Downloads")
    parser.add_argument("--wait-sec", type=float, default=55.0, help="Thời gian tối đa (giây) chờ mỗi bài tải xong")
    parser.add_argument("--with-legal", action="store_true", help="Tự động kéo kèm Khung Pháp Lý 5 Lớp (JSON ownership, billing, aligned lyrics, thư kháng cáo EN) - 0 lượt Suno")
    parser.add_argument("--legal-only", action="store_true", help="Chỉ kéo Khung Pháp Lý 5 Lớp (không tải lại file âm thanh) - 0 lượt Suno")
    parser.add_argument("--channel-name", default="", help="Tên kênh điền vào thư kháng cáo Content ID")
    parser.add_argument("--account-email", default="", help="Email tài khoản Suno trả phí điền vào hồ sơ pháp lý")
    parser.add_argument("--invoice-number", default="", help="Số Hóa đơn Stripe Suno (Invoice #)")
    parser.add_argument("--receipt-number", default="", help="Số Biên lai Stripe Suno (Receipt #)")
    parser.add_argument("--keep-tab", action="store_true", help="Giữ lại tab sau khi chạy xong (mặc định tự đóng tab + gỡ debugger)")
    parser.add_argument("--manifest-out", default=None, help="Tùy chọn lưu kết quả JSON + SHA-256 ra file")
    args = parser.parse_args()

    urls = extract_suno_urls(args.url, args.links_file)
    if not urls:
        print("[-] Không tìm thấy link Suno hợp lệ nào! Truyền --url https://suno.com/song/<id> hoặc --links-file <path>")
        sys.exit(1)

    mode_lbl = "LEGAL-ONLY" if args.legal_only else f"{args.format.upper()}{'+LEGAL' if args.with_legal else ''}"
    print(f"=== USESUNO AUTO DOWNLOADER (0/60 SUNO QUOTA) | Profile='{args.profile}' | {len(urls)} bài | Mode={mode_lbl} ===")

    out_base = args.out_dir or os.path.join(args.downloads_dir, "Suno_0_Quota")
    results = []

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

    # PHASE 1: Open a FRESH isolated background tab per song (prevents Chrome blocking 2nd download on same tab + 0 RAM leak!)
    if not args.legal_only:
        for idx, u in enumerate(urls, 1):
            print(f"\n--- [PHA 1 - AUDIO {idx}/{len(urls)}] ---", flush=True)
            r = None
            for attempt in (1, 2):
                tid = None
                try:
                    tid = acquire_fresh_tab(f"{USESUNO_URL}?t={int(time.time() * 1000)}")
                    r = download_one_song(
                        profile=args.profile,
                        agent_id=args.agent,
                        tab_id=tid,
                        song_url=u,
                        fmt=args.format,
                        dl_dir=args.downloads_dir,
                        out_dir=args.out_dir,
                        wait_sec=args.wait_sec,
                    )
                except Exception as exc:
                    r = {"url": u, "song_id": u.rstrip("/").split("/")[-1], "status": "error", "error": str(exc)}
                finally:
                    if tid is not None:
                        release_tab(close_tab=(not args.keep_tab))
                if r.get("status") in ("ok", "blocked_captcha"):
                    break
                if attempt == 1:
                    print(f"[-] ⚠️ Lỗi lượt 1 ({r.get('error')}) -> mở tab mới thử lại...", flush=True)
                    time.sleep(1.5)
            if r.get("status") != "ok":
                print(f"[-] ❌ BỎ QUA bài {idx}: {r.get('error')}", flush=True)
            results.append(r)
            if r.get("status") == "blocked_captcha":
                print(f"[!] {r['error']}")
                break
            if idx < len(urls):
                time.sleep(1.0)
    else:
        for u in urls:
            results.append({
                "url": u,
                "song_id": u.rstrip("/").split("/")[-1],
                "status": "pending_legal",
                "suno_quota_used": 0,
            })

    # PHASE 2: Open ONE tab to suno.com and pull ALL 5-Layer Legal Packs in ~0.5s/song (0/60 quota!)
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
                    rel = release_tab(close_tab=(not args.keep_tab))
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
