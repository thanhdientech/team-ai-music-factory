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


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    if not text:
        return 0
    bbox = draw.textbbox((0, 0), text, font=font)
    return max(0, int(bbox[2] - bbox[0]))


def fit_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_px: int) -> str:
    """Truncate text with ellipsis so rendered width strictly stays <= max_px."""
    text = (text or "").strip()
    if max_px <= 10 or text_width(draw, text, font) <= max_px:
        return text
    ell = "…"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        cand = text[:mid].rstrip(" ,.;:-–—(") + ell
        if text_width(draw, cand, font) <= max_px:
            lo = mid
        else:
            hi = mid - 1
    return (text[:lo].rstrip(" ,.;:-–—(") + ell) if lo > 0 else ell


def fit_font_and_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    start_size: int,
    min_size: int,
    max_px: int,
) -> tuple[ImageFont.FreeTypeFont, str]:
    """Scale font down from start_size to min_size to fit max_px, then truncate if still wider."""
    for sz in range(start_size, min_size - 1, -2):
        fnt = ImageFont.truetype(font_path, sz)
        if text_width(draw, text, fnt) <= max_px:
            return fnt, text
    fnt = ImageFont.truetype(font_path, min_size)
    return fnt, fit_text(draw, text, fnt, max_px)


def compute_timeline(tracks: list, crossfade_sec: float) -> list:
    n = len(tracks)
    timeline = []
    cur = 0.0
    for idx, t in enumerate(tracks):
        dur = float(t["duration_sec"])
        timeline.append({**t, "start_sec": cur, "end_sec": cur + dur})
        cur = cur + dur - (crossfade_sec if idx < n - 1 else 0.0)
    return timeline


def build_master_audio(tracks: list, master_wav: Path, crossfade_sec: float, target_lufs: float, reuse: bool = False) -> list:
    timeline = compute_timeline(tracks, crossfade_sec)
    if reuse and master_wav.exists() and master_wav.stat().st_size > 100_000:
        print(f"[=] Tai su dung Master Audio: {master_wav.name} ({master_wav.stat().st_size:,} bytes)")
        return timeline

    n = len(tracks)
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
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: LyricMain,Roboto,38,&H00EBFBFF,&H00B7E76E,&H001C120E,&H96000000,-1,0,0,0,100,100,0.4,0,1,3.2,1.8,2,635,125,160,1
Style: LyricNext,Roboto,25,&H00DFCEBA,&H00B7E76E,&H001C120E,&H80000000,0,0,0,0,100,100,0.2,0,1,2.2,1.2,2,635,125,114,1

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
    f_hd = ImageFont.truetype(f_reg, 17)
    f_lbl = ImageFont.truetype(f_bold, 16)
    f_mood = ImageFont.truetype(f_it, 19)
    f_act = ImageFont.truetype(f_bold, 20)
    f_idle = ImageFont.truetype(f_reg, 18)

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

        # Bottom contrast scrim (deep enough for daylight scenes)
        for y in range(h - 310, h):
            t = (y - (h - 310)) / 310.0
            d.line([(0, y), (w, y)], fill=(14, 20, 32, int(238 * (t ** 1.2))))

        # Header channel pill (auto-sized to fit handle + tagline cleanly)
        ch_name = fit_text(d, cfg["channel"]["name"], f_ch, 390)
        tagline = (cfg["channel"].get("tagline") or "").strip()
        sub_raw = f"{cfg['channel']['handle']}  •  {tagline}" if tagline else cfg["channel"]["handle"]
        ch_sub = fit_text(d, sub_raw, f_hd, 410)
        pill_x2 = max(390, min(576, 130 + max(text_width(d, ch_name, f_ch), text_width(d, ch_sub, f_hd)) + 30))
        d.rounded_rectangle([44, 38, pill_x2, 114], radius=38, fill=(18, 25, 38, 185), outline=(253, 230, 138, 145), width=2)
        if avatar_circle:
            av, mask = avatar_circle
            d.ellipse([51, 45, 117, 111], fill=(253, 230, 138, 230))
            ov.paste(av, (53, 47), mask)
        d.text((130, 48), ch_name, font=f_ch, fill=(255, 252, 240, 255))
        d.text((130, 82), ch_sub, font=f_hd, fill=(110, 231, 183, 245))

        # Left Frosted Glass Tracklist Card (strict pixel-width clamping, 0 overlap with durations)
        x1, y1, x2, y2 = 44, 140, 520, min(680, 212 + len(timeline) * 58)
        d.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=(18, 25, 38, 180), outline=(255, 255, 255, 58), width=1)
        badge_txt = fit_text(d, cfg["channel"].get("episode_badge", "PLAYLIST"), f_lbl, (x2 - x1) - 48)
        d.text((x1 + 24, y1 + 20), badge_txt, font=f_lbl, fill=(110, 231, 183, 245))
        d.line([(x1 + 24, y1 + 48), (x2 - 24, y1 + 48)], fill=(255, 255, 255, 45), width=1)

        row_y = y1 + 64
        for j, item in enumerate(timeline):
            dur_str = fmt_mmss(item["duration_sec"])
            if j == active_idx:
                d.rounded_rectangle([x1 + 14, row_y - 6, x2 - 14, row_y + 48], radius=12, fill=(15, 24, 38, 228), outline=(110, 231, 183, 230), width=2)
                tx, ty = x1 + 28, row_y + 10
                d.polygon([(tx, ty), (tx, ty + 14), (tx + 12, ty + 7)], fill=(110, 231, 183, 255))
                act_max_w = (x2 - 26) - (x1 + 48)
                act_title = fit_text(d, f"{item['index']:02d}. {item['display_title']}", f_act, act_max_w)
                d.text((x1 + 48, row_y + 3), act_title, font=f_act, fill=(253, 230, 138, 255))
                suffix = f"  •  {dur_str}"
                mood_max_w = act_max_w - text_width(d, suffix, f_hd)
                act_mood = fit_text(d, item["mood_tag"], f_hd, max(60, mood_max_w))
                d.text((x1 + 48, row_y + 27), f"{act_mood}{suffix}", font=f_hd, fill=(226, 232, 240, 238))
                row_y += 66
            else:
                dur_w = text_width(d, dur_str, f_hd)
                dur_x = x2 - 24 - dur_w
                idle_max_w = dur_x - (x1 + 28) - 18
                idle_title = fit_text(d, f"{item['index']:02d}. {item['display_title']}", f_idle, max(80, idle_max_w))
                d.text((x1 + 28, row_y + 4), idle_title, font=f_idle, fill=(235, 240, 248, 225))
                d.text((dur_x, row_y + 5), dur_str, font=f_hd, fill=(168, 183, 204, 215))
                row_y += 46

        # Bottom-left Now Playing block (strictly bounded to x = 54..574, 61px clear of ASS lyrics at x >= 635)
        np_max_w = 520
        d.text((54, h - 190), f"ĐANG PHÁT  •  {tr['index']:02d} / {len(timeline):02d}", font=f_lbl, fill=(110, 231, 183, 245))
        np_font, np_title = fit_font_and_text(d, tr["display_title"], f_bold, start_size=32, min_size=24, max_px=np_max_w)
        d.text((54, h - 164), np_title, font=np_font, fill=(255, 252, 240, 255))
        np_mood = fit_text(d, tr["mood_tag"], f_mood, np_max_w)
        d.text((54, h - 122), np_mood, font=f_mood, fill=(253, 230, 138, 235))
        d.rounded_rectangle([54, h - 78, 54 + np_max_w, h - 70], radius=4, fill=(255, 255, 255, 75))
        d.text((54, h - 60), "00:00", font=f_hd, fill=(203, 213, 225, 225))
        dur_lbl = fmt_mmss(tr["duration_sec"])
        d.text((54 + np_max_w - text_width(d, dur_lbl, f_hd), h - 60), dur_lbl, font=f_hd, fill=(226, 232, 240, 245))

        if wm_img:
            ov.paste(wm_img, (w - 108, h - 108), wm_img)

        p = work_tmp / f"scene_card_{tr['index']:02d}.png"
        Image.alpha_composite(bg, ov).convert("RGB").save(p, "PNG")
        out_paths.append(p)
    return out_paths


def render_firefly_loop(work_tmp: Path, w: int, h: int, fps: int, reuse: bool = False) -> Path:
    out_mp4 = work_tmp / "fireflies_12s_loop.mp4"
    if reuse and out_mp4.exists() and out_mp4.stat().st_size > 100_000:
        print(f"[=] Tai su dung fireflies loop: {out_mp4.name}")
        return out_mp4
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


def render_visualizer_strip(master_wav: Path, work_tmp: Path, total_sec: float, fps: int, reuse: bool = False) -> Path:
    out_mp4 = work_tmp / "visualizer_strip.mp4"
    if reuse and out_mp4.exists() and out_mp4.stat().st_size > 100_000:
        print(f"[=] Tai su dung visualizer strip: {out_mp4.name}")
        return out_mp4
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


def _parse_ass_t(s: str) -> float:
    hh, mm, rest = s.split(":")
    ss, cs = rest.split(".")
    return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(cs) / 100.0


def _build_seg_ass(ass_full: str, seg_start: float, seg_end: float, out_path: Path) -> None:
    out_lines = []
    for ln in ass_full.splitlines():
        if ln.startswith("Dialogue:"):
            parts = ln.split(",", 9)
            t0, t1 = _parse_ass_t(parts[1]), _parse_ass_t(parts[2])
            if t1 <= seg_start or t0 >= seg_end:
                continue
            nt0, nt1 = max(0.0, t0 - seg_start), min(seg_end - seg_start, t1 - seg_start)
            if nt1 - nt0 < 0.05:
                continue
            parts[1], parts[2] = fmt_ass_time(nt0), fmt_ass_time(nt1)
            out_lines.append(",".join(parts))
        else:
            out_lines.append(ln)
    out_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8-sig")


def render_segmented_zero_oom(
    timeline: list,
    cards: list[Path],
    ff_mp4: Path,
    vz_mp4: Path,
    master_wav: Path,
    ass_out: Path,
    work_tmp: Path,
    final_mp4: Path,
    cf_sec: float,
    h: int,
    fps: int,
) -> None:
    """Zero-OOM (<200MB RAM) segmented libx264 renderer with 1-shot PNG decode & auto-resume."""
    total_sec = timeline[-1]["end_sec"]
    bounds = [0.0] + [timeline[i]["start_sec"] + cf_sec / 2.0 for i in range(1, len(timeline))] + [total_sec]
    ass_full = ass_out.read_text(encoding="utf-8-sig")
    seg_files = []

    for i, card in enumerate(cards):
        s0, s1 = bounds[i], bounds[i + 1]
        seg_dur = s1 - s0
        seg_ass = work_tmp / f"seg_{i+1:02d}.ass"
        seg_mp4 = work_tmp / f"seg_{i+1:02d}.mp4"
        seg_files.append(seg_mp4)

        if seg_mp4.exists():
            pr = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(seg_mp4)],
                capture_output=True, text=True,
            )
            try:
                if abs(float(pr.stdout.strip()) - seg_dur) < 1.0:
                    print(f"[=] Tai su dung phan doan da xong: {seg_mp4.name} ({seg_dur:.1f}s)")
                    continue
            except Exception:
                pass
            seg_mp4.unlink(missing_ok=True)

        _build_seg_ass(ass_full, s0, s1, seg_ass)
        ass_esc = str(seg_ass.resolve()).replace("\\", "/").replace(":", "\\:")
        fade_in = 1.5 if i == 0 else 0.8
        fade_out = 2.5 if i == len(cards) - 1 else 0.8

        fc = ";".join([
            f"[0:v]format=yuv420p,loop=loop=-1:size=1:start=0,setpts=N/({fps}*TB),trim=duration={seg_dur:.3f},"
            f"drawbox=x=54:y={h-78}:w='max(4,min(520,520*t/{seg_dur:.3f}))':h=8:color=#6EE7B7@0.95:t=fill[base]",
            "[1:v]colorkey=0x000000:0.14:0.25,format=yuva420p[ff]",
            "[base][ff]overlay=0:0:shortest=1[v_ff]",
            "[2:v]colorkey=0x000000:0.12:0.08,format=yuva420p[vz]",
            f"[v_ff][vz]overlay=x=640:y={h-102}:shortest=1[v_vz]",
            f"[v_vz]ass='{ass_esc}',fade=t=in:st=0:d={fade_in:.2f},fade=t=out:st={max(0.0, seg_dur - fade_out):.3f}:d={fade_out:.2f},format=yuv420p[vout]",
        ])
        print(f"[*] Render Zero-OOM phan doan {i+1}/{len(cards)} ({seg_dur:.1f}s)...")
        subprocess.run([
            "ffmpeg", "-y", "-filter_threads", "2",
            "-threads", "1", "-i", str(card),
            "-threads", "1", "-stream_loop", "-1", "-i", str(ff_mp4),
            "-threads", "1", "-ss", f"{s0:.3f}", "-t", f"{seg_dur:.3f}", "-i", str(vz_mp4),
            "-filter_complex", fc,
            "-map", "[vout]", "-an", "-t", f"{seg_dur:.3f}", "-r", str(fps),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "4",
            "-video_track_timescale", "30000",
            str(seg_mp4),
        ], check=True)

    concat_list = work_tmp / "concat_segs.txt"
    concat_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_files) + "\n", encoding="utf-8")
    target_mp4 = _pick_writable_output(final_mp4)
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        str(target_mp4),
    ], check=True)
    return target_mp4


def _pick_writable_output(path: Path) -> Path:
    """If target MP4 is locked by an open video player on Windows, fall back cleanly to _v2/_v3."""
    if not path.exists():
        return path
    try:
        with open(path, "r+b"):
            return path
    except OSError:
        for k in range(2, 20):
            alt = path.with_name(f"{path.stem}_v{k}{path.suffix}")
            if not alt.exists():
                print(f"[!] File dang mo khoa ({path.name}) -> luu an toan sang: {alt.name}")
                return alt
        return path


def render_preview_frames(timeline: list, cards: list[Path], ff_mp4: Path, vz_mp4: Path, ass_out: Path, work_tmp: Path, out_dir: Path, cf_sec: float, h: int, fps: int, all_tracks: bool) -> list[Path]:
    """Fast 1-frame-per-track preview (with ASS lyrics + visualizer + fireflies) in ~1s/frame."""
    total_sec = timeline[-1]["end_sec"]
    bounds = [0.0] + [timeline[i]["start_sec"] + cf_sec / 2.0 for i in range(1, len(timeline))] + [total_sec]
    ass_full = ass_out.read_text(encoding="utf-8-sig")
    saved = []
    indices = range(len(cards)) if all_tracks else [0]
    for i in indices:
        s0, s1 = bounds[i], bounds[i + 1]
        seg_dur = s1 - s0
        seg_ass = work_tmp / f"prev_seg_{i+1:02d}.ass"
        _build_seg_ass(ass_full, s0, s1, seg_ass)
        # Pick a timestamp that has an active LyricMain line near the middle of the track
        sample_t = min(max(15.0, seg_dur * 0.45), max(1.0, seg_dur - 5.0))
        for ln in seg_ass.read_text(encoding="utf-8-sig").splitlines():
            if ln.startswith("Dialogue:") and ",LyricMain," in ln:
                parts = ln.split(",", 9)
                t0, t1 = _parse_ass_t(parts[1]), _parse_ass_t(parts[2])
                if t0 >= seg_dur * 0.35 and len(parts[9]) >= 35:
                    sample_t = (t0 + t1) / 2.0
                    break
        ass_esc = str(seg_ass.resolve()).replace("\\", "/").replace(":", "\\:")
        out_png = out_dir / (f"PREVIEW_SONG_{i+1:02d}.png" if all_tracks else "PREVIEW_CHECK_FRAME.png")
        prog_w = int(max(4, min(520, 520.0 * sample_t / max(1.0, seg_dur))))
        fc = ";".join([
            f"[0:v]format=yuv420p,drawbox=x=54:y={h-78}:w={prog_w}:h=8:color=#6EE7B7@0.95:t=fill[base]",
            "[1:v]colorkey=0x000000:0.14:0.25,format=yuva420p[ff]",
            "[base][ff]overlay=0:0:shortest=1[v_ff]",
            "[2:v]colorkey=0x000000:0.12:0.08,format=yuva420p[vz]",
            f"[v_ff][vz]overlay=x=640:y={h-102}:shortest=1[v_vz]",
            f"[v_vz]setpts=PTS+{sample_t:.3f}/TB,ass='{ass_esc}',format=yuv420p[vout]",
        ])
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(cards[i]),
            "-ss", f"{sample_t % 12.0:.3f}", "-i", str(ff_mp4),
            "-ss", f"{s0 + sample_t:.3f}", "-i", str(vz_mp4),
            "-filter_complex", fc,
            "-map", "[vout]", "-frames:v", "1", str(out_png),
        ], check=True)
        print(f"[+] PREVIEW_OK (Song {i+1:02d} @ {sample_t:.1f}s): {out_png}")
        saved.append(out_png)
    return saved


def main():
    ap = argparse.ArgumentParser(description="FFmpeg Music Playlist 1080p Video Producer v1.2.2 (Zero-OOM + Auto-Fit Layout)")
    ap.add_argument("--config", required=True, help="Duong dan config.json")
    ap.add_argument("--preview", action="store_true", help="Xuat 1 anh preview Song 01 co ASS lyrics de kiem tra bo cuc")
    ap.add_argument("--preview-all", action="store_true", help="Xuat anh preview cho TAT CA cac bai co ASS lyrics (~1s/bai)")
    ap.add_argument("--reuse-media", action="store_true", help="Tai su dung Master_Loudnorm.wav, fireflies & visualizer neu da co")
    ap.add_argument("--output-name", default="", help="Ten file MP4 dau ra tuy chon trong FINAL/")
    ap.add_argument("--mode", choices=["segmented", "single"], default="segmented", help="segmented (<200MB RAM, mac dinh) | single (1-pass xfade)")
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
    out_name = args.output_name.strip() or f"{cfg['channel']['name']}_{cfg['channel']['episode_code']}_1080p.mp4"
    final_mp4 = ep_dir / "FINAL" / out_name
    final_mp4.parent.mkdir(parents=True, exist_ok=True)

    timeline = build_master_audio(manifest, master_wav, cf_sec, target_lufs, reuse=args.reuse_media)
    total_sec = timeline[-1]["end_sec"]
    build_srt_and_ass(timeline, srt_out, ass_out, w, h)
    cards = render_scene_cards(cfg, timeline, work_tmp, w, h)
    ff_mp4 = render_firefly_loop(work_tmp, w, h, fps, reuse=args.reuse_media)
    vz_mp4 = render_visualizer_strip(master_wav, work_tmp, total_sec, fps, reuse=args.reuse_media)

    if args.preview or args.preview_all:
        render_preview_frames(timeline, cards, ff_mp4, vz_mp4, ass_out, work_tmp, ep_dir / "FINAL", cf_sec, h, fps, all_tracks=args.preview_all)
        return

    if args.mode == "segmented":
        final_mp4 = render_segmented_zero_oom(timeline, cards, ff_mp4, vz_mp4, master_wav, ass_out, work_tmp, final_mp4, cf_sec, h, fps)
    else:
        final_mp4 = _pick_writable_output(final_mp4)
        inputs, fc = [], []
        for i, (tr, png) in enumerate(zip(timeline, cards)):
            dur = float(tr["duration_sec"])
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(png)]
            fc.append(f"[{i}:v]format=yuv420p,drawbox=x=54:y={h-78}:w='max(4,min(520,520*t/{dur:.3f}))':h=8:color=#6EE7B7@0.95:t=fill[s{i}]")
        prev, offset = "s0", 0.0
        for i in range(1, len(timeline)):
            offset += float(timeline[i - 1]["duration_sec"]) - cf_sec
            fc.append(f"[{prev}][s{i}]xfade=transition=fade:duration={cf_sec:.2f}:offset={offset:.3f}[xf{i}]")
            prev = f"xf{i}"
        ff_idx, vz_idx, au_idx = len(timeline), len(timeline) + 1, len(timeline) + 2
        inputs += ["-stream_loop", "-1", "-i", str(ff_mp4), "-i", str(vz_mp4), "-i", str(master_wav)]
        ass_esc = str(ass_out.resolve()).replace("\\", "/").replace(":", "\\:")
        fc.append(f"[{ff_idx}:v]colorkey=0x000000:0.14:0.25,format=yuva420p[ff]")
        fc.append(f"[{prev}][ff]overlay=0:0:shortest=1[v_ff]")
        fc.append(f"[{vz_idx}:v]colorkey=0x000000:0.12:0.08,format=yuva420p[vz]")
        fc.append(f"[v_ff][vz]overlay=x=640:y={h-102}:shortest=1[v_vz]")
        fc.append(f"[v_vz]ass='{ass_esc}',fade=t=in:st=0:d=1.5,fade=t=out:st={max(1.0, total_sec-2.5):.3f}:d=2.5,format=yuv420p[vout]")
        enc_args = detect_best_encoder(vcfg.get("encoder", "auto"))
        subprocess.run([
            "ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc),
            "-map", "[vout]", "-map", f"{au_idx}:a:0", "-t", f"{total_sec:.3f}",
            *enc_args, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", str(final_mp4),
        ], check=True)

    chapters = [{"index": tr["index"], "title": tr["display_title"], "timestamp": fmt_mmss(tr["start_sec"]), "duration": fmt_mmss(tr["duration_sec"])} for tr in timeline]
    (ep_dir / "chapters_exact.json").write_text(json.dumps(chapters, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[+] RENDER HOAN TAT 100% ({args.mode}): {final_mp4} ({final_mp4.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
