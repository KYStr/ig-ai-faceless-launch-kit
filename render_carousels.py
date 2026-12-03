#!/usr/bin/env python3
"""
PromptStack — Automated Instagram Carousel Batch Renderer (1080x1350, 4:5)
Reads `03_canva_bulk_create_carousels.csv` and renders 5 publication-ready
slides per carousel into `visuals/rendered_carousels/`.
Also generates a clean 1080x1920 dark editorial Reel background template.
"""

import csv
import math
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "03_canva_bulk_create_carousels.csv"
VISUALS_DIR = BASE_DIR / "visuals"
OUT_DIR = VISUALS_DIR / "rendered_carousels"
AVATAR_PATH = VISUALS_DIR / "brand_avatar.jpg"
COVER_BG_PATH = VISUALS_DIR / "cover_art_ai_stack.jpg"

W, H = 1080, 1350

# Brand Palette
BG_DARK = (9, 11, 16)          # #090B10
CARD_BG = (17, 24, 39)         # #111827
CARD_BORDER = (30, 41, 59)     # #1E293B
MINT = (0, 240, 181)           # #00F0B5
CYAN = (56, 189, 248)          # #38BDF8
WHITE = (248, 250, 252)        # #F8FAFC
SLATE = (148, 163, 184)        # #94A3B8
SLATE_DIM = (100, 116, 139)    # #64748B

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        test = f"{cur} {word}".strip()
        bbox = draw.textbbox((0, 0), test, font=fnt)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_radial_glow(base: Image.Image, center: tuple[int, int], radius: int, color: tuple[int, int, int], max_alpha: int = 55) -> None:
    scale = 4
    sw, sh = base.width // scale, base.height // scale
    glow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)
    cx, cy, sr = center[0] // scale, center[1] // scale, radius // scale
    steps = 20
    for i in range(steps, 0, -1):
        r = int(sr * (i / steps))
        alpha = int(max_alpha * ((1 - (i / steps)) ** 1.8))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=12))
    glow = glow.resize(base.size, Image.Resampling.BILINEAR)
    base.alpha_composite(glow)


def draw_dot_grid(base: Image.Image, spacing: int = 48, alpha: int = 22) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for x in range(spacing // 2, base.width, spacing):
        for y in range(spacing // 2, base.height, spacing):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(148, 163, 184, alpha))
    base.alpha_composite(overlay)


def make_circular_avatar(size: int) -> Image.Image:
    im = Image.open(AVATAR_PATH).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def draw_pill(base: Image.Image, x: int, y: int, text: str, fnt: ImageFont.FreeTypeFont,
              bg_rgba: tuple[int, int, int, int], border_rgba: tuple[int, int, int, int],
              text_rgb: tuple[int, int, int], pad_x: int = 24, pad_y: int = 12) -> tuple[int, int]:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    bbox = odraw.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w, h = tw + pad_x * 2, th + pad_y * 2
    odraw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg_rgba, outline=border_rgba, width=2)
    odraw.text((x + pad_x, y + pad_y - bbox[1]), text, font=fnt, fill=(*text_rgb, 255))
    base.alpha_composite(overlay)
    return w, h


def draw_footer(base: Image.Image, handle: str, slide_num: int, total_slides: int = 5, show_swipe: bool = True) -> None:
    draw = ImageDraw.Draw(base)
    # Subtle divider line
    draw.line((84, H - 132, W - 84, H - 132), fill=(30, 41, 59, 180), width=2)

    # Mini avatar + handle
    av = make_circular_avatar(48)
    base.alpha_composite(av, (84, H - 102))
    f_handle = font(FONT_BOLD, 26)
    draw.text((148, H - 92), handle, font=f_handle, fill=WHITE)

    # Progress dots centered
    dot_y = H - 78
    total_w = total_slides * 14 + (total_slides - 1) * 10
    start_x = (W - total_w) // 2
    for idx in range(1, total_slides + 1):
        dx = start_x + (idx - 1) * 24
        if idx == slide_num:
            draw.rounded_rectangle((dx - 4, dot_y - 5, dx + 18, dot_y + 5), radius=5, fill=MINT)
        else:
            draw.ellipse((dx, dot_y - 4, dx + 8, dot_y + 4), fill=(51, 65, 85))

    # Swipe or Save indicator on right
    f_right = font(FONT_MONO, 22)
    label = "SWIPE ->" if show_swipe else "SAVE POST"
    bbox = draw.textbbox((0, 0), label, font=f_right)
    tw = bbox[2] - bbox[0]
    draw.text((W - 84 - tw, H - 90), label, font=f_right, fill=MINT if show_swipe else CYAN)


def render_cover_slide(row: dict, out_path: Path) -> None:
    base = Image.new("RGBA", (W, H), (*BG_DARK, 255))

    # Place AI cover background cropped cleanly to 1080x1350
    bg = Image.open(COVER_BG_PATH).convert("RGBA")
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.Resampling.LANCZOS)
    left = (bg.width - W) // 2
    top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H))
    base.alpha_composite(bg)

    # Top dark vignette gradient for crystal-clear typography
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y in range(int(H * 0.72)):
        alpha = int(225 * (1 - (y / (H * 0.72))) ** 0.75)
        gdraw.line((0, y, W, y), fill=(9, 11, 16, alpha))
    # Subtle bottom gradient for footer legibility
    for y in range(H - 220, H):
        alpha = int(215 * ((y - (H - 220)) / 220))
        gdraw.line((0, y, W, y), fill=(9, 11, 16, alpha))
    base.alpha_composite(grad)

    draw = ImageDraw.Draw(base)

    # Top-left tag pill
    f_tag = font(FONT_MONO, 24)
    draw_pill(
        base, 84, 96, row["tag"].upper(), f_tag,
        bg_rgba=(0, 240, 181, 28),
        border_rgba=(0, 240, 181, 160),
        text_rgb=MINT,
        pad_x=24, pad_y=12
    )

    # Top-right slide counter
    f_num = font(FONT_MONO, 24)
    cnt = "01 / 05"
    cb = draw.textbbox((0, 0), cnt, font=f_num)
    draw.text((W - 84 - (cb[2] - cb[0]), 108), cnt, font=f_num, fill=SLATE)

    # Main Cover Headline
    f_head = font(FONT_BOLD, 82)
    lines = wrap_text(draw, row["cover_headline"], f_head, W - 168)
    y_cursor = 215
    for idx, line in enumerate(lines):
        # Highlight last line in mint if 2+ lines for visual pop
        color = MINT if (len(lines) >= 2 and idx == len(lines) - 1) else WHITE
        draw.text((84, y_cursor), line, font=f_head, fill=color)
        y_cursor += 98

    # Accent bar
    y_cursor += 20
    draw.rounded_rectangle((84, y_cursor, 184, y_cursor + 7), radius=4, fill=CYAN)

    # Subheadline
    y_cursor += 38
    f_sub = font(FONT_REG, 40)
    sub_lines = wrap_text(draw, row["cover_subheadline"], f_sub, W - 168)
    for line in sub_lines:
        draw.text((84, y_cursor), line, font=f_sub, fill=SLATE)
        y_cursor += 54

    draw_footer(base, row["handle"], slide_num=1, show_swipe=True)
    base.convert("RGB").save(out_path, "JPEG", quality=92, optimize=True)


def render_value_slide(row: dict, slide_idx: int, title: str, subtitle: str, body: str, out_path: Path) -> None:
    base = Image.new("RGBA", (W, H), (*BG_DARK, 255))
    draw_dot_grid(base, spacing=48, alpha=20)

    # Alternating subtle ambient glows
    if slide_idx % 2 == 0:
        draw_radial_glow(base, (W - 140, 220), 420, MINT, max_alpha=42)
        draw_radial_glow(base, (140, H - 300), 380, CYAN, max_alpha=28)
    else:
        draw_radial_glow(base, (160, 240), 420, CYAN, max_alpha=42)
        draw_radial_glow(base, (W - 140, H - 280), 380, MINT, max_alpha=28)

    draw = ImageDraw.Draw(base)

    # Header row: small tag + slide counter
    f_tag = font(FONT_MONO, 22)
    draw.text((84, 96), row["tag"].upper(), font=f_tag, fill=SLATE_DIM)

    f_num = font(FONT_MONO, 24)
    cnt = f"0{slide_idx} / 05"
    cb = draw.textbbox((0, 0), cnt, font=f_num)
    draw.text((W - 84 - (cb[2] - cb[0]), 94), cnt, font=f_num, fill=MINT)

    # Top progress line
    draw.rounded_rectangle((84, 146, W - 84, 152), radius=3, fill=(30, 41, 59))
    prog_w = int((W - 168) * (slide_idx / 5))
    draw.rounded_rectangle((84, 146, 84 + prog_w, 152), radius=3, fill=MINT)

    # Large editorial card container
    card_x1, card_y1, card_x2, card_y2 = 84, 225, W - 84, H - 210
    card_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(card_layer)
    cdraw.rounded_rectangle(
        (card_x1, card_y1, card_x2, card_y2),
        radius=36,
        fill=(17, 24, 39, 232),
        outline=(51, 65, 85, 190),
        width=2,
    )
    # Top glowing mint bar inside card
    cdraw.rounded_rectangle((card_x1 + 56, card_y1 + 54, card_x1 + 152, card_y1 + 62), radius=4, fill=MINT)
    base.alpha_composite(card_layer)

    draw = ImageDraw.Draw(base)
    inner_x = card_x1 + 56
    inner_w = (card_x2 - card_x1) - 112

    # Card Title
    f_title = font(FONT_BOLD, 62)
    t_lines = wrap_text(draw, title, f_title, inner_w)
    y_cursor = card_y1 + 98
    for line in t_lines:
        draw.text((inner_x, y_cursor), line, font=f_title, fill=WHITE)
        y_cursor += 76

    # Subtitle Pill
    y_cursor += 18
    f_sub = font(FONT_MONO, 26)
    sub_lines = wrap_text(draw, subtitle, f_sub, inner_w - 40)
    if len(sub_lines) == 1:
        _, ph = draw_pill(
            base, inner_x, y_cursor, subtitle, f_sub,
            bg_rgba=(56, 189, 248, 28),
            border_rgba=(56, 189, 248, 120),
            text_rgb=CYAN,
            pad_x=22, pad_y=12,
        )
        y_cursor += ph + 44
    else:
        for sl in sub_lines:
            draw.text((inner_x, y_cursor), sl, font=f_sub, fill=CYAN)
            y_cursor += 38
        y_cursor += 34

    # Subtle inner divider
    draw.line((inner_x, y_cursor, card_x2 - 56, y_cursor), fill=(30, 41, 59), width=2)
    y_cursor += 44

    # Body Copy (large, effortless mobile readability)
    f_body = font(FONT_REG, 40)
    b_lines = wrap_text(draw, body, f_body, inner_w)
    for line in b_lines:
        draw.text((inner_x, y_cursor), line, font=f_body, fill=(226, 232, 240))
        y_cursor += 58

    draw_footer(base, row["handle"], slide_num=slide_idx, show_swipe=True)
    base.convert("RGB").save(out_path, "JPEG", quality=92, optimize=True)


def render_cta_slide(row: dict, out_path: Path) -> None:
    base = Image.new("RGBA", (W, H), (*BG_DARK, 255))
    draw_dot_grid(base, spacing=48, alpha=20)
    draw_radial_glow(base, (W // 2, 420), 460, MINT, max_alpha=55)
    draw_radial_glow(base, (W // 2, 920), 380, CYAN, max_alpha=32)

    draw = ImageDraw.Draw(base)

    # Top counter
    f_num = font(FONT_MONO, 24)
    cnt = "05 / 05"
    cb = draw.textbbox((0, 0), cnt, font=f_num)
    draw.text((W - 84 - (cb[2] - cb[0]), 94), cnt, font=f_num, fill=MINT)

    # Centered brand avatar emblem
    av = make_circular_avatar(180)
    # Outer glowing ring
    draw.ellipse((W // 2 - 96, 174, W // 2 + 96, 366), outline=MINT, width=3)
    base.alpha_composite(av, (W // 2 - 90, 180))

    draw = ImageDraw.Draw(base)

    # Centered tag pill
    f_tag = font(FONT_MONO, 24)
    tb = draw.textbbox((0, 0), row["cta_tag"].upper(), font=f_tag)
    pill_w = (tb[2] - tb[0]) + 48
    draw_pill(
        base, (W - pill_w) // 2, 412, row["cta_tag"].upper(), f_tag,
        bg_rgba=(0, 240, 181, 28),
        border_rgba=(0, 240, 181, 160),
        text_rgb=MINT,
        pad_x=24, pad_y=12,
    )

    # Centered CTA Headline
    f_head = font(FONT_BOLD, 66)
    h_lines = wrap_text(draw, row["cta_headline"], f_head, W - 180)
    y_cursor = 505
    for line in h_lines:
        lb = draw.textbbox((0, 0), line, font=f_head)
        lw = lb[2] - lb[0]
        draw.text(((W - lw) // 2, y_cursor), line, font=f_head, fill=WHITE)
        y_cursor += 80

    # Centered CTA Body
    y_cursor += 28
    f_body = font(FONT_REG, 36)
    b_lines = wrap_text(draw, row["cta_body"], f_body, W - 200)
    for line in b_lines:
        lb = draw.textbbox((0, 0), line, font=f_body)
        lw = lb[2] - lb[0]
        draw.text(((W - lw) // 2, y_cursor), line, font=f_body, fill=SLATE)
        y_cursor += 52

    # Highlighted Action Button if a quoted keyword exists
    match = re.search(r'"([A-Z0-9]+)"', row["cta_body"])
    y_cursor += 44
    btn_text = f'COMMENT "{match.group(1)}" BELOW' if match else "SAVE & FOLLOW FOR DAILY AI TIPS"
    f_btn = font(FONT_BOLD, 30)
    bb = draw.textbbox((0, 0), btn_text, font=f_btn)
    bw = (bb[2] - bb[0]) + 72
    bh = (bb[3] - bb[1]) + 40
    bx = (W - bw) // 2
    draw.rounded_rectangle((bx, y_cursor, bx + bw, y_cursor + bh), radius=bh // 2, fill=MINT)
    draw.text((bx + 36, y_cursor + 20 - bb[1]), btn_text, font=f_btn, fill=BG_DARK)

    draw_footer(base, row["handle"], slide_num=5, show_swipe=False)
    base.convert("RGB").save(out_path, "JPEG", quality=92, optimize=True)


def render_reel_bg_template(out_path: Path, handle: str = "@AGENTKYSTR") -> None:
    """Generate a clean 1080x1920 9:16 dark obsidian editorial Reel background."""
    rw, rh = 1080, 1920
    base = Image.new("RGBA", (rw, rh), (*BG_DARK, 255))
    draw_dot_grid(base, spacing=54, alpha=22)
    draw_radial_glow(base, (rw // 2, 420), 540, MINT, max_alpha=48)
    draw_radial_glow(base, (rw // 2, rh - 420), 520, CYAN, max_alpha=38)

    # Subtle glass top watermark pill
    draw = ImageDraw.Draw(base)
    f_wm = font(FONT_MONO, 26)
    wm = handle.upper()
    wb = draw.textbbox((0, 0), wm, font=f_wm)
    pw = (wb[2] - wb[0]) + 48
    draw_pill(
        base, (rw - pw) // 2, 165, wm, f_wm,
        bg_rgba=(17, 24, 39, 180),
        border_rgba=(51, 65, 85, 160),
        text_rgb=SLATE,
        pad_x=24, pad_y=12,
    )
    base.convert("RGB").save(out_path, "PNG", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rendered = 0
    brand_handle = "@AGENTKYSTR"
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            day_num = int(row["day"].replace("Day ", "").strip())
            post_num = int(row["post_id"].replace("P", "").strip())
            brand_handle = row["handle"].strip().upper()
            prefix = f"day{day_num:02d}_post{post_num:02d}"

            render_cover_slide(row, OUT_DIR / f"{prefix}_slide1.jpg")
            render_value_slide(row, 2, row["s2_title"], row["s2_subtitle"], row["s2_body"], OUT_DIR / f"{prefix}_slide2.jpg")
            render_value_slide(row, 3, row["s3_title"], row["s3_subtitle"], row["s3_body"], OUT_DIR / f"{prefix}_slide3.jpg")
            render_value_slide(row, 4, row["s4_title"], row["s4_subtitle"], row["s4_body"], OUT_DIR / f"{prefix}_slide4.jpg")
            render_cta_slide(row, OUT_DIR / f"{prefix}_slide5.jpg")
            rendered += 5

    reel_bg_path = VISUALS_DIR / "reel_bg_minimal_dark.png"
    render_reel_bg_template(reel_bg_path, handle=brand_handle)
    print(f"Successfully rendered {rendered} JPEG carousel slides into {OUT_DIR}")
    print(f"Successfully rendered 9:16 Reel background template ({brand_handle}) at {reel_bg_path}")


if __name__ == "__main__":
    main()
