#!/usr/bin/env python3
"""Tao Thumbnail YouTube 1280x720 tu config.json (chuan CTR cao, 0 de len nhan vat)."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def find_font(names: list[str]) -> str:
    for name in names:
        for base in (Path(r"C:\Windows\Fonts"), Path("/usr/share/fonts")):
            if base.exists():
                for p in base.rglob(name):
                    return str(p)
    return str(Path(r"C:\Windows\Fonts\arialbd.ttf"))


def draw_shadow_text(draw, pos, text, font, fill, offset=(5, 5)):
    x, y = pos
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2):
            if dx or dy:
                draw.text((x + dx, y + dy), text, font=font, fill=(18, 24, 36, 175))
    draw.text((x + offset[0], y + offset[1]), text, font=font, fill=(20, 26, 38, 220))
    draw.text((x, y), text, font=font, fill=fill)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))

    w, h = 1280, 720
    bg = Image.open(cfg["paths"]["thumbnail_bg"]).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for x in range(int(w * 0.68)):
        t = 1.0 - (x / (w * 0.68))
        sd.line([(x, 0), (x, h)], fill=(24, 30, 42, int(205 * (t ** 1.35))))
    bg = Image.alpha_composite(bg, scrim)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f_blk = find_font(["Roboto-Black.ttf", "Montserrat-Bold.ttf", "arialbd.ttf"])
    f_bold = find_font(["Montserrat-Bold.ttf", "Roboto-Bold.ttf", "arialbd.ttf"])
    f_reg = find_font(["Montserrat-Regular.ttf", "Roboto-Regular.ttf", "arial.ttf"])

    th = cfg["thumbnail"]
    f_badge = ImageFont.truetype(f_bold, 28)
    tb = od.textbbox((0, 0), th["badge"], font=f_badge)
    od.rounded_rectangle([56, 62, 56 + (tb[2] - tb[0]) + 46, 114], radius=26, fill=(110, 231, 183, 235))
    od.text((79, 71), th["badge"], font=f_badge, fill=(22, 32, 42, 255))

    draw_shadow_text(od, (54, 150), th["line1"], ImageFont.truetype(f_blk, 96), (255, 250, 235, 255))
    draw_shadow_text(od, (54, 258), th["line2"], ImageFont.truetype(f_blk, 92), (253, 230, 138, 255))
    draw_shadow_text(od, (54, 366), th["line3"], ImageFont.truetype(f_blk, 92), (110, 231, 183, 255))
    draw_shadow_text(od, (58, 495), th["subtitle"], ImageFont.truetype(f_bold, 30), (241, 245, 249, 255), offset=(3, 3))

    av_path = Path(cfg["paths"].get("avatar_logo", ""))
    if av_path.exists():
        av = Image.open(av_path).convert("RGBA").resize((84, 84), Image.Resampling.LANCZOS)
        mask = Image.new("L", (84, 84), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 84, 84], fill=255)
        od.ellipse([54, 582, 146, 674], fill=(253, 230, 138, 255))
        ov.paste(av, (58, 586), mask)
        draw_shadow_text(od, (162, 592), cfg["channel"]["name"], ImageFont.truetype(f_bold, 34), (255, 255, 255, 255), offset=(2, 2))
        draw_shadow_text(od, (162, 634), f"{cfg['channel']['handle']}  •  {cfg['channel'].get('tagline', '')}", ImageFont.truetype(f_reg, 24), (203, 213, 225, 255), offset=(2, 2))

    od.rectangle([10, 10, w - 11, h - 11], outline=(253, 230, 138, 90), width=3)
    out = Path(cfg["paths"]["episode_dir"]) / "FINAL" / "THUMBNAIL_1280x720.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(bg, ov).convert("RGB").save(out, "PNG")
    print(f"[+] SAVED_THUMBNAIL: {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
