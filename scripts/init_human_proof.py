#!/usr/bin/env python3
"""
Khoi tao Ho So Minh Chung Yeu To Con Nguoi (HUMAN_CREATIVE_PROOF.md) cho tung tap nhac.
- Tu dong nhung danh sach bai hat, Song UUID, SHA-256, file nguon da lop tu tracks_manifest.json.
- Khong bao gio nguy tao noi dung sua loi ho chu kenh: de ro cho trong de chu kenh tu ghi nhan
  quyet dinh sua loi, nghe chon ban va clip hau truong that trong 5-10 phut.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Generate Human-in-the-Loop Creative Proof template for an episode")
    ap.add_argument("--config", required=True, help="Duong dan config.json")
    ap.add_argument("--overwrite", action="store_true", help="Ghi de neu file da ton tai")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    manifest_path = ep_dir / "tracks_manifest.json"
    out_path = ep_dir / "HUMAN_CREATIVE_PROOF.md"

    if out_path.exists() and not args.overwrite:
        print(f"[i] File da ton tai (khong ghi de de bao toan ghi chep cua ban): {out_path}")
        return

    tpl_path = Path(__file__).resolve().parent.parent / "templates" / "HUMAN_CREATIVE_PROOF.example.md"
    tpl = tpl_path.read_text(encoding="utf-8")

    tracks = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    rows = [
        "| # | Tên bài hát | Suno UUID | SHA-256 (8 ký tự đầu) | Lý do chủ kênh chọn bản này (tự ghi thật) |",
        "| :---: | :--- | :--- | :---: | :--- |",
    ]
    for tr in tracks:
        sha8 = str(tr.get("sha256") or "")[:8] or "N/A"
        rows.append(
            f"| {tr['index']:02d} | {tr['display_title']} | `{tr.get('song_id', 'N/A')}` | `{sha8}` | `<Ghi rõ lý do chọn sau khi nghe thử>` |"
        )
    if len(rows) == 2:
        rows.append("| 01 | `<Tên bài>` | `<UUID>` | `<SHA256>` | `<Ghi rõ lý do chọn sau khi nghe thử>` |")

    content = (
        tpl.replace("{{CHANNEL_NAME}}", str(cfg["channel"]["name"]))
        .replace("{{CHANNEL_HANDLE}}", str(cfg["channel"]["handle"]))
        .replace("{{EPISODE_CODE}}", str(cfg["channel"]["episode_code"]))
        .replace("{{DATE}}", datetime.now().strftime("%d/%m/%Y"))
        .replace("{{TRACK_COUNT}}", str(len(tracks)))
        .replace("{{TRACKS_TABLE}}", "\n".join(rows))
    )
    ep_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print(f"[+] DA TAO HO SO DAU AN CON NGUOI: {out_path}")
    print("    -> Hay danh 5 phut dien that muc 1 (sua loi) & muc 2 (ly do chon ban) truoc khi chay QA!")


if __name__ == "__main__":
    main()
