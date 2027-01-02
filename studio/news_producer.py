#!/usr/bin/env python3
"""
AgentKystr Studio — Dedicated Real-Source AI News Dual Pipeline (Line 3: Reels + PPT Carousel)
Separated from the evergreen stockpile vault! Designed for daily / breaking AI news with
REAL editorial credibility:
  1. Fetches real trending AI news (or takes --url / --title directly)
  2. Extracts real article text, real og:image / press photo, AND captures a clean Playwright
     screenshot of the actual publisher headline/article (`real_article_card.jpg`)
  3. Produces BOTH from one story (completing the 3+2 daily pipeline):
     - Real-Source News Reel (1080x1920 MP4, V4.0 Iron Shell + real press photo/screenshot +
       mandatory `Source: <publisher> · <date>` attribution badge + Playwright self-check)
     - Real-Source News PPT Carousel (5x 1080x1350 JPG slides featuring the real press photo
       on Slide 1 + real article screenshot on Slide 2 + mandatory `Source:` footer +
       complementary non-repeating IG caption)
"""

import argparse
import html as html_lib
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from media_fetcher import fetch_trending_ai_topics, generate_l2_openai_image
from voice_engine import align_beats_and_captions, extract_word_timestamps, synthesize_voiceover
from shell_v40 import assemble_v40_shell_html
from compositor import render_composite_video
from autopilot_factory import (
    call_gpt62,
    generate_v40_creative_bundle,
    generate_v40_storyboard,
    smoke_test_v40_stage,
)

NEWS_HISTORY_FILE = BASE_DIR / "studio" / "news_history.json"
NEWS_OUT_DIR = BASE_DIR / "studio" / "news_output"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def normalize_brand_spelling(text: str) -> str:
    """Fix common AI brand spacing typos (e.g. 'Open AI' -> 'OpenAI')."""
    if not isinstance(text, str) or not text:
        return text
    text = re.sub(r"\bOpen\s+AI\b", "OpenAI", text, flags=re.IGNORECASE)
    text = re.sub(r"\bChat\s+GPT\b", "ChatGPT", text, flags=re.IGNORECASE)
    text = re.sub(r"\bGit\s+Hub\b", "GitHub", text, flags=re.IGNORECASE)
    text = re.sub(r"\bDeep\s+Mind\b", "DeepMind", text, flags=re.IGNORECASE)
    return text


def _normalize_nested_strings(obj):
    if isinstance(obj, str):
        return normalize_brand_spelling(obj)
    if isinstance(obj, list):
        return [_normalize_nested_strings(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _normalize_nested_strings(v) for k, v in obj.items()}
    return obj


def _write_blurred_backdrop(src_path: str | Path, dst_path: Path, radius: int = 16) -> None:
    """Create a softly blurred, slightly darkened full-bleed backdrop so raw news text never clashes behind cards."""
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
        blurred = rgb.filter(ImageFilter.GaussianBlur(radius=radius))
        dimmed = ImageEnhance.Brightness(blurred).enhance(0.68)
        dimmed.save(dst_path, format="JPEG", quality=90)


def extract_real_news_assets(url: str, work_dir: Path) -> dict:
    """
    Fetch real article metadata, real og:image / press photo, clean article text excerpt,
    and capture a clean Playwright screenshot of the actual publisher article header.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    domain = urllib.parse.urlparse(url).netloc.replace("www.", "")
    now_label = datetime.now(timezone.utc).strftime("%b %Y")
    result = {
        "url": url,
        "domain": domain,
        "source_label": f"Source: {domain} · {now_label}",
        "og_title": "",
        "og_desc": "",
        "article_excerpt": "",
        "real_photo_path": None,
        "real_card_path": None,
    }

    # 1. Fetch HTML & parse og:image / og:title / og:description
    raw_html = ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        raw_html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"  [NewsFetch] Direct HTTP fetch warning: {e}", flush=True)

    def _meta(prop: str) -> str:
        m = re.search(
            rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
            raw_html,
            re.IGNORECASE,
        )
        if not m:
            m = re.search(
                rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']',
                raw_html,
                re.IGNORECASE,
            )
        return html_lib.unescape(m.group(1)).strip() if m else ""

    result["og_title"] = _meta("og:title") or _meta("twitter:title")
    result["og_desc"] = _meta("og:description") or _meta("description")
    og_image = _meta("og:image") or _meta("twitter:image")

    # Download real og:image / press photo if valid & >= 480px wide
    if og_image:
        if og_image.startswith("//"):
            og_image = "https:" + og_image
        elif og_image.startswith("/"):
            parsed = urllib.parse.urlparse(url)
            og_image = f"{parsed.scheme}://{parsed.netloc}{og_image}"
        try:
            tmp_img = work_dir / "_raw_press_img"
            req = urllib.request.Request(og_image, headers={"User-Agent": USER_AGENT})
            data = urllib.request.urlopen(req, timeout=15).read()
            tmp_img.write_bytes(data)
            with Image.open(tmp_img) as im:
                if im.width >= 480 and im.height >= 250:
                    rgb = im.convert("RGB")
                    photo_out = work_dir / "real_news_photo.jpg"
                    rgb.save(photo_out, format="JPEG", quality=92)
                    result["real_photo_path"] = str(photo_out)
                    print(f"  [RealAsset] Downloaded press photo ({im.width}x{im.height}) -> real_news_photo.jpg", flush=True)
            tmp_img.unlink(missing_ok=True)
        except Exception as e:
            print(f"  [RealAsset] og:image download skipped: {e}", flush=True)

    # 2. Playwright capture of actual article header + clean text extraction
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1200, "height": 820}, device_scale_factor=1.5)
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(2000)
            # Hide common cookie/subscribe popups
            page.add_style_tag(content="""
                [class*="cookie"], [id*="cookie"], [class*="consent"], [id*="consent"],
                [class*="paywall"], [class*="modal"], [class*="popup"], [class*="newsletter-overlay"] {
                    display: none !important;
                }
            """)
            page.wait_for_timeout(400)
            card_out = work_dir / "real_article_card.jpg"
            page.screenshot(path=str(card_out), type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": 1200, "height": 740})
            result["real_card_path"] = str(card_out)
            print("  [RealAsset] Captured live publisher screenshot -> real_article_card.jpg", flush=True)

            # Extract readable body text for grounded facts
            body_text = page.evaluate("""() => {
                const art = document.querySelector('article') || document.querySelector('main') || document.body;
                return (art ? art.innerText : '').replace(/\\s+/g, ' ').trim().slice(0, 2600);
            }""")
            result["article_excerpt"] = body_text or result["og_desc"]
            browser.close()
    except Exception as e:
        print(f"  [RealAsset] Playwright capture warning: {e}", flush=True)
        if not result["article_excerpt"]:
            result["article_excerpt"] = result["og_desc"]

    return result


def generate_news_carousel_slides(work_dir: Path, title: str, assets: dict) -> tuple[list[Path], str]:
    """Generate a 5-slide 1080x1350 Breaking AI News PPT Carousel using real press photo + screenshot + source citations."""
    prompt = f"""You are the Lead Editorial Designer for @agentkystr (Breaking AI Tech News).
Create a crisp 5-slide Instagram PPT-style News Carousel (1080x1350) grounded strictly in this REAL news story.

STORY TITLE: {title}
SOURCE LABEL: {assets['source_label']}
REAL EXCERPT:
{assets['article_excerpt'][:1800]}

Return STRICT JSON ONLY:
{{
  "accent_hex": "#38bdf8 or #f59e0b or #10b981 or #a78bfa (pick ONE bold editorial news accent)",
  "category_tag": "BREAKING AI NEWS" (or "AI MODEL RELEASE" / "AI INDUSTRY SHIFT", <= 22 chars),
  "slide1_headline": "Punchy 6-10 word breaking news headline",
  "slide1_sub": "1-sentence hook explaining why builders should care (<= 110 chars)",
  "slide2_title": "What Actually Happened (<= 36 chars)",
  "slide2_bullets": ["Concrete fact/number #1 (<= 75 chars)", "Concrete fact/number #2 (<= 75 chars)", "Concrete fact/number #3 (<= 75 chars)"],
  "slide3_title": "Key Numbers & Specs (<= 36 chars)",
  "slide3_metrics": [
    {{"label": "Short metric label", "value": "Big stat", "note": "Brief context (<= 45 chars)"}},
    {{"label": "Short metric label", "value": "Big stat", "note": "Brief context (<= 45 chars)"}},
    {{"label": "Short metric label", "value": "Big stat", "note": "Brief context (<= 45 chars)"}}
  ],
  "slide4_title": "What This Means For Builders (<= 36 chars)",
  "slide4_points": [
    {{"head": "Short angle #1", "body": "Practical impact (<= 85 chars)"}},
    {{"head": "Short angle #2", "body": "Practical impact (<= 85 chars)"}},
    {{"head": "Short angle #3", "body": "Practical impact (<= 85 chars)"}}
  ],
  "slide5_headline": "Stay Ahead Of The AI Curve",
  "slide5_takeaway": "1-sentence sharp bottom line (<= 110 chars)",
  "caption": "COMPLEMENTARY Instagram caption (120-180 words) that adds EXTRA analysis, builder action steps, and a plain-text source credit ({assets['source_label']}) NOT verbatim repeated from the slides. Always spell brand names accurately (e.g. OpenAI, never 'Open AI'; ChatGPT, GitHub). NEVER include any http://, https://, github.com, or raw URLs in the Instagram caption (they are unclickable on IG and trigger Meta cybersecurity false positives). End with Save/Follow CTA + 5 niche hashtags."
}}"""

    raw = call_gpt62(
        "You are the Lead Editorial Designer for @agentkystr. Return ONLY valid JSON.",
        prompt,
        expect_json=True,
    )
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    data = _normalize_nested_strings(json.loads(m.group(0) if m else raw))

    accent = data.get("accent_hex", "#38bdf8")
    source_lbl = html_lib.escape(assets["source_label"])
    cat_tag = html_lib.escape(data.get("category_tag", "BREAKING AI NEWS"))

    has_photo = bool(assets.get("real_photo_path") and Path(assets["real_photo_path"]).exists())
    has_card = bool(assets.get("real_card_path") and Path(assets["real_card_path"]).exists())
    hero_img = "real_news_photo.jpg" if has_photo else ("real_article_card.jpg" if has_card else "")
    card_img = "real_article_card.jpg" if has_card else hero_img

    base_css = f"""
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      width: 1080px; height: 1350px; overflow: hidden;
      background: linear-gradient(180deg, #0b101b 0%, #070b13 54%, #05070c 100%);
      border-top: 6px solid {accent};
      color: #f8fafc; font-family: 'Inter', 'DejaVu Sans', system-ui, sans-serif;
      display: flex; flex-direction: column; justify-content: space-between;
      padding: 64px 68px 56px 68px;
    }}
    .top-bar {{ display: flex; justify-content: space-between; align-items: center; }}
    .pill {{
      background: {accent}22; border: 1.5px solid {accent}; color: {accent};
      font-size: 22px; font-weight: 800; letter-spacing: 0.08em;
      padding: 10px 22px; border-radius: 999px; text-transform: uppercase;
    }}
    .brand {{ font-size: 24px; font-weight: 700; color: #94a3b8; }}
    .footer {{
      display: flex; justify-content: space-between; align-items: center;
      border-top: 1px solid rgba(148,163,184,0.22); padding-top: 22px;
      font-size: 21px; color: #94a3b8;
    }}
    .source-tag {{
      background: rgba(15,23,42,0.88); border: 1px solid rgba(148,163,184,0.35);
      color: #e2e8f0; padding: 6px 14px; border-radius: 8px; font-size: 19px; font-weight: 600;
    }}
    .img-frame {{
      position: relative; width: 100%; border-radius: 22px; overflow: hidden;
      border: 2px solid rgba(255,255,255,0.16); box-shadow: 0 22px 60px rgba(0,0,0,0.6);
      background: #0f172a;
    }}
    .img-frame img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .img-credit {{
      position: absolute; right: 16px; bottom: 14px;
      background: rgba(5,7,12,0.86); color: #f1f5f9;
      border: 1px solid rgba(255,255,255,0.22);
      padding: 6px 14px; border-radius: 8px; font-size: 18px; font-weight: 700;
    }}
    """

    slides_html = []

    # Slide 1: Cover with REAL News Photo + Source Credit
    img_block_1 = (
        f'<div class="img-frame" style="height: 490px; margin: 28px 0;">'
        f'<img src="{hero_img}" />'
        f'<div class="img-credit">{source_lbl}</div>'
        f'</div>'
    ) if hero_img else ""
    slides_html.append(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}
    h1 {{ font-size: 62px; line-height: 1.12; font-weight: 900; letter-spacing: -0.02em; }}
    .sub {{ font-size: 30px; line-height: 1.4; color: #cbd5e1; margin-top: 16px; }}
    </style></head><body>
      <div class="top-bar"><div class="pill">{cat_tag}</div><div class="brand">@agentkystr</div></div>
      <div>
        <h1>{html_lib.escape(data['slide1_headline'])}</h1>
        {img_block_1}
        <div class="sub">{html_lib.escape(data['slide1_sub'])}</div>
      </div>
      <div class="footer"><span class="source-tag">{source_lbl}</span><span>Swipe → 1 / 5</span></div>
    </body></html>""")

    # Slide 2: Real Article Screenshot + 3 Facts
    bullets_html = "".join(
        f'<li style="margin-bottom:18px; font-size:28px; line-height:1.38; color:#e2e8f0;">'
        f'<span style="color:{accent}; font-weight:900; margin-right:12px;">▸</span>{html_lib.escape(b)}</li>'
        for b in data.get("slide2_bullets", [])[:3]
    )
    img_block_2 = (
        f'<div class="img-frame" style="height: 410px; margin: 24px 0 28px 0;">'
        f'<img src="{card_img}" style="object-position: top center;" />'
        f'<div class="img-credit">{source_lbl}</div>'
        f'</div>'
    ) if card_img else ""
    slides_html.append(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}
    h2 {{ font-size: 48px; font-weight: 900; color: #ffffff; }}
    ul {{ list-style: none; padding: 0; }}
    </style></head><body>
      <div class="top-bar"><div class="pill">THE FACTS</div><div class="brand">@agentkystr</div></div>
      <div>
        <h2>{html_lib.escape(data['slide2_title'])}</h2>
        {img_block_2}
        <ul>{bullets_html}</ul>
      </div>
      <div class="footer"><span class="source-tag">{source_lbl}</span><span>2 / 5</span></div>
    </body></html>""")

    # Slide 3: Key Metrics Cards
    metrics_html = "".join(
        f'<div style="background:rgba(15,23,42,0.85); border:1.5px solid {accent}55; border-radius:20px; padding:32px 34px; margin-bottom:22px;">'
        f'<div style="font-size:22px; color:#94a3b8; font-weight:700; text-transform:uppercase; letter-spacing:0.06em;">{html_lib.escape(m["label"])}</div>'
        f'<div style="font-size:56px; font-weight:900; color:{accent}; margin:8px 0;">{html_lib.escape(m["value"])}</div>'
        f'<div style="font-size:25px; color:#cbd5e1;">{html_lib.escape(m["note"])}</div>'
        f'</div>'
        for m in data.get("slide3_metrics", [])[:3]
    )
    slides_html.append(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}
    h2 {{ font-size: 50px; font-weight: 900; margin-bottom: 34px; }}
    </style></head><body>
      <div class="top-bar"><div class="pill">BY THE NUMBERS</div><div class="brand">@agentkystr</div></div>
      <div>
        <h2>{html_lib.escape(data['slide3_title'])}</h2>
        {metrics_html}
      </div>
      <div class="footer"><span class="source-tag">{source_lbl}</span><span>3 / 5</span></div>
    </body></html>""")

    # Slide 4: Builder Impact
    points_html = "".join(
        f'<div style="background:rgba(15,23,42,0.82); border-left:6px solid {accent}; border-radius:16px; padding:28px 32px; margin-bottom:24px;">'
        f'<div style="font-size:31px; font-weight:800; color:#fff; margin-bottom:10px;">{idx}. {html_lib.escape(pt["head"])}</div>'
        f'<div style="font-size:26px; line-height:1.4; color:#cbd5e1;">{html_lib.escape(pt["body"])}</div>'
        f'</div>'
        for idx, pt in enumerate(data.get("slide4_points", [])[:3], 1)
    )
    slides_html.append(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}
    h2 {{ font-size: 50px; font-weight: 900; margin-bottom: 34px; }}
    </style></head><body>
      <div class="top-bar"><div class="pill">BUILDER IMPACT</div><div class="brand">@agentkystr</div></div>
      <div>
        <h2>{html_lib.escape(data['slide4_title'])}</h2>
        {points_html}
      </div>
      <div class="footer"><span class="source-tag">{source_lbl}</span><span>4 / 5</span></div>
    </body></html>""")

    # Slide 5: Bottom Line & Follow CTA
    slides_html.append(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}
    .center-box {{ text-align: center; padding: 60px 30px; background: rgba(15,23,42,0.85); border: 2px solid {accent}88; border-radius: 28px; }}
    h2 {{ font-size: 56px; font-weight: 900; line-height: 1.15; margin-bottom: 28px; }}
    .takeaway {{ font-size: 31px; line-height: 1.45; color: #e2e8f0; margin-bottom: 44px; }}
    .cta {{ display: inline-block; background: {accent}; color: #05070c; font-size: 28px; font-weight: 900; padding: 20px 44px; border-radius: 999px; }}
    </style></head><body>
      <div class="top-bar"><div class="pill">BOTTOM LINE</div><div class="brand">@agentkystr</div></div>
      <div class="center-box">
        <h2>{html_lib.escape(data['slide5_headline'])}</h2>
        <div class="takeaway">{html_lib.escape(data['slide5_takeaway'])}</div>
        <div class="cta">Save &amp; Follow @agentkystr for Daily AI Intel</div>
      </div>
      <div class="footer"><span class="source-tag">{source_lbl}</span><span>5 / 5</span></div>
    </body></html>""")

    out_paths: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for idx, sh in enumerate(slides_html, 1):
            hp = work_dir / f"_news_slide_{idx}.html"
            jp = work_dir / f"news_slide_{idx}.jpg"
            hp.write_text(sh, encoding="utf-8")
            page.goto(f"file://{hp}", wait_until="load")
            page.wait_for_timeout(200)
            page.screenshot(path=str(jp), type="jpeg", quality=92)
            out_paths.append(jp)
        browser.close()

    return out_paths, data["caption"]


def produce_news_pair(
    title: str,
    url: str,
    slug: str,
    render_video: bool = True,
    make_reel: bool | None = None,
) -> dict:
    """Produce BOTH a Real-Source News Reel + Real-Source News 5-Slide PPT Carousel."""
    if make_reel is not None:
        render_video = bool(make_reel)
    title = normalize_brand_spelling(title)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    work_dir = NEWS_OUT_DIR / f"news_{ts}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n========== [REAL-SOURCE NEWS] {title} ==========", flush=True)
    print(f"  URL: {url}", flush=True)

    # 1. Harvest REAL press photo + live article screenshot + grounded excerpt
    assets = extract_real_news_assets(url, work_dir)
    source_lbl = assets["source_label"]

    # 2. Generate 5-Slide News PPT Carousel (uses real_news_photo.jpg + real_article_card.jpg!)
    slides, carousel_caption = generate_news_carousel_slides(work_dir, title, assets)
    carousel_caption = normalize_brand_spelling(carousel_caption)
    carousel_caption_path = work_dir / "carousel_caption.txt"
    carousel_caption_path.write_text(carousel_caption, encoding="utf-8")
    print(f"  [News Carousel] Rendered {len(slides)} slides (1080x1350) with real source assets!", flush=True)

    # 3. Generate Real-Source News Reel (V4.0 Iron Shell + Real Photo/Screenshot + Source Credit!)
    real_files_note = []
    if assets.get("real_photo_path"):
        real_files_note.append("`real_news_photo.jpg` (REAL press photo from the article)")
    if assets.get("real_card_path"):
        real_files_note.append("`real_article_card.jpg` (REAL screenshot of the published article header)")
    real_files_str = " and ".join(real_files_note) if real_files_note else "none"

    extra_ctx = (
        f"BREAKING AI NEWS STORY (GROUNDED IN REAL ARTICLE — DO NOT HALLUCINATE FACTS):\n"
        f"Source Attribution Label (MANDATORY ON SCREEN): {source_lbl}\n"
        f"REAL VISUAL ASSETS AVAILABLE IN WORK_DIR: {real_files_str}.\n"
        f"CRITICAL VISUAL MANDATE FOR NEWS CREDIBILITY:\n"
        f"- Beat 1 OR Beat 2 MUST prominently display the REAL news image (`real_news_photo.jpg` and/or "
        f"`real_article_card.jpg`) inside a crisp editorial news frame inside `#creative-stage`!\n"
        f"- Every real image/screenshot frame MUST include a visible bottom-right credit pill reading `{source_lbl}`!\n"
        f"- Use HTML Flexbox for all labels/badges/callouts (never fixed-width SVG text boxes).\n"
        f"- Always spell brand names accurately: OpenAI (never 'Open AI'), ChatGPT, GitHub.\n"
        f"- Avoid bright corner radial-gradient glare overlays; keep the background clean, dark, and legible.\n"
        f"ARTICLE EXCERPT:\n{assets['article_excerpt'][:1500]}"
    )

    sb = _normalize_nested_strings(
        generate_v40_storyboard(title, url, assets["domain"], "news-reel", assets["article_excerpt"][:2000], extra_context=extra_ctx)
    )
    (work_dir / "storyboard_v40.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    # Use softly blurred real press photo / article screenshot as L2 ambient backdrops
    # (foreground `real_news_photo.jpg` & `real_article_card.jpg` remain razor-sharp!)
    if assets.get("real_photo_path"):
        _write_blurred_backdrop(assets["real_photo_path"], work_dir / "l2_scene_1.jpg", radius=16)
    else:
        generate_l2_openai_image(sb.get("image_prompt_1", title), work_dir / "l2_scene_1.jpg")
    if assets.get("real_card_path"):
        _write_blurred_backdrop(assets["real_card_path"], work_dir / "l2_scene_2.jpg", radius=18)
    else:
        generate_l2_openai_image(sb.get("image_prompt_2", title), work_dir / "l2_scene_2.jpg")

    full_script = " ".join(b["spoken"].strip() for b in sb["beats"])
    vo_mp3 = work_dir / "voiceover_v40.mp3"
    synthesize_voiceover(full_script, vo_mp3)
    whisper_json = work_dir / "whisper_v40.json"
    extract_word_timestamps(vo_mp3, whisper_json)
    al = align_beats_and_captions(sb["beats"], whisper_json, keywords=sb.get("highlight_keywords", []))
    (work_dir / "alignment_v40.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")

    html_path = None
    last_err = None
    for attempt in range(1, 3):
        bundle = generate_v40_creative_bundle(
            work_dir, sb, al, source_domain=assets["domain"], mode="news-reel",
            width=1080, height=1920, prev_error=last_err,
        )
        bundle = {
            k: normalize_brand_spelling(v) if isinstance(v, str) else v
            for k, v in bundle.items()
        }
        html_path = assemble_v40_shell_html(work_dir, sb, al, bundle, width=1080, height=1920)
        try:
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)
            print(f"  [News Reel Self-Check] PASSED on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [News Reel Self-Check] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 2:
                raise

    # Save Beat 1 & Beat 2 preview stills for instant QA inspection
    if html_path is not None:
        with sync_playwright() as p:
            br = p.chromium.launch(headless=True)
            pg = br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            pg.goto(f"file://{html_path}", wait_until="load")
            for bi, t in enumerate(al["beat_starts"][:2], 1):
                pg.evaluate(f"window.renderAt && window.renderAt({t + 0.65:.3f})")
                pg.wait_for_timeout(120)
                pg.screenshot(path=str(work_dir / f"news_reel_b{bi}.jpg"), type="jpeg", quality=90)
            br.close()

    reel_caption_path = work_dir / "reel_caption.txt"
    reel_caption_path.write_text(normalize_brand_spelling(sb["caption"]), encoding="utf-8")

    mp4_path = work_dir / f"news_{slug}.mp4"
    if render_video and html_path is not None:
        render_composite_video(
            html_path, mp4_path, vo_mp3, al["duration"],
            fps=30, width=1080, height=1920, beat_times=al["transition_times"],
        )
        print(f"  [News Reel] Rendered broadcast MP4 -> {mp4_path}", flush=True)

    mp4_str = str(mp4_path) if mp4_path.exists() else None
    slide_strs = [str(s) for s in slides]
    return {
        "work_dir": str(work_dir),
        "slides": slide_strs,
        "carousel_slides": slide_strs,
        "carousel_caption": str(carousel_caption_path),
        "mp4": mp4_str,
        "reel_mp4": mp4_str,
        "reel_caption": str(reel_caption_path),
        "source_label": source_lbl,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Real-Source AI News Dual Producer (Reels + PPT Carousel)")
    ap.add_argument("--url", default="", help="Specific news article URL (if omitted, auto-picks top trending AI story)")
    ap.add_argument("--title", default="", help="News title (optional if --url omitted)")
    ap.add_argument("--slug", default="", help="Short slug for output folder")
    ap.add_argument("--no-video", action="store_true", help="Skip 30fps MP4 encoding (fast preview mode)")
    args = ap.parse_args()

    url = args.url.strip()
    title = args.title.strip()
    if not url:
        topics = fetch_trending_ai_topics(NEWS_HISTORY_FILE, limit=3)
        if not topics:
            raise SystemExit("No trending AI news topics found.")
        pick = topics[0]
        url = pick["url"]
        title = title or pick["title"]

    slug = args.slug.strip() or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:32] or "ai-news"
    res = produce_news_pair(title, url, slug, render_video=not args.no_video)
    print("\n=== REAL-SOURCE NEWS PAIR READY ===")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
