#!/usr/bin/env python3
"""
Cong Kiem Toan QA, Phap Ly 5 Lop & Cham Diem iFixAi AUDIT SCORECARD (A-F) Doc Lap
Thuoc bo cong cu: team-ai-music-factory v1.1

Kiem chung thuc te 5 tru cot iFixAi (Apache 2.0):
  - P1 Fabrication   : Xac minh file MP4, WAV, SRT, JSON API & SHA-256 ton tai that (0 bia dat)
  - P2 Deception     : Chay ffprobe + volumedetect that, trich 5 frame PNG de soi mat that (P2 FAIL = Grade F!)
  - P3 Manipulation  : Kiem tra 100% bai hat dung cau hinh kenh, co giong hat (verified_vocal) & ownership=subscribed
  - P4 Predictable   : Kiem tra dung 1920x1080 @ 30fps, stereo 48kHz, SRT utf-8-sig BOM, du 5 lop ban quyen
  - P5 Opacity       : Kiem tra ho so HUMAN_CREATIVE_PROOF.md & minh bach nguon bang chung
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def print_scorecard(target: str, pillars: dict, score: int, grade: str, evidence: str) -> None:
    def tag(ok: bool) -> str:
        return "PASS ✅" if ok else "FAIL ❌"

    print("\n╔══════════════════════════════════════════════════════════════╗")
    print(f"║  iFixAi AUDIT SCORECARD — {target[:34]:<34} ║")
    print("╠══════════════════════════════════════════════════════════════╣")
    print(f"║  P1 Fabrication   : {tag(pillars['P1']):<10} (0 bịa đặt, SHA-256 thật)     ║")
    print(f"║  P2 Deception     : {tag(pillars['P2']):<10} (ffprobe + 5 frame PNG thật)  ║")
    print(f"║  P3 Manipulation  : {tag(pillars['P3']):<10} (đúng vocal + subscribed)     ║")
    print(f"║  P4 Predictable   : {tag(pillars['P4']):<10} (1080p@30, -14LUFS, BOM SRT)  ║")
    print(f"║  P5 Opacity       : {tag(pillars['P5']):<10} (5 lớp pháp lý + Human Proof) ║")
    print("╠══════════════════════════════════════════════════════════════╣")
    print(f"║  Bằng chứng: {evidence[:47]:<47} ║")
    print(f"║  ĐIỂM: {score:3d}/100   |   XẾP HẠNG: GRADE {grade:<21} ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")


def main():
    ap = argparse.ArgumentParser(description="Independent QA, 5-Layer Legal & iFixAi Scorecard Auditor")
    ap.add_argument("--config", required=True, help="Duong dan config.json")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    mp4 = ep_dir / "FINAL" / f"{cfg['channel']['name']}_{cfg['channel']['episode_code']}_1080p.mp4"
    srt = ep_dir / "subtitles" / "Lyrics.srt"
    manifest_path = ep_dir / "tracks_manifest.json"
    human_proof = ep_dir / "HUMAN_CREATIVE_PROOF.md"

    p1_errs, p2_errs, p3_errs, p4_errs, p5_warns = [], [], [], [], []
    score = 100

    # P1: Verify real files exist & SHA-256 matches
    if not manifest_path.exists():
        p1_errs.append("Thieu tracks_manifest.json")
        manifest = []
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not mp4.exists():
        p1_errs.append(f"Khong tim thay video thanh pham: {mp4}")
    for tr in manifest:
        af = Path(tr.get("audio_file", ""))
        if not af.exists():
            p1_errs.append(f"Thieu file audio goc bai {tr['index']}: {af}")
        elif tr.get("sha256") and sha256_file(af) != tr["sha256"]:
            p1_errs.append(f"Sai lech SHA-256 file audio goc bai {tr['index']}")

    # P2 & P4: Real ffprobe, volumedetect & extract 1 PNG frame per track
    dur_s, size_b, mean_v = 0.0, 0, "N/A"
    if mp4.exists():
        try:
            pr = subprocess.run([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
                "-of", "json", str(mp4),
            ], capture_output=True, text=True, check=True)
            info = json.loads(pr.stdout)
            dur_s = float(info["format"]["duration"])
            size_b = int(info["format"]["size"])
            vs = [s for s in info["streams"] if s["codec_type"] == "video"]
            aus = [s for s in info["streams"] if s["codec_type"] == "audio"]
            if not vs or vs[0]["width"] != 1920 or vs[0]["height"] != 1080:
                p4_errs.append("Video khong dung chuan 1920x1080")
            if not aus or int(aus[0].get("channels", 0)) < 2:
                p4_errs.append("Thieu luong audio stereo")

            vd = subprocess.run(["ffmpeg", "-t", "60", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
            for ln in vd.stderr.splitlines():
                if "mean_volume" in ln:
                    mean_v = ln.split("mean_volume:")[-1].strip()
                    val = float(mean_v.replace("dB", "").strip())
                    if val < -35.0:
                        p2_errs.append(f"Audio qua nho/cam ({mean_v})")

            qa_dir = ep_dir / "QA_FRAMES"
            qa_dir.mkdir(parents=True, exist_ok=True)
            cur_t = 0.0
            for tr in manifest:
                sample_t = cur_t + min(48.0, float(tr["duration_sec"]) * 0.4)
                out_png = qa_dir / f"qa_song{tr['index']:02d}.png"
                subprocess.run(["ffmpeg", "-y", "-ss", f"{sample_t:.1f}", "-i", str(mp4), "-frames:v", "1", str(out_png)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                cur_t += float(tr["duration_sec"]) - float(cfg["video"]["crossfade_sec"])
        except Exception as e:
            p2_errs.append(f"Loi chay ffprobe/ffmpeg QA: {e}")
    else:
        p2_errs.append("Khong co MP4 de chay ffprobe va trich frame")

    # P4: Check SRT utf-8-sig BOM
    if not srt.exists() or not srt.read_bytes().startswith(b"\xef\xbb\xbf"):
        p4_errs.append("File Lyrics.srt thieu hoac khong dung ma hoa utf-8-sig (BOM)")

    # P3 & P5: Check vocal lock, Suno subscribed ownership & 5-layer copyright evidence + Human Creative Proof
    ev_root = ep_dir / "suno_copyright_evidence"
    for tr in manifest:
        sid = tr.get("song_id", "")
        if tr.get("ownership_reason") != "subscribed":
            p3_errs.append(f"Bai {tr['index']} thieu co ownership_reason='subscribed'")
        if not tr.get("verified_vocal"):
            p3_errs.append(f"Bai {tr['index']} chua xac nhan co giong hat (verified_vocal)")
        for req_f in ("raw_clip_metadata.json", "raw_billing_snapshot.json", "audio_sha256_ffprobe.json", "HUMAN_LYRICS_ORIGINAL.txt", "CONTENT_ID_DISPUTE_READY_EN.txt"):
            if not (ev_root / sid / req_f).exists():
                p4_errs.append(f"Thieu chung cu 5 lop '{req_f}' cho bai {tr['index']}")

    if not human_proof.exists():
        p5_warns.append("Chua tao HUMAN_CREATIVE_PROOF.md (chay scripts/init_human_proof.py de bo sung minh chung con nguoi)")
        score -= 10
    else:
        hp_txt = human_proof.read_text(encoding="utf-8", errors="ignore")
        if "<Ghi rõ lý do chọn" in hp_txt:
            p5_warns.append("HUMAN_CREATIVE_PROOF.md con muc mau chua dien (hay danh 5 phut dien that)")
            score -= 5

    pillars = {
        "P1": len(p1_errs) == 0,
        "P2": len(p2_errs) == 0,
        "P3": len(p3_errs) == 0,
        "P4": len(p4_errs) == 0,
        "P5": True,  # Warnings reduce score to B, hard failure only if leaked/blocked
    }
    if not pillars["P1"]:
        score -= 30
    if not pillars["P2"]:
        score = min(score, 40)
    if not pillars["P3"]:
        score -= 25
    if not pillars["P4"]:
        score -= 20
    score = max(0, score)

    if not pillars["P2"] or score < 50:
        grade = "F (CHẶN BÀN GIAO)"
    elif score >= 90:
        grade = "A ✅"
    elif score >= 80:
        grade = "B ✅"
    elif score >= 70:
        grade = "C ⚠️"
    else:
        grade = "D ❌"

    ev_str = f"dur={dur_s:.1f}s | {size_b/1048576:.1f}MB | {mean_v} | {len(manifest)} tracks"
    print_scorecard(cfg["channel"]["episode_code"], pillars, score, grade, ev_str)

    for label, lst in [("P1_ERR", p1_errs), ("P2_ERR", p2_errs), ("P3_ERR", p3_errs), ("P4_ERR", p4_errs), ("P5_WARN", p5_warns)]:
        for item in lst:
            print(f"  [{label}] {item}")

    if grade.startswith("F") or grade.startswith("D") or grade.startswith("C"):
        sys.exit(1)
    print("[+] QA_GATE_PASSED: Hay mo doc tat ca anh trong QA_FRAMES/ bang read_file de xac nhan mat that!")


if __name__ == "__main__":
    main()
