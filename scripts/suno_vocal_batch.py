#!/usr/bin/env python3
"""
Suno Pro/Premier Direct Vocal Render + 5-Layer Copyright Evidence Archiver (Clean Shareable Edition)
Thuoc bo cong cu: team-ai-music-factory

Tinh nang:
  1. Ket noi Chrome Extension Bridge (http://127.0.0.1:8766) tren Profile da dang nhap Suno tra phi.
  2. Tu dong tim hoac tao Workspace rieng theo ten kenh (1 Kenh = 1 Workspace).
  3. Nhap loi bai hat tung dong vao Lexical editor [contenteditable='true'] + Styles + Title chuan.
  4. Xac minh BAT BUOC: make_instrumental == False & co du loi hat (chong loi ra nhac khong loi).
  5. Mo khoa ban hay nhat & tai file WAV goc khong nen qua S3 URL chinh thuc (fallback MP3 320k).
  6. Keo Aligned Lyrics dong bo tung mili-giay tu Suno API.
  7. Tu dong dong goi BO CHUNG CU BAN QUYEN 5 LOP + thu khang cao Content ID dien san.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def slugify(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text.strip()).strip("_")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_ffprobe(audio_path: Path) -> dict:
    pr = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size,bit_rate,format_name:stream=codec_name,sample_rate,channels",
            "-of", "json", str(audio_path),
        ],
        capture_output=True, text=True, check=True,
    )
    return json.loads(pr.stdout)


class SunoBridgeClient:
    def __init__(self, bridge_url: str, profile: str):
        self.bridge_url = bridge_url.rstrip("/")
        self.profile = profile

    def ensure_online(self) -> None:
        with urllib.request.urlopen(f"{self.bridge_url}/status", timeout=5) as resp:
            if resp.status != 200:
                raise RuntimeError("Chrome Bridge chua san sang. Hay chay tools/browser-bridge/server/start_bridge.bat")

    def call(self, action: str, timeout: int = 35, **kwargs) -> dict:
        payload = {"action": action, "profile": self.profile, **kwargs}
        req = urllib.request.Request(
            f"{self.bridge_url}/action",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def ensure_workspace(self, workspace_name: str) -> dict:
        self.call("goto", url="https://suno.com/create")
        time.sleep(3.5)
        res = self.call("suno_premier_api", subop="list_workspaces")
        projects = ((res.get("result") or {}).get("projects")) or []
        for p in projects:
            if (p.get("name") or "").strip().lower() == workspace_name.strip().lower():
                return {"id": p["id"], "name": p["name"], "created": False}

        # UI creation fallback (ho tro ca giao dien tieng Viet & tieng Anh)
        self.call("goto", url="https://suno.com/me/workspaces")
        time.sleep(3.5)
        for lbl in ("Không gian làm việc mới", "New Workspace"):
            if self.call("click", text=lbl).get("status") == "ok":
                time.sleep(1.2)
                break
        for sel in ("input[placeholder*='jazz' i]", "input[aria-label='New workspace name']", "input[placeholder*='workspace' i]"):
            if self.call("type", selector=sel, text=workspace_name, clear=True).get("status") == "ok":
                time.sleep(0.8)
                break
        for btn in ("Tạo không gian làm việc", "Create Workspace", "Create", "Tạo"):
            if self.call("click", text=btn).get("status") == "ok":
                time.sleep(3.0)
                break

        res2 = self.call("suno_premier_api", subop="list_workspaces")
        for p in ((res2.get("result") or {}).get("projects")) or []:
            if (p.get("name") or "").strip().lower() == workspace_name.strip().lower():
                return {"id": p["id"], "name": p["name"], "created": True}
        raise RuntimeError(f"Khong tao/tim thay Workspace '{workspace_name}'. Hay tao thu cong tren suno.com/me/workspaces.")

    def get_clip_full(self, song_id: str) -> dict:
        r = self.call("suno_premier_api", subop="get_clip_full", songId=song_id)
        return (r.get("result") or {}).get("raw") or {}

    def type_lyrics_multiline(self, lyrics_text: str) -> None:
        lines = [ln.strip() for ln in lyrics_text.strip().splitlines()]
        first = True
        for ln in lines:
            text_val = ln if ln else " "
            r = self.call(
                "type",
                selector="[contenteditable='true']",
                text=text_val,
                clear=first,
                press_enter=True,
            )
            if r.get("status") != "ok":
                raise RuntimeError(f"Khong nhap duoc loi vao Lexical editor: {r}")
            first = False
            time.sleep(0.06)

    def render_vocal_song(self, workspace_id: str, suno_title: str, styles: str, lyrics: str, wait_timeout: int = 220) -> list[dict]:
        self.call("goto", url=f"https://suno.com/create?wid={workspace_id}")
        time.sleep(3.5)

        before_res = self.call("suno_premier_api", subop="list_feed", workspaceId=workspace_id)
        before_clips = ((before_res.get("result") or {}).get("clips")) or []
        valid_existing = []
        for c in before_clips:
            if (c.get("title") or "").strip().lower() == suno_title.strip().lower() and c.get("status") == "complete":
                fc = self.get_clip_full(c["id"])
                meta = fc.get("metadata") or {}
                if not meta.get("make_instrumental") and len((meta.get("prompt") or "").strip()) > 40:
                    valid_existing.append(fc)
        if valid_existing:
            print(f"[+] Tai su dung {len(valid_existing)} ban CO LOI da tao san cho '{suno_title}'.")
            return valid_existing
        before_ids = {c["id"] for c in before_clips if c.get("id")}

        if self.call("click", text="Nâng cao").get("status") != "ok":
            self.call("click", text="Advanced")
        time.sleep(1.2)

        self.type_lyrics_multiline(lyrics)
        time.sleep(0.5)

        self.call(
            "type",
            selector="textarea[aria-label='Styles'], textarea[aria-label='Phong cách'], textarea[placeholder*='style' i], textarea[placeholder*='phong cách' i], textarea",
            text=styles.strip(),
            clear=True,
        )
        time.sleep(0.5)

        self.call(
            "type",
            selector="input[placeholder*='title' i], input[placeholder*='tiêu đề' i], input[placeholder*='tên' i], input[placeholder*='bài' i]",
            text=suno_title,
            clear=True,
        )
        time.sleep(0.6)

        if self.call("click", selector="button[aria-label='Create song'], button[aria-label='Tạo bài hát']").get("status") != "ok":
            if self.call("click", text="Tạo").get("status") != "ok":
                self.call("click", text="Create")
        print(f"[*] Da bam Create '{suno_title}'. Dang doi Suno render...")

        deadline = time.time() + wait_timeout
        while time.time() < deadline:
            time.sleep(7.0)
            feed_res = self.call("suno_premier_api", subop="list_feed", workspaceId=workspace_id)
            clips = ((feed_res.get("result") or {}).get("clips")) or []
            new_clips = [
                c for c in clips
                if c.get("id") not in before_ids
                and (c.get("title") or "").strip().lower() == suno_title.strip().lower()
            ]
            done = [c for c in new_clips if c.get("status") == "complete"]
            if len(done) >= 2 or (len(done) >= 1 and time.time() > deadline - 100):
                full_clips = [self.get_clip_full(c["id"]) for c in done]
                vocal_clips = [
                    fc for fc in full_clips
                    if not (fc.get("metadata") or {}).get("make_instrumental")
                    and len(((fc.get("metadata") or {}).get("prompt") or "").strip()) > 40
                ]
                if not vocal_clips:
                    raise RuntimeError(f"CANH BAO: Suno tao ra nhac khong loi cho '{suno_title}'! Hay kiem tra lai form.")
                return vocal_clips
            print(f"    ...doi render ({len(done)}/{len(new_clips)} complete)")
        raise TimeoutError(f"Qua {wait_timeout}s ma '{suno_title}' chua hoan tat.")

    def download_official_audio(self, song_id: str, dest_stem: Path, preferred_fmt: str = "wav") -> tuple[Path, str]:
        dest_pref = dest_stem.with_suffix(f".{preferred_fmt}")
        if dest_pref.exists() and dest_pref.stat().st_size > 500_000:
            return dest_pref, preferred_fmt

        full = self.get_clip_full(song_id)
        if not full.get("is_download_unlocked"):
            self.call("goto", url=f"https://suno.com/song/{song_id}")
            time.sleep(3.2)
            self.call("suno_ui_song_action", songId=song_id, uiAction="inspect_menu")
            time.sleep(0.5)
            self.call("click", text="Tải xuống")
            time.sleep(1.2)
            self.call("click", selector=f"//button[contains(., '{preferred_fmt.upper()}')]")
            time.sleep(0.8)
            if self.call("click", text="Mở khóa & tải xuống").get("status") != "ok":
                self.call("click", text="Unlock & Download")
            time.sleep(3.5)

        fmts = (preferred_fmt, "mp3") if preferred_fmt == "wav" else ("mp3", "wav")
        for fmt in fmts:
            dest_path = dest_stem.with_suffix(f".{fmt}")
            for attempt in range(12):
                r_dl = self.call("suno_premier_api", subop="get_download_url", songId=song_id, name=fmt)
                dl_url = (r_dl.get("result") or {}).get("download_url")
                if dl_url:
                    dest_path.parent.mkdir(parents=True, exist_ok=True)
                    req = urllib.request.Request(dl_url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=90) as resp, open(dest_path, "wb") as f:
                        f.write(resp.read())
                    if dest_path.exists() and dest_path.stat().st_size > 200_000:
                        return dest_path, fmt
                time.sleep(3.0)
        raise TimeoutError(f"Khong tai duoc S3 URL cho {song_id}")

    def fetch_aligned_lyrics(self, song_id: str) -> list:
        r = self.call("suno_premier_api", subop="get_aligned_lyrics", songId=song_id)
        words = (r.get("result") or {}).get("aligned_words")
        return words if isinstance(words, list) else []


def save_5layer_copyright_evidence(
    client: SunoBridgeClient,
    cfg: dict,
    song_id: str,
    suno_title: str,
    workspace_name: str,
    workspace_id: str,
    audio_path: Path,
    lyrics_text: str,
    episode_dir: Path,
) -> dict:
    raw_clip = client.get_clip_full(song_id)
    raw_billing = ((client.call("suno_premier_api", subop="get_billing_info").get("result")) or {}).get("billing") or {}
    probe_data = run_ffprobe(audio_path)
    file_sha256 = sha256_file(audio_path)
    ownership = raw_clip.get("ownership") or {}
    created_at = raw_clip.get("created_at") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    suno_cfg = cfg["suno"]
    ch_name = cfg["channel"]["name"]

    proof = {
        "song_id": song_id,
        "suno_title": suno_title,
        "suno_url": f"https://suno.com/song/{song_id}",
        "workspace_name": workspace_name,
        "workspace_id": workspace_id,
        "audio_file_name": audio_path.name,
        "file_size_bytes": audio_path.stat().st_size,
        "sha256": file_sha256,
        "ownership": ownership,
        "is_download_unlocked": raw_clip.get("is_download_unlocked"),
        "suno_handle": raw_clip.get("handle") or suno_cfg.get("account_handle"),
        "created_at_utc": created_at,
        "billing_plan": (raw_billing.get("plan") or {}).get("name") or suno_cfg.get("plan_name"),
        "billing_active": raw_billing.get("is_active"),
        "invoice_number": suno_cfg.get("invoice_number"),
        "receipt_number": suno_cfg.get("receipt_number"),
        "ffprobe": probe_data,
        "archived_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    dispute_letter = f"""Subject: Commercial License & Ownership Proof — Original Paid Suno Audio Track

Hello YouTube Copyright / Content ID Review Team,

The music and original human-written Vietnamese lyrics used in this video were created directly by us under an active paid {proof['billing_plan']} subscription, which grants full commercial ownership and monetization rights under Suno's Terms of Service.

Verification Details:
- Account Email / Handle: {suno_cfg.get('account_email')} / @{proof['suno_handle']}
- Subscription Active: {proof['billing_active']} | Invoice #: {proof['invoice_number']} | Receipt #: {proof['receipt_number']}
- Server Ownership Flag: ownership_reason = "{ownership.get('ownership_reason', 'subscribed')}" | is_download_unlocked = {raw_clip.get('is_download_unlocked')}
- Suno Workspace: {workspace_name} ({workspace_id})
- Track Title / UUID: {suno_title} / {song_id}
- Original Suno URL: https://suno.com/song/{song_id}
- Created UTC: {created_at}
- Original Audio SHA-256: {file_sha256}
- Duration / Size: {probe_data.get('format', {}).get('duration')}s / {audio_path.stat().st_size:,} bytes

Full Stripe Invoice & Receipt PDFs, raw Suno API ownership records, and timestamped human-authored lyrics are archived and available upon request. Please release this claim promptly.

Thank you,
{ch_name} ({cfg['channel']['handle']})
"""

    vault_dir = Path(cfg["paths"]["copyright_vault_dir"])
    for target in (episode_dir / "suno_copyright_evidence" / song_id, vault_dir / song_id):
        target.mkdir(parents=True, exist_ok=True)
        (target / "raw_clip_metadata.json").write_text(json.dumps(raw_clip, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "raw_billing_snapshot.json").write_text(json.dumps(raw_billing, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "audio_sha256_ffprobe.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "HUMAN_LYRICS_ORIGINAL.txt").write_text(lyrics_text, encoding="utf-8")
        (target / "CONTENT_ID_DISPUTE_READY_EN.txt").write_text(dispute_letter, encoding="utf-8")

    return proof


def main():
    ap = argparse.ArgumentParser(description="Suno Pro/Premier Vocal Batch Renderer + 5-Layer Copyright Archiver")
    ap.add_argument("--config", required=True, help="Duong dan file config.json")
    ap.add_argument("--songs", required=True, help="Duong dan file songs.json")
    ap.add_argument("--only", type=int, default=0, help="Chi chay 1 bai cu the (1..N), 0 = tat ca")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    songs = json.loads(Path(args.songs).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    audio_dir = ep_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    client = SunoBridgeClient(cfg["suno"]["bridge_url"], cfg["suno"]["browser_profile_key"])
    client.ensure_online()
    ws = client.ensure_workspace(cfg["suno"]["workspace_name"])
    print(f"[+] Workspace Suno: '{ws['name']}' (wid={ws['id']})")

    manifest_path = ep_dir / "tracks_manifest.json"
    existing = {}
    if manifest_path.exists():
        for item in json.loads(manifest_path.read_text(encoding="utf-8")):
            existing[item["index"]] = item

    ch_slug = slugify(cfg["channel"]["name"])
    ep_slug = slugify(cfg["channel"]["episode_code"])
    pref_fmt = cfg["suno"].get("audio_format", "wav").lower()

    for song in songs:
        idx = int(song["index"])
        if args.only and idx != args.only:
            continue
        suno_title = f"{ch_slug}_{ep_slug}_V{idx:02d}_{slugify(song['slug'])}"
        print(f"\n=== BAI {idx}/{len(songs)}: {song['display_title']} ({suno_title}) ===")

        clips = client.render_vocal_song(ws["id"], suno_title, song["styles"], song["lyrics"])
        chosen = sorted(
            clips,
            key=lambda c: (-500 if float((c.get("metadata") or {}).get("duration") or 0) < 110 else 0)
                          - abs(float((c.get("metadata") or {}).get("duration") or 0) - 195.0),
            reverse=True,
        )[0]
        song_id = chosen["id"]
        out_file, fmt = client.download_official_audio(song_id, audio_dir / suno_title, pref_fmt)
        aligned_words = client.fetch_aligned_lyrics(song_id)
        proof = save_5layer_copyright_evidence(
            client, cfg, song_id, suno_title, ws["name"], ws["id"], out_file, song["lyrics"], ep_dir
        )
        dur = float(proof["ffprobe"]["format"]["duration"])
        print(f"[+] OK: {out_file.name} | {dur:.1f}s | aligned_words={len(aligned_words)} | ownership={proof['ownership'].get('ownership_reason')}")

        existing[idx] = {
            "index": idx,
            "display_title": song["display_title"],
            "suno_title": suno_title,
            "mood_tag": song["mood_tag"],
            "song_id": song_id,
            "suno_url": f"https://suno.com/song/{song_id}",
            "audio_file": str(out_file),
            "audio_format": fmt,
            "duration_sec": dur,
            "scene_image": song["scene_image"],
            "sha256": proof["sha256"],
            "ownership_reason": proof["ownership"].get("ownership_reason"),
            "is_download_unlocked": proof["is_download_unlocked"],
            "verified_vocal": True,
            "aligned_words": aligned_words,
            "lyrics": song["lyrics"],
        }
        ordered = [existing[k] for k in sorted(existing.keys())]
        manifest_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n[+] HOAN TAT RENDER & LUU 5 LOP BAN QUYEN!")


if __name__ == "__main__":
    main()
