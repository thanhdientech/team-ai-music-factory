#!/usr/bin/env python3
"""
FFmpeg Multi-Threaded / GPU Music Playlist Video Renderer (Clean Shareable Edition)
Thuoc bo cong cu: team-ai-music-factory

Tinh nang:
  - Ghep nhieu bai WAV thanh Master Audio crossfade 2.0s + chuan hoa -14 LUFS
  - Chuyen canh xfade dissolve muot giua cac tranh minh hoa 1920x1080
  - Lop hat bui nang / dom dom lap vo tan 12s (colorkey + overlay giu 100% mau goc, 0 am tim YUV!)
  - Song nhac Audio Visualizer FFT that 36 thanh doc truc tiep tu WAV
  - The Tracklist kinh mo Glassmorphism (ve icon Play tam giac vector, 0 o vuong thieu font)
  - Phu de loi bai hat tieng Viet ASS dong bo chinh xac tu Suno Aligned Lyrics + xuat .SRT utf-8-sig
  - Ho tro --preview (xuat 1 frame kiem mau truoc khi render full) & tu dong chon GPU (nvenc/qsv/amf/libx264)
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")


def find_vietnamese_font(preferred_names: list[str]) -> str:
    search_dirs = [
        Path(r"C:\Windows\Fonts"),
        Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
        Path("/usr/share/fonts"),
        Path("/System/Library/Fonts"),
    ]
    for name in preferred_names:
        for d in search_dirs:
            if d.exists():
                for p in d.rglob(name):
                    return str(p)
    return str(Path(r"C:\Windows\Fonts\arial.ttf"))


def fmt_mmss(sec: float) -> str:
    sec = max(0, int(round(sec)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh = ms // 3600000; ms %= 3600000
    mm = ms // 60000; ms %= 60000
    ss = ms // 1000; ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    hh = cs // 360000; cs %= 360000
    mm = cs // 6000; cs %= 6000
    ss = cs // 100; cs %= 100
    return f"{hh}:{mm:02d}:{ss:02d}.{cs:02d}"


def detect_best_encoder(requested: str = "auto") -> list[str]:
    if requested != "auto":
        return ["-c:v", requested, "-preset", "veryfast"]
    for enc, extra in [
        ("h264_nvenc", ["-c:v", "h264_nvenc", "-cq", "20", "-preset", "p4"]),
        ("h264_qsv", ["-c:v", "h264_qsv", "-global_quality", "20", "-preset", "veryfast", "-pix_fmt", "nv12"]),
        ("h264_amf", ["-c:v", "h264_amf", "-quality", "balanced"]),
    ]:
        r = subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x180:d=0.2", "-c:v", enc, "-f", "null", "-"],
            capture_output=True,
        )
        if r.returncode == 0:
            print(f"[+] Tu dong chon Hardware GPU Encoder: {enc}")
            return extra
    print("[+] Su dung CPU libx264 (veryfast, CRF 19)")
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]


def build_master_audio(tracks: list, master_wav: Path, crossfade_sec: float, target_lufs: float) -> list:
    n = len(tracks)
    timeline = []
    cur = 0.0
    for idx, t in enumerate(tracks):
        dur = float(t["duration_sec"])
        timeline.append({**t, "start_sec": cur, "end_sec": cur + dur})
        cur = cur + dur - (crossfade_sec if idx < n - 1 else 0.0)

    inputs = []
    fc = []
    for i, t in enumerate(tracks):
        inputs += ["-i", t["audio_file"]]
        fc.append(f"[{i}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a{i}]")
    prev = "a0"
    for i in range(1, n):
        nxt = f"cf{i}"
        fc.append(f"[{prev}][a{i}]acrossfade=d={crossfade_sec}:c1=tri:c2=tri[{nxt}]")
        prev = nxt
    fc.append(f"[{prev}]loudnorm=I={target_lufs}:TP=-1.0:LRA=11[aout]")
    master_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc),
        "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(master_wav),
    ], check=True)
    return timeline


def build_srt_and_ass(timeline: list, srt_out: Path, ass_out: Path, w: int, h: int) -> None:
    cues = []
    for tr in timeline:
        aw = tr.get("aligned_words") or []
        t_start = tr["start_sec"]
        if isinstance(aw, list) and len(aw) >= 10:
            cur_tokens, cur_s, cur_e = [], None, None

            def flush():
                nonlocal cur_tokens, cur_s, cur_e
                if cur_tokens and cur_s is not None:
                    line = re.sub(r"\s+", " ", re.sub(r"\[[^\]]+\]", "", " ".join(cur_tokens))).strip()
                    if len(line) >= 2:
                        s_t = t_start + float(cur_s)
                        e_t = t_start + float(cur_e if cur_e and cur_e > cur_s else cur_s + 2.5)
                        cues.append({"start": s_t, "end": max(s_t + 1.4, e_t), "text": line, "track_index": tr["index"]})
                cur_tokens, cur_s, cur_e = [], None, None

            for item in aw:
                w_raw = str(item.get("word") or "")
                st, en = item.get("start_s"), item.get("end_s")
                if st is None:
                    continue
                for pi, part in enumerate(w_raw.split("\n")):
                    cleaned = re.sub(r"\[[^\]]+\]", "", part).strip()
                    if pi > 0:
                        flush()
                    if cleaned:
                        if cur_s is None:
                            cur_s = st
                        cur_tokens.append(cleaned)
                        cur_e = en if en is not None else st + 0.5
                if w_raw.endswith("\n"):
                    flush()
            flush()
        else:
            lines = [ln.strip() for ln in (tr.get("lyrics") or "").splitlines() if ln.strip() and not ln.strip().startswith("[")]
            span = max(30.0, tr["duration_sec"] - 24.0)
            weights = [max(4, len(ln)) for ln in lines]
            tot_w = sum(weights) or 1
            cur = t_start + 12.0
            for ln, wt in zip(lines, weights):
                d = span * (wt / tot_w)
                cues.append({"start": cur, "end": cur + d, "text": ln, "track_index": tr["index"]})
                cur += d

    srt_out.parent.mkdir(parents=True, exist_ok=True)
    srt_out.write_text(
        "\n".join(f"{i}\n{fmt_srt_time(c['start'])} --> {fmt_srt_time(c['end'])}\n{c['text']}\n" for i, c in enumerate(cues, 1)),
        encoding="utf-8-sig",
    )

    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: LyricMain,Roboto,46,&H00EBFBFF,&H00B7E76E,&H001C120E,&H96000000,-1,0,0,0,100,100,0.5,0,1,3.0,2.0,2,620,100,145,1
Style: LyricNext,Roboto,28,&H00DFCEBA,&H00B7E76E,&H001C120E,&H80000000,0,0,0,0,100,100,0.3,0,1,2.0,1.2,2,620,100,98,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for idx, c in enumerate(cues):
        txt = c["text"].replace("{", "(").replace("}", ")")
        st, en = fmt_ass_time(c["start"]), fmt_ass_time(c["end"])
        ev.append(f"Dialogue: 1,{st},{en},LyricMain,,0,0,0,,{{\\fad(180,180)}}{txt}")
        if idx + 1 < len(cues) and cues[idx + 1]["track_index"] == c["track_index"]:
            nxt = cues[idx + 1]["text"].replace("{", "(").replace("}", ")")
            ev.append(f"Dialogue: 0,{st},{en},LyricNext,,0,0,0,,{{\\fad(180,180)}}{nxt}")
    ass_out.write_text(ass_header + "\n".join(ev) + "\n", encoding="utf-8-sig")


def render_scene_cards(cfg: dict, timeline: list, work_tmp: Path, w: int, h: int) -> list[Path]:
    f_bold = find_vietnamese_font(["Montserrat-Bold.ttf", "Roboto-Bold.ttf", "arialbd.ttf"])
    f_reg = find_vietnamese_font(["Montserrat-Regular.ttf", "Roboto-Regular.ttf", "arial.ttf"])
    f_it = find_vietnamese_font(["Montserrat-Italic.ttf", "Roboto-Italic.ttf", "ariali.ttf"])
    f_ch = ImageFont.truetype(f_bold, 28)
    f_hd = ImageFont.truetype(f_reg, 18)
    f_lbl = ImageFont.truetype(f_bold, 16)
    f_title = ImageFont.truetype(f_bold, 34)
    f_mood = ImageFont.truetype(f_it, 20)
    f_act = ImageFont.truetype(f_bold, 21)
    f_idle = ImageFont.truetype(f_reg, 19)

    av_path = Path(cfg["paths"].get("avatar_logo", ""))
    avatar_circle = None
    if av_path.exists():
        av = Image.open(av_path).convert("RGBA").resize((62, 62), Image.Resampling.LANCZOS)
        mask = Image.new("L", (62, 62), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 62, 62], fill=255)
        avatar_circle = (av, mask)

    wm_path = Path(cfg["paths"].get("watermark_logo", ""))
    wm_img = None
    if wm_path.exists():
        wm = Image.open(wm_path).convert("RGBA").resize((76, 76), Image.Resampling.LANCZOS)
        r, g, b, a = wm.split()
        wm_img = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(p * 0.58))))

    out_paths = []
    for active_idx, tr in enumerate(timeline):
        bg = Image.open(tr["scene_image"]).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        for y in range(h - 270, h):
            t = (y - (h - 270)) / 270.0
            d.line([(0, y), (w, y)], fill=(16, 22, 34, int(220 * (t ** 1.25))))

        # Header channel pill
        d.rounded_rectangle([44, 38, 380, 114], radius=38, fill=(18, 25, 38, 175), outline=(253, 230, 138, 130), width=2)
        if avatar_circle:
            av, mask = avatar_circle
            d.ellipse([51, 45, 117, 111], fill=(253, 230, 138, 230))
            ov.paste(av, (53, 47), mask)
        d.text((130, 48), cfg["channel"]["name"], font=f_ch, fill=(255, 252, 240, 255))
        d.text((130, 81), f"{cfg['channel']['handle']}  •  {cfg['channel'].get('tagline', '')}", font=f_hd, fill=(110, 231, 183, 245))

        # Left Frosted Glass Tracklist Card
        x1, y1, x2, y2 = 44, 140, 488, min(680, 210 + len(timeline) * 58)
        d.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=(18, 25, 38, 165), outline=(255, 255, 255, 50), width=1)
        d.text((x1 + 24, y1 + 20), cfg["channel"].get("episode_badge", "PLAYLIST"), font=f_lbl, fill=(110, 231, 183, 245))
        d.line([(x1 + 24, y1 + 48), (x2 - 24, y1 + 48)], fill=(255, 255, 255, 45), width=1)

        row_y = y1 + 64
        for j, item in enumerate(timeline):
            if j == active_idx:
                d.rounded_rectangle([x1 + 14, row_y - 6, x2 - 14, row_y + 48], radius=12, fill=(15, 24, 38, 220), outline=(110, 231, 183, 225), width=2)
                tx, ty = x1 + 28, row_y + 10
                d.polygon([(tx, ty), (tx, ty + 14), (tx + 12, ty + 7)], fill=(110, 231, 183, 255))
                d.text((x1 + 48, row_y + 3), f"{item['index']:02d}. {item['display_title']}", font=f_act, fill=(253, 230, 138, 255))
                d.text((x1 + 48, row_y + 27), f"{item['mood_tag']}  •  {fmt_mmss(item['duration_sec'])}", font=f_hd, fill=(226, 232, 240, 235))
                row_y += 66
            else:
                d.text((x1 + 28, row_y + 4), f"{item['index']:02d}. {item['display_title']}", font=f_idle, fill=(235, 240, 248, 215))
                d.text((x2 - 78, row_y + 5), fmt_mmss(item["duration_sec"]), font=f_hd, fill=(168, 183, 204, 210))
                row_y += 46

        d.text((54, h - 190), f"ĐANG PHÁT  •  {tr['index']:02d} / {len(timeline):02d}", font=f_lbl, fill=(110, 231, 183, 245))
        d.text((54, h - 166), tr["display_title"], font=f_title, fill=(255, 252, 240, 255))
        d.text((54, h - 122), tr["mood_tag"], font=f_mood, fill=(253, 230, 138, 235))
        d.rounded_rectangle([54, h - 78, 594, h - 70], radius=4, fill=(255, 255, 255, 70))
        d.text((54, h - 60), "00:00", font=f_hd, fill=(203, 213, 225, 225))
        d.text((536, h - 60), fmt_mmss(tr["duration_sec"]), font=f_hd, fill=(226, 232, 240, 245))

        if wm_img:
            ov.paste(wm_img, (w - 108, h - 108), wm_img)

        p = work_tmp / f"scene_card_{tr['index']:02d}.png"
        Image.alpha_composite(bg, ov).convert("RGB").save(p, "PNG")
        out_paths.append(p)
    return out_paths


def render_firefly_loop(work_tmp: Path, w: int, h: int, fps: int) -> Path:
    out_mp4 = work_tmp / "fireflies_12s_loop.mp4"
    n_frames = 12 * fps
    rng = np.random.default_rng(2026)
    n_p = 65
    x0, y0 = rng.uniform(0, w, n_p), rng.uniform(0, h, n_p)
    cx_cyc, cy_cyc = rng.choice([-1, 0, 1], n_p), rng.choice([1, 2], n_p)
    rad, phase, tw_cyc, warm = rng.uniform(2.5, 6.2, n_p), rng.uniform(0, 2 * math.pi, n_p), rng.choice([1, 2, 3], n_p), rng.uniform(0, 1, n_p)

    proc = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4),
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    for f in range(n_frames):
        u = f / n_frames
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        glow = np.zeros((h, w, 3), dtype=np.uint8)
        for k in range(n_p):
            x = int((x0[k] + cx_cyc[k] * 180.0 * math.sin(2 * math.pi * u + phase[k])) % w)
            y = int((y0[k] - cy_cyc[k] * h * u) % h)
            tw = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * tw_cyc[k] * u + phase[k]))
            r = max(2, int(rad[k] * (0.7 + 0.35 * tw)))
            c_g = (int(190 * tw), int(165 * tw), int(95 * tw)) if warm[k] > 0.35 else (int(95 * tw), int(195 * tw), int(155 * tw))
            c_c = (int(255 * tw), int(245 * tw), int(195 * tw)) if warm[k] > 0.35 else (int(195 * tw), int(255 * tw), int(225 * tw))
            cv2.circle(glow, (x, y), r + 6, c_g, -1, lineType=cv2.LINE_AA)
            cv2.circle(canvas, (x, y), max(1, r // 2), c_c, -1, lineType=cv2.LINE_AA)
        glow = cv2.GaussianBlur(glow, (17, 17), 0)
        proc.stdin.write(np.clip(glow.astype(np.uint16) + canvas.astype(np.uint16), 0, 255).astype(np.uint8).tobytes())
    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_visualizer_strip(master_wav: Path, work_tmp: Path, total_sec: float, fps: int) -> Path:
    out_mp4 = work_tmp / "visualizer_strip.mp4"
    vw, vh = 592, 84
    total_frames = int(math.ceil(total_sec * fps))
    with wave.open(str(master_wav), "rb") as wf:
        sr, nch = wf.getframerate(), wf.getnchannels()
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if nch == 2:
        samples = 0.5 * (samples[0::2] + samples[1::2])

    num_bars, win_size = 36, 2048
    hop = sr / fps
    hann = np.hanning(win_size).astype(np.float32)
    freqs = np.fft.rfftfreq(win_size, 1.0 / sr)
    edges = np.geomspace(65.0, 6200.0, num_bars + 1)
    masks = [(freqs >= edges[i]) & (freqs < edges[i + 1]) for i in range(num_bars)]

    spec = np.zeros((total_frames, num_bars), dtype=np.float32)
    for f in range(total_frames):
        s = max(0, int(f * hop) - win_size // 2)
        chunk = samples[s:s + win_size]
        if len(chunk) < win_size:
            chunk = np.pad(chunk, (0, win_size - len(chunk)))
        mag = np.abs(np.fft.rfft(chunk * hann))
        for b in range(num_bars):
            if np.any(masks[b]):
                spec[f, b] = np.mean(mag[masks[b]])

    spec = np.clip(spec / (np.percentile(spec, 98.5) + 1e-6), 0.0, 1.0) ** 0.72
    prev = np.zeros(num_bars, dtype=np.float32)
    colors = [(int(110 * (1 - b / 35) + 253 * (b / 35)), int(231 * (1 - b / 35) + 230 * (b / 35)), int(183 * (1 - b / 35) + 138 * (b / 35))) for b in range(num_bars)]

    proc = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{vw}x{vh}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4),
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    for f in range(total_frames):
        prev = 0.72 * prev + 0.28 * spec[f]
        strip = np.zeros((vh, vw, 3), dtype=np.uint8)
        for b in range(num_bars):
            bh = max(4, int(prev[b] * (vh - 8)))
            x1 = 8 + b * 16
            cv2.rectangle(strip, (x1, vh - 4 - bh), (x1 + 10, vh - 4), colors[b], -1)
        proc.stdin.write(strip.tobytes())
    proc.stdin.close()
    proc.wait()
    return out_mp4


def main():
    ap = argparse.ArgumentParser(description="FFmpeg Music Playlist 1080p Video Producer")
    ap.add_argument("--config", required=True, help="Duong dan config.json")
    ap.add_argument("--preview", action="store_true", help="Chi xuat 1 anh preview tai giay 45 de kiem tra mau goc")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    ep_dir = Path(cfg["paths"]["episode_dir"])
    manifest = json.loads((ep_dir / "tracks_manifest.json").read_text(encoding="utf-8"))
    vcfg = cfg["video"]
    w, h, fps = int(vcfg["width"]), int(vcfg["height"]), int(vcfg["fps"])
    cf_sec, target_lufs = float(vcfg["crossfade_sec"]), float(vcfg["target_lufs"])

    work_tmp = ep_dir / "_render_tmp"
    work_tmp.mkdir(parents=True, exist_ok=True)
    master_wav = ep_dir / "audio" / "Master_Loudnorm.wav"
    srt_out = ep_dir / "subtitles" / "Lyrics.srt"
    ass_out = ep_dir / "subtitles" / "Lyrics.ass"
    final_mp4 = ep_dir / "FINAL" / f"{cfg['channel']['name']}_{cfg['channel']['episode_code']}_1080p.mp4"

    timeline = build_master_audio(manifest, master_wav, cf_sec, target_lufs)
    total_sec = timeline[-1]["end_sec"]
    build_srt_and_ass(timeline, srt_out, ass_out, w, h)
    cards = render_scene_cards(cfg, timeline, work_tmp, w, h)
    ff_mp4 = render_firefly_loop(work_tmp, w, h, fps)
    vz_mp4 = render_visualizer_strip(master_wav, work_tmp, total_sec, fps)

    inputs, fc = [], []
    for i, (tr, png) in enumerate(zip(timeline, cards)):
        dur = float(tr["duration_sec"])
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(png)]
        fc.append(f"[{i}:v]format=yuv420p,drawbox=x=54:y={h-78}:w='max(4,min(540,540*t/{dur:.3f}))':h=8:color=#6EE7B7@0.95:t=fill[s{i}]")

    prev = "s0"
    offset = 0.0
    for i in range(1, len(timeline)):
        offset += float(timeline[i - 1]["duration_sec"]) - cf_sec
        fc.append(f"[{prev}][s{i}]xfade=transition=fade:duration={cf_sec:.2f}:offset={offset:.3f}[xf{i}]")
        prev = f"xf{i}"

    ff_idx = len(timeline)
    vz_idx = ff_idx + 1
    au_idx = ff_idx + 2
    inputs += ["-stream_loop", "-1", "-i", str(ff_mp4), "-i", str(vz_mp4), "-i", str(master_wav)]

    ass_esc = str(ass_out.resolve()).replace("\\", "/").replace(":", "\\:")
    fc.append(f"[{ff_idx}:v]colorkey=0x000000:0.14:0.25,format=yuva420p[ff]")
    fc.append(f"[{prev}][ff]overlay=0:0:shortest=1[v_ff]")
    fc.append(f"[{vz_idx}:v]colorkey=0x000000:0.12:0.08,format=yuva420p[vz]")
    fc.append(f"[v_ff][vz]overlay=x=640:y={h-102}:shortest=1[v_vz]")
    fc.append(f"[v_vz]ass='{ass_esc}',fade=t=in:st=0:d=1.5,fade=t=out:st={max(1.0, total_sec-2.5):.3f}:d=2.5,format=yuv420p[vout]")

    if args.preview:
        prev_png = ep_dir / "FINAL" / "PREVIEW_CHECK_FRAME.png"
        prev_png.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-ss", "45", "-frames:v", "1", str(prev_png)], check=True)
        print(f"[+] PREVIEW_OK: {prev_png}")
        return

    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    enc_args = detect_best_encoder(vcfg.get("encoder", "auto"))
    subprocess.run([
        "ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", f"{au_idx}:a:0", "-t", f"{total_sec:.3f}",
        *enc_args, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", str(final_mp4),
    ], check=True)

    chapters = [{"index": tr["index"], "title": tr["display_title"], "timestamp": fmt_mmss(tr["start_sec"]), "duration": fmt_mmss(tr["duration_sec"])} for tr in timeline]
    (ep_dir / "chapters_exact.json").write_text(json.dumps(chapters, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(work_tmp, ignore_errors=True)
    print(f"[+] RENDER HOAN TAT 100%: {final_mp4} ({final_mp4.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
