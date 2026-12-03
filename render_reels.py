#!/usr/bin/env python3
"""
PromptStack — Self-Hosted Faceless Instagram Reels Batch Renderer (1080x1920 MP4)
Reads `03_canva_bulk_create_reels.csv` and renders Instagram-compliant H.264/AAC
MP4 Reels into `visuals/reels/`.

Zero Canva / CapCut Pro subscription required.
"""

import csv
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "03_canva_bulk_create_reels.csv"
VISUALS_DIR = BASE_DIR / "visuals"
OUT_DIR = VISUALS_DIR / "reels"
BG_PATH = VISUALS_DIR / "reel_bg_minimal_dark.png"
AVATAR_PATH = VISUALS_DIR / "brand_avatar.jpg"

W, H = 1080, 1920
BG_DARK = (9, 11, 16)
MINT = (0, 240, 181)
CYAN = (56, 189, 248)
WHITE = (248, 250, 252)
SLATE = (148, 163, 184)

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=fnt)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make_circular_avatar(size: int) -> Image.Image:
    im = Image.open(AVATAR_PATH).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def draw_pill_centered(base: Image.Image, y: int, text: str, fnt: ImageFont.FreeTypeFont,
                       bg_rgba: tuple[int, int, int, int], border_rgba: tuple[int, int, int, int],
                       text_rgb: tuple[int, int, int], pad_x: int = 28, pad_y: int = 14) -> int:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    bbox = odraw.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w, h = tw + pad_x * 2, th + pad_y * 2
    x = (W - w) // 2
    odraw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg_rgba, outline=border_rgba, width=2)
    odraw.text((x + pad_x, y + pad_y - bbox[1]), text, font=fnt, fill=(*text_rgb, 255))
    base.alpha_composite(overlay)
    return h


def render_scene_frame(base_bg: Image.Image, scene_idx: int, total_scenes: int,
                       badge: str, main_text: str, sub_cta: str = "", is_hook: bool = False,
                       is_cta: bool = False) -> Image.Image:
    img = base_bg.copy()
    draw = ImageDraw.Draw(img)

    # Top progress segments (inside IG safe zone)
    seg_y = 260
    seg_gap = 12
    total_bar_w = W - 200
    seg_w = (total_bar_w - seg_gap * (total_scenes - 1)) // total_scenes
    start_x = 100
    for i in range(total_scenes):
        x1 = start_x + i * (seg_w + seg_gap)
        color = MINT if i <= scene_idx else (45, 58, 78)
        draw.rounded_rectangle((x1, seg_y, x1 + seg_w, seg_y + 8), radius=4, fill=color)

    if is_cta:
        av = make_circular_avatar(170)
        draw.ellipse((W // 2 - 92, 470, W // 2 + 92, 654), outline=MINT, width=3)
        img.alpha_composite(av, (W // 2 - 85, 477))
        draw = ImageDraw.Draw(img)

        f_badge = font(FONT_MONO, 26)
        draw_pill_centered(img, 705, badge, f_badge, (0, 240, 181, 32), (0, 240, 181, 175), MINT)

        f_main = font(FONT_BOLD, 62)
        lines = wrap_text(draw, main_text, f_main, W - 200)
        y_cur = 815
        for line in lines:
            lb = draw.textbbox((0, 0), line, font=f_main)
            draw.text(((W - (lb[2] - lb[0])) // 2, y_cur), line, font=f_main, fill=WHITE)
            y_cur += 80

        if sub_cta:
            y_cur += 55
            f_btn = font(FONT_BOLD, 34)
            bb = draw.textbbox((0, 0), sub_cta, font=f_btn)
            bw = (bb[2] - bb[0]) + 84
            bh = (bb[3] - bb[1]) + 46
            bx = (W - bw) // 2
            draw.rounded_rectangle((bx, y_cur, bx + bw, y_cur + bh), radius=bh // 2, fill=MINT)
            draw.text((bx + 42, y_cur + 23 - bb[1]), sub_cta, font=f_btn, fill=BG_DARK)
    else:
        # Center glass card inside Instagram Reels safe zone (avoiding right icons & bottom caption)
        card_overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(card_overlay)
        card_x1, card_y1, card_x2, card_y2 = 90, 520, W - 90, 1340
        border_col = (0, 240, 181, 165) if is_hook else (56, 189, 248, 120)
        cdraw.rounded_rectangle(
            (card_x1, card_y1, card_x2, card_y2),
            radius=40,
            fill=(15, 22, 36, 228),
            outline=border_col,
            width=3,
        )
        img.alpha_composite(card_overlay)

        f_badge = font(FONT_MONO, 26)
        pill_col = MINT if is_hook else CYAN
        draw_pill_centered(
            img, card_y1 + 78, badge, f_badge,
            (*pill_col, 30), (*pill_col, 155), pill_col,
        )

        draw = ImageDraw.Draw(img)
        f_main = font(FONT_BOLD, 66 if is_hook else 56)
        lines = wrap_text(draw, main_text, f_main, (card_x2 - card_x1) - 130)
        line_h = 84 if is_hook else 74
        total_th = len(lines) * line_h
        y_cur = (card_y1 + 170 + card_y2 - 70 - total_th) // 2
        for idx, line in enumerate(lines):
            lb = draw.textbbox((0, 0), line, font=f_main)
            color = MINT if (is_hook and len(lines) >= 2 and idx == len(lines) - 1) else WHITE
            draw.text(((W - (lb[2] - lb[0])) // 2, y_cur), line, font=f_main, fill=color)
            y_cur += line_h

    return img.convert("RGB")


def render_reel_mp4(row: dict, base_bg: Image.Image, out_path: Path) -> None:
    dm_kw = row.get("dm_keyword", "NONE").strip()
    cta_btn = f'COMMENT "{dm_kw}" BELOW' if dm_kw and dm_kw != "NONE" else "SAVE THIS REEL"

    scenes = [
        ("WAIT FOR IT", row["hook_0_3s"], "", True, False),
        ("STEP 01 / 03", row["beat_1"], "", False, False),
        ("STEP 02 / 03", row["beat_2"], "", False, False),
        ("STEP 03 / 03", row["beat_3"], "", False, False),
        ("NEXT STEP", row["cta_end"], cta_btn, False, True),
    ]

    scene_dur = 3.4
    fade_dur = 0.35
    total_dur = len(scenes) * scene_dur - (len(scenes) - 1) * fade_dur

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        frame_paths: list[Path] = []
        for idx, (badge, text, btn, is_hook, is_cta) in enumerate(scenes):
            im = render_scene_frame(base_bg, idx, len(scenes), badge, text, btn, is_hook, is_cta)
            p = tmp / f"scene_{idx}.png"
            im.save(p, "PNG")
            frame_paths.append(p)

        # Build ffmpeg command with smooth cross-dissolve transitions + subtle ambient audio pad
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for p in frame_paths:
            cmd += ["-loop", "1", "-t", str(scene_dur), "-i", str(p)]

        # Subtle dark ambient harmonic drone audio track (44.1kHz stereo, Instagram-compliant)
        cmd += [
            "-f", "lavfi",
            "-t", f"{total_dur:.2f}",
            "-i", "aevalsrc=0.04*sin(2*PI*110*t)+0.025*sin(2*PI*164.81*t)+0.015*sin(2*PI*220*t):s=44100:c=stereo",
        ]

        # Chain xfade filters
        filters = []
        for i in range(len(frame_paths)):
            filters.append(f"[{i}:v]fps=30,format=yuv420p[v{i}]")

        prev = "v0"
        for i in range(1, len(frame_paths)):
            offset = i * (scene_dur - fade_dur)
            out_lbl = f"xf{i}" if i < len(frame_paths) - 1 else "vout"
            filters.append(
                f"[{prev}][v{i}]xfade=transition=fade:duration={fade_dur}:offset={offset:.2f}[{out_lbl}]"
            )
            prev = out_lbl

        audio_idx = len(frame_paths)
        filters.append(
            f"[{audio_idx}:a]afade=t=in:st=0:d=0.6,afade=t=out:st={total_dur - 0.8:.2f}:d=0.8[aout]"
        )

        cmd += [
            "-filter_complex", ";".join(filters),
            "-map", "[vout]",
            "-map", "[aout]",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base_bg = Image.open(BG_PATH).convert("RGBA")

    rendered = 0
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            day_num = int(row["day"].replace("Day ", "").strip())
            post_num = int(row["post_id"].replace("P", "").strip())
            out_file = OUT_DIR / f"day{day_num:02d}_post{post_num:02d}_reel.mp4"
            render_reel_mp4(row, base_bg, out_file)
            rendered += 1
            print(f"Rendered {out_file.name}")

    print(f"Successfully rendered {rendered} Instagram Reels into {OUT_DIR}")


if __name__ == "__main__":
    main()
