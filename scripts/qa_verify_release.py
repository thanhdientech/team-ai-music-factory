#!/usr/bin/env python3
"""Cong kiem toan QA & Phap Ly Doc Lap (chay ffprobe, volumedetect, trich frame PNG & check 5 lop ban quyen)."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    mp4 = ep_dir / "FINAL" / f"{cfg['channel']['name']}_{cfg['channel']['episode_code']}_1080p.mp4"
    srt = ep_dir / "subtitles" / "Lyrics.srt"
    manifest = json.loads((ep_dir / "tracks_manifest.json").read_text(encoding="utf-8"))

    errors = []
    # 1. ffprobe check
    pr = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,bit_rate",
        "-of", "json", str(mp4),
    ], capture_output=True, text=True, check=True)
    info = json.loads(pr.stdout)
    v_streams = [s for s in info["streams"] if s["codec_type"] == "video"]
    a_streams = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if not v_streams or v_streams[0]["width"] != 1920 or v_streams[0]["height"] != 1080:
        errors.append("Video khong dung chuan 1920x1080")
    if not a_streams:
        errors.append("Thieu luong audio trong MP4")

    # 2. volumedetect check
    vd = subprocess.run(["ffmpeg", "-t", "60", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    mean_v = next((ln.strip() for ln in vd.stderr.splitlines() if "mean_volume" in ln), "N/A")
    max_v = next((ln.strip() for ln in vd.stderr.splitlines() if "max_volume" in ln), "N/A")

    # 3. SRT UTF-8-SIG check
    if not srt.exists() or not srt.read_bytes().startswith(b"\xef\xbb\xbf"):
        errors.append("File .SRT thieu ma hoa utf-8-sig (BOM)")

    # 4. 5-layer copyright check for every track
    ev_root = ep_dir / "suno_copyright_evidence"
    for tr in manifest:
        sid = tr["song_id"]
        if tr.get("ownership_reason") != "subscribed":
            errors.append(f"Bai {tr['index']} khong co ownership_reason='subscribed'")
        if not tr.get("verified_vocal"):
            errors.append(f"Bai {tr['index']} chua xac nhan co giong hat (verified_vocal)")
        for req_f in ("raw_clip_metadata.json", "raw_billing_snapshot.json", "audio_sha256_ffprobe.json", "CONTENT_ID_DISPUTE_READY_EN.txt"):
            if not (ev_root / sid / req_f).exists():
                errors.append(f"Thieu chung cu {req_f} cho bai {tr['index']} ({sid})")

    # 5. Extract 1 frame per song for human visual verification
    qa_dir = ep_dir / "QA_FRAMES"
    qa_dir.mkdir(parents=True, exist_ok=True)
    cur_t = 0.0
    for tr in manifest:
        sample_t = cur_t + min(48.0, float(tr["duration_sec"]) * 0.4)
        out_png = qa_dir / f"qa_song{tr['index']:02d}.png"
        subprocess.run(["ffmpeg", "-y", "-ss", f"{sample_t:.1f}", "-i", str(mp4), "-frames:v", "1", str(out_png)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cur_t += float(tr["duration_sec"]) - float(cfg["video"]["crossfade_sec"])

    print(f"DURATION: {float(info['format']['duration']):.2f}s | SIZE: {int(info['format']['size']):,} bytes")
    print(f"AUDIO: {mean_v} | {max_v}")
    print(f"QA_FRAMES: {qa_dir} ({len(manifest)} PNG da trich de mo doc bang read_file)")
    if errors:
        print("QA_STATUS: FAIL ❌", errors)
        sys.exit(1)
    print("QA_STATUS: PASS ✅ (Hay mo doc tat ca anh trong QA_FRAMES bang read_file de chot Grade A)")


if __name__ == "__main__":
    main()
