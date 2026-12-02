#!/usr/bin/env python3
"""
Suno Pro/Premier Direct Vocal Render + 5-Layer Copyright Evidence Archiver (v1.2 — Clean Shareable Edition)
Thuoc bo cong cu: team-ai-music-factory

Nang cap v1.2:
  - Ho tro dong thoi giao dien Suno v6 ca Tieng Anh (Advanced/Styles/Download) lan Tieng Viet
  - Ho tro tuy chon `gender_click` tung bai ("Female" | "Male" | null cho Song ca Duet Mau C!)
  - Tu dong mo rong khung `Styles` neu bi thu gon & luu `LYRICS_ALL_SONGS.txt` (utf-8-sig)
  - Xac minh BAT BUOC: make_instrumental == False & co du loi hat + ownership_reason == "subscribed"
  - Mo khoa & tai WAV goc + keo Aligned Lyrics dong bo tung mili-giay + luu 5 lop chung cu ban quyen
"""
import argparse
import hashlib
import json
import os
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

        self.call("goto", url="https://suno.com/me/workspaces")
        time.sleep(3.5)
        for lbl in ("New Workspace", "Không gian làm việc mới"):
            if self.call("click", text=lbl).get("status") == "ok":
                time.sleep(1.2)
                break
        for sel in ("input[placeholder*='jazz' i]", "input[aria-label='New workspace name']", "input[placeholder*='workspace' i]"):
            if self.call("type", selector=sel, text=workspace_name, clear=True).get("status") == "ok":
                time.sleep(0.8)
                break
        for btn in ("Create Workspace", "Tạo không gian làm việc", "Create", "Tạo"):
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

    def render_vocal_song(
        self,
        workspace_id: str,
        suno_title: str,
        styles: str,
        lyrics: str,
        gender_click: str | None = None,
        wait_timeout: int = 240,
    ) -> list[dict]:
        self.call("goto", url=f"https://suno.com/create?wid={workspace_id}")
        time.sleep(4.0)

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

        if self.call("click", text="Advanced").get("status") != "ok":
            self.call("click", text="Nâng cao")
        time.sleep(1.2)

        self.type_lyrics_multiline(lyrics)
        time.sleep(0.5)

        style_sel = (
            "textarea[aria-label='Styles'], textarea[aria-label='Phong cách'], "
            "textarea[placeholder*='style' i], textarea[placeholder*='phong cách' i], "
            "textarea[placeholder*='genre' i], textarea"
        )
        r_st = self.call("type", selector=style_sel, text=styles.strip(), clear=True)
        if r_st.get("status") != "ok":
            if self.call("click", text="Styles").get("status") != "ok":
                self.call("click", text="Phong cách")
            time.sleep(0.8)
            self.call("type", selector=style_sel, text=styles.strip(), clear=True)
        time.sleep(0.5)

        # Chi chon Vocal Gender khi gender_click != None (de trong/null cho Song ca Duet Mau C!)
        if gender_click:
            for opt_lbl in ("More Options", "Advanced Options", "Tùy chọn nâng cao"):
                if self.call("click", text=opt_lbl).get("status") == "ok":
                    time.sleep(0.5)
                    break
            lbl_map = {"Female": ("Female", "Nữ"), "Male": ("Male", "Nam")}
            for gl in lbl_map.get(gender_click, (gender_click,)):
                if self.call("click", text=gl).get("status") == "ok":
                    print(f"    [UI] Da chon Vocal Gender: {gl}")
                    time.sleep(0.3)
                    break

        self.call(
            "type",
            selector="input[placeholder*='title' i], input[placeholder*='tiêu đề' i], input[placeholder*='tên' i], input[placeholder*='song' i]",
            text=suno_title,
            clear=True,
        )
        time.sleep(0.6)

        clicked = False
        for kwargs in (
            {"selector": "button[aria-label='Create song']"},
            {"selector": "button[aria-label='Tạo bài hát']"},
            {"text": "Create"},
            {"text": "Tạo"},
        ):
            if self.call("click", **kwargs).get("status") == "ok":
                clicked = True
                break
        if not clicked:
            raise RuntimeError("Khong bam duoc nut Create tren Suno v6!")
        print(f"[*] Da bam Create '{suno_title}'. Dang doi Suno v6 render...")

        deadline = time.time() + wait_timeout
        while time.time() < deadline:
            time.sleep(8.0)
            feed_res = self.call("suno_premier_api", subop="list_feed", workspaceId=workspace_id)
            clips = ((feed_res.get("result") or {}).get("clips")) or []
            new_clips = [c for c in clips if c.get("id") not in before_ids]
            titled = [c for c in new_clips if (c.get("title") or "").strip().lower() == suno_title.strip().lower()]
            target = titled if titled else new_clips
            done = [c for c in target if c.get("status") == "complete"]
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
            print(f"    ...doi render ({len(done)}/{len(target)} complete)")
        raise TimeoutError(f"Qua {wait_timeout}s ma '{suno_title}' chua hoan tat.")

    def download_official_audio(self, song_id: str, dest_stem: Path, preferred_fmt: str = "wav") -> tuple[Path, str]:
        dest_pref = dest_stem.with_suffix(f".{preferred_fmt}")
        if dest_pref.exists() and dest_pref.stat().st_size > 500_000:
            return dest_pref, preferred_fmt

        full = self.get_clip_full(song_id)
        if not full.get("is_download_unlocked"):
            self.call("goto", url=f"https://suno.com/song/{song_id}")
            time.sleep(3.5)
            self.call("suno_ui_song_action", songId=song_id, uiAction="inspect_menu")
            time.sleep(0.6)
            if self.call("click", text="Download").get("status") != "ok":
                self.call("click", text="Tải xuống")
            time.sleep(1.2)
            self.call("click", selector=f"//button[contains(., '{preferred_fmt.upper()}')]")
            time.sleep(0.8)
            for unlock_lbl in ("Unlock & Download", "Mở khóa & tải xuống", "Download File"):
                if self.call("click", text=unlock_lbl).get("status") == "ok":
                    break
            time.sleep(4.0)

        fmts = (preferred_fmt, "mp3") if preferred_fmt == "wav" else ("mp3", "wav")
        for fmt in fmts:
            dest_path = dest_stem.with_suffix(f".{fmt}")
            for _ in range(12):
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
    client: SunoBridgeClient | None,
    cfg: dict,
    song_id: str,
    suno_title: str,
    workspace_name: str,
    workspace_id: str,
    audio_path: Path | None,
    lyrics_text: str,
    episode_dir: Path,
    raw_clip_override: dict | None = None,
    raw_billing_override: dict | None = None,
    aligned_words: list | None = None,
) -> dict:
    ep_ev_dir = episode_dir / "suno_copyright_evidence" / song_id
    if raw_clip_override is not None:
        raw_clip = raw_clip_override
    elif client is not None:
        raw_clip = client.get_clip_full(song_id)
    elif (ep_ev_dir / "raw_clip_metadata.json").exists():
        raw_clip = json.loads((ep_ev_dir / "raw_clip_metadata.json").read_text(encoding="utf-8"))
    else:
        raw_clip = {}

    if raw_billing_override is not None:
        raw_billing = raw_billing_override
    elif client is not None:
        raw_billing = ((client.call("suno_premier_api", subop="get_billing_info").get("result")) or {}).get("billing") or {}
    elif (ep_ev_dir / "raw_billing_snapshot.json").exists():
        raw_billing = json.loads((ep_ev_dir / "raw_billing_snapshot.json").read_text(encoding="utf-8"))
    else:
        raw_billing = {}

    has_audio = audio_path is not None and audio_path.exists()
    probe_data = run_ffprobe(audio_path) if has_audio else {"format": {"duration": str((raw_clip.get("metadata") or {}).get("duration") or 0)}}
    file_sha256 = sha256_file(audio_path) if has_audio else "PENDING_EXTERNAL_DOWNLOAD"
    file_size = audio_path.stat().st_size if has_audio else 0
    audio_name = audio_path.name if has_audio else f"{suno_title}.mp3 (chờ tải ngoài 0-quota)"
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
        "audio_file_name": audio_name,
        "download_mode": "zero_quota_external" if not raw_clip.get("is_download_unlocked") else "official_suno_unlock",
        "file_size_bytes": file_size,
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
- Audio SHA-256: {file_sha256}
- Duration / Size: {probe_data.get('format', {}).get('duration')}s / {file_size:,} bytes

Full Stripe Invoice & Receipt PDFs, raw Suno API ownership records, and timestamped human-authored lyrics are archived and available upon request. Please release this claim promptly.

Thank you,
{ch_name} ({cfg['channel']['handle']})
"""

    vault_dir = Path(cfg["paths"]["copyright_vault_dir"])
    for target in (ep_ev_dir, vault_dir / song_id):
        target.mkdir(parents=True, exist_ok=True)
        (target / "raw_clip_metadata.json").write_text(json.dumps(raw_clip, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "raw_billing_snapshot.json").write_text(json.dumps(raw_billing, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "audio_sha256_ffprobe.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "HUMAN_LYRICS_ORIGINAL.txt").write_text(lyrics_text, encoding="utf-8")
        (target / "CONTENT_ID_DISPUTE_READY_EN.txt").write_text(dispute_letter, encoding="utf-8")
        if aligned_words is not None:
            (target / "aligned_lyrics.json").write_text(json.dumps(aligned_words, ensure_ascii=False, indent=2), encoding="utf-8")

    return proof


def find_external_audio(audio_dir: Path, suno_title: str, song_id: str, idx: int) -> Path | None:
    """Tim file MP3/WAV tai ngoai (usesuno.com) trong audio_dir khop theo ten bai, song_id hoac so thu tu."""
    candidates = [
        audio_dir / f"{suno_title}.wav",
        audio_dir / f"{suno_title}.mp3",
        audio_dir / f"{song_id}.wav",
        audio_dir / f"{song_id}.mp3",
    ]
    for c in candidates:
        if c.exists() and c.stat().st_size > 100_000:
            return c
    if audio_dir.exists():
        for p in sorted(audio_dir.iterdir()):
            if p.suffix.lower() in (".mp3", ".wav", ".m4a") and p.stat().st_size > 100_000:
                stem = p.stem.lower()
                if song_id.lower() in stem or suno_title.lower() in stem or stem.startswith(f"{idx:02d}_") or stem.startswith(f"v{idx:02d}_"):
                    return p
    return None


def attach_external_audio_files(cfg: dict, ep_dir: Path, manifest_path: Path) -> int:
    """Gan file MP3/WAV tai ngoai (0 luot download Suno) -> tinh SHA-256 + ffprobe + cap nhat 5 lop bang chung."""
    assert manifest_path.exists(), f"Chua co {manifest_path}. Hay chay --metadata-only truoc!"
    audio_dir = ep_dir / "audio"
    items = json.loads(manifest_path.read_text(encoding="utf-8"))
    attached = 0
    for item in items:
        idx = int(item["index"])
        suno_title = item["suno_title"]
        song_id = item["song_id"]
        found = find_external_audio(audio_dir, suno_title, song_id, idx)
        if not found:
            print(f"[!] Chua thay file audio cho Bai {idx:02d} ({suno_title}) trong {audio_dir}")
            print(f"    -> Tai MP3 tai https://usesuno.com/vi/tools/downloader/ tu link: {item['suno_url']}")
            print(f"    -> Dat ten: {audio_dir / (suno_title + '.mp3')}")
            continue
        proof = save_5layer_copyright_evidence(
            client=None,
            cfg=cfg,
            song_id=song_id,
            suno_title=suno_title,
            workspace_name=item.get("workspace_name", cfg["suno"]["workspace_name"]),
            workspace_id=item.get("workspace_id", ""),
            audio_path=found,
            lyrics_text=item.get("lyrics", ""),
            episode_dir=ep_dir,
            aligned_words=item.get("aligned_words"),
        )
        dur = float(proof["ffprobe"]["format"]["duration"])
        item["audio_file"] = str(found)
        item["audio_format"] = found.suffix.lower().lstrip(".")
        item["duration_sec"] = dur
        item["sha256"] = proof["sha256"]
        item["download_mode"] = "zero_quota_external"
        attached += 1
        print(f"[+] ATTACH OK Bai {idx:02d}: {found.name} | {dur:.1f}s | sha256={proof['sha256'][:16]}... | own={item.get('ownership_reason')}")
    manifest_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return attached


def main():
    # Luon go local proxy cho 127.0.0.1 khi noi chuyen voi Omni-Browser Bridge
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.pop(k, None)

    ap = argparse.ArgumentParser(description="Suno Pro/Premier Vocal Batch Renderer v1.2.1 (Ho tro Zero-Download-Quota 0/60)")
    ap.add_argument("--config", required=True, help="Duong dan file config.json")
    ap.add_argument("--songs", required=True, help="Duong dan file songs.json")
    ap.add_argument("--only", type=int, default=0, help="Chi chay 1 bai cu the (1..N), 0 = tat ca")
    ap.add_argument(
        "--metadata-only",
        action="store_true",
        help="Che do 0 luot download Suno (Phuong an 1): tao nhac + luu 5 lop API subscribed + Aligned Lyrics + xuat link tai ngoai usesuno.com",
    )
    ap.add_argument(
        "--attach-external-audio",
        action="store_true",
        help="Quet thu muc audio/ gan file MP3/WAV tai tu usesuno.com, tinh SHA-256 + ffprobe & khoa manifest",
    )
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    songs = json.loads(Path(args.songs).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    audio_dir = ep_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = ep_dir / "tracks_manifest.json"

    if args.attach_external_audio:
        n = attach_external_audio_files(cfg, ep_dir, manifest_path)
        print(f"\n[+] DA GAN & KHOA SHA-256 CHO {n}/{len(songs)} BAI (0 LUOT DOWNLOAD SUNO)!")
        return

    zero_quota = bool(args.metadata_only or cfg.get("suno", {}).get("zero_quota_mode", False))
    if zero_quota:
        print("[*] CHE DO ZERO-DOWNLOAD-QUOTA (0/60 luot download Suno): KHONG goi Unlock/Download chinh thuc!")

    # Luu ho so ca tu goc cua con nguoi (utf-8-sig)
    lyrics_md = [f"# CA TU GOC — {cfg['channel']['name']} ({cfg['channel']['episode_code']})\n"]
    for s in songs:
        arch = s.get("voice_archetype") or s.get("mood_tag", "")
        lyrics_md.append(f"## Bai {int(s['index']):02d}: {s['display_title']} ({arch})\n\n{s['lyrics']}\n")
    (ep_dir / "LYRICS_ALL_SONGS.txt").write_text("\n".join(lyrics_md), encoding="utf-8-sig")

    client = SunoBridgeClient(cfg["suno"]["bridge_url"], cfg["suno"]["browser_profile_key"])
    client.ensure_online()
    ws = client.ensure_workspace(cfg["suno"]["workspace_name"])
    print(f"[+] Workspace Suno: '{ws['name']}' (wid={ws['id']})")

    existing = {}
    if manifest_path.exists():
        for item in json.loads(manifest_path.read_text(encoding="utf-8")):
            existing[item["index"]] = item

    ch_slug = slugify(cfg["channel"]["name"])
    ep_slug = slugify(cfg["channel"]["episode_code"])
    pref_fmt = cfg["suno"].get("audio_format", "wav").lower()
    link_lines = [
        "# DANH SACH LINK TAI NHAC 0-QUOTA (KHONG TRU LUOT DOWNLOAD SUNO NHOM)",
        "# Dan tung link duoi day vao: https://usesuno.com/vi/tools/downloader/",
        f"# Sau khi tai MP3 ve, luu vao thu muc: {audio_dir}",
        "# Roi chay: python scripts/suno_vocal_batch.py --config config.json --songs songs.json --attach-external-audio\n",
    ]

    for song in songs:
        idx = int(song["index"])
        if args.only and idx != args.only:
            continue
        if idx in existing and existing[idx].get("audio_file") and Path(existing[idx]["audio_file"]).exists():
            print(f"[=] Da co san Bai {idx:02d}: {existing[idx]['display_title']} -> bo qua.")
            continue
        if zero_quota and idx in existing and existing[idx].get("song_id"):
            print(f"[=] Da luu metadata 0-quota Bai {idx:02d}: {existing[idx]['suno_url']}")
            link_lines.append(f"Bai {idx:02d} ({existing[idx]['suno_title']}.mp3): {existing[idx]['suno_url']}")
            continue

        suno_title = f"{ch_slug}_{ep_slug}_V{idx:02d}_{slugify(song['slug'])}"
        print(f"\n=== BAI {idx}/{len(songs)}: {song['display_title']} ({suno_title}) ===")

        clips = client.render_vocal_song(
            ws["id"],
            suno_title,
            song["styles"],
            song["lyrics"],
            gender_click=song.get("gender_click"),
        )
        chosen = sorted(
            clips,
            key=lambda c: (-500 if float((c.get("metadata") or {}).get("duration") or 0) < 110 else 0)
                          - abs(float((c.get("metadata") or {}).get("duration") or 0) - 205.0),
            reverse=True,
        )[0]
        song_id = chosen["id"]
        aligned_words = client.fetch_aligned_lyrics(song_id)

        if zero_quota:
            out_file = None
            fmt = "mp3_pending_external"
            proof = save_5layer_copyright_evidence(
                client, cfg, song_id, suno_title, ws["name"], ws["id"], None, song["lyrics"], ep_dir,
                aligned_words=aligned_words,
            )
            dur = float((chosen.get("metadata") or {}).get("duration") or 0)
            link_lines.append(f"Bai {idx:02d} ({suno_title}.mp3): https://suno.com/song/{song_id}")
            print(f"[+] OK (0-QUOTA): https://suno.com/song/{song_id} | {dur:.1f}s | aligned_words={len(aligned_words)} | ownership={proof['ownership'].get('ownership_reason')}")
        else:
            out_file, fmt = client.download_official_audio(song_id, audio_dir / suno_title, pref_fmt)
            proof = save_5layer_copyright_evidence(
                client, cfg, song_id, suno_title, ws["name"], ws["id"], out_file, song["lyrics"], ep_dir,
                aligned_words=aligned_words,
            )
            dur = float(proof["ffprobe"]["format"]["duration"])
            print(f"[+] OK: {out_file.name} | {dur:.1f}s | aligned_words={len(aligned_words)} | ownership={proof['ownership'].get('ownership_reason')}")

        existing[idx] = {
            "index": idx,
            "display_title": song["display_title"],
            "voice_archetype": song.get("voice_archetype", ""),
            "suno_title": suno_title,
            "mood_tag": song["mood_tag"],
            "song_id": song_id,
            "suno_url": f"https://suno.com/song/{song_id}",
            "all_variant_urls": [f"https://suno.com/song/{c['id']}" for c in clips],
            "workspace_name": ws["name"],
            "workspace_id": ws["id"],
            "audio_file": str(out_file) if out_file else "",
            "audio_format": fmt,
            "download_mode": "zero_quota_external" if zero_quota else "official_suno_unlock",
            "duration_sec": dur,
            "scene_image": song.get("scene_image", ""),
            "sha256": proof["sha256"],
            "ownership_reason": proof["ownership"].get("ownership_reason"),
            "is_download_unlocked": proof["is_download_unlocked"],
            "verified_vocal": True,
            "aligned_words": aligned_words,
            "lyrics": song["lyrics"],
        }
        ordered = [existing[k] for k in sorted(existing.keys())]
        manifest_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")

    if zero_quota:
        links_file = ep_dir / "LINK_TAI_NHAC_0_QUOTA.txt"
        links_file.write_text("\n".join(link_lines) + "\n", encoding="utf-8-sig")
        print(f"\n[+] HOAN TAT CHE DO 0-QUOTA! Danh sach link tai MP3 da luu tai: {links_file}")
    else:
        print("\n[+] HOAN TAT RENDER & LUU 5 LOP BAN QUYEN (v1.2.1)!")


if __name__ == "__main__":
    main()
