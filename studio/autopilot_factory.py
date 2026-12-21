#!/usr/bin/env python3
"""
AgentKystr Studio — V4.0 "Iron Shell + Bespoke Soul" Broadcast Production Factory
Eliminates cookie-cutter overfitting while guaranteeing 100% Meta IG broadcast compliance:
  - IRON SHELL (`shell_v40.py` + `compositor.py` + `voice_engine.py`):
      * Physically locks Meta IG Safe Zone (Top 14%, Bottom 35%, Right 13% CLEAR)
      * Renders zero-reflow keyword-pop subtitles & top safe-edge progress bar automatically
      * Syncs every beat cut & stereo Whoosh SFX to exact Whisper sentence starts (0.00s trim, 1.25x tempo)
      * Masters to 30fps, 12Mbps H.264 High, bt709, de-banding grain, 48kHz Stereo -14 LUFS / <= -1.0 dBTP
  - BESPOKE SOUL (`gpt-6.2-sol` guided by `studio/DIRECTOR_RULES.md`):
      * Invents topic-native 5-6 beat narrative, custom color palette, and bespoke animated HTML/SVG/UI scenes
        inside the 880x772 safe sandbox — NEVER copy-pasting another video's rigid template!
"""

import argparse
import csv
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from media_fetcher import (
    capture_clean_page_asset,
    fetch_trending_ai_topics,
    generate_l2_openai_image,
)
from voice_engine import align_beats_and_captions, extract_word_timestamps, synthesize_voiceover
from shell_v40 import assemble_v40_shell_html
from compositor import render_composite_video

HISTORY_FILE = BASE_DIR / "studio" / "topic_history.json"
DIRECTOR_RULES_FILE = BASE_DIR / "studio" / "DIRECTOR_RULES.md"
CORE_SCHEDULE = BASE_DIR / "04_later_schedule_week1.csv"
BONUS_SCHEDULE = BASE_DIR / "glossquote_bonus_schedule.csv"

# Real dedicated GlossQuote browser-tool web app URLs (NOT the directory index page!)
GLOSSQUOTE_FEATURED_TOOLS = [
    {
        "slug": "images-to-pdf",
        "title": "Images to PDF — 100% Local Browser Merger",
        "url": "https://image-pdf.glossquote.com/en/index.html",
        "pain_point": "Stop uploading private receipts, IDs, or signed contracts to sketchy free PDF websites. GlossQuote's Images to PDF tool lets you drag, reorder, and merge JPEG/PNG files into a clean PDF 100% locally in your browser RAM with zero server uploads.",
    },
    {
        "slug": "table-reconciliation",
        "title": "CSV Table Reconciliation — Find Row Differences Instantly",
        "url": "https://reconcile.glossquote.com/en/index.html",
        "pain_point": "Comparing two massive spreadsheets by eye wastes hours and misses silent errors. GlossQuote reconciles CSV/Excel tables by key 100% locally in your browser to highlight missing, new, and changed rows in seconds.",
    },
    {
        "slug": "merge-bilingual-subtitles",
        "title": "Merge Bilingual Subtitles — Combine Two SRT Tracks",
        "url": "https://bilingual-subs.glossquote.com/en/index.html",
        "pain_point": "Creating dual-language video subtitles shouldn't require clunky desktop software or uploading scripts online. GlossQuote merges two SRT tracks cleanly right inside your browser.",
    },
    {
        "slug": "quick-quote-builder",
        "title": "Quick Quote Builder — Clean Client Quotes in 60 Seconds",
        "url": "https://quote.glossquote.com/en/index.html",
        "pain_point": "Stop fighting broken freelance quote spreadsheets. Enter items, quantities, and pricing locally in GlossQuote and export a sharp client-ready quote in under 60 seconds.",
    },
    {
        "slug": "local-privacy-redact",
        "title": "Local Document Redactor — Black Out Sensitive Info Safely",
        "url": "https://redact.glossquote.com/en/index.html",
        "pain_point": "Uploading sensitive IDs or bank statements just to blur out personal info defeats the whole point of privacy. GlossQuote redacts sensitive text 100% locally in your browser.",
    },
]


LLM_PRICING_PER_M = {
    "gpt-6.3-astra": {"input": 8.00, "cached_input": 0.40, "output": 40.00},
    "gpt-6.2-astra": {"input": 8.00, "cached_input": 0.40, "output": 40.00},
    "gpt-6.2-sol":   {"input": 2.00, "cached_input": 0.10, "output": 10.00},
}


def call_llm_with_usage(
    system: str,
    user: str,
    model: str = "gpt-6.3-astra",
    expect_json: bool = False,
) -> tuple[str, dict]:
    """Call OpenAI Chat Completions and return (content, usage_cost_dict)."""
    api_key = os.environ["OPENAI_API_KEY"]
    payload: dict = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if expect_json:
        payload["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw = data["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\n", "", raw)
        raw = re.sub(r"\n```$", "", raw).strip()

    u = data.get("usage") or {}
    in_tok = int(u.get("prompt_tokens", 0))
    cached_tok = int((u.get("prompt_tokens_details") or {}).get("cached_tokens", 0))
    uncached_in = max(0, in_tok - cached_tok)
    out_tok = int(u.get("completion_tokens", 0))
    rates = LLM_PRICING_PER_M.get(model, LLM_PRICING_PER_M["gpt-6.3-astra"])
    cost_usd = (
        (uncached_in / 1e6) * rates["input"]
        + (cached_tok / 1e6) * rates["cached_input"]
        + (out_tok / 1e6) * rates["output"]
    )
    usage_info = {
        "model": model,
        "prompt_tokens": in_tok,
        "cached_tokens": cached_tok,
        "completion_tokens": out_tok,
        "cost_usd": round(cost_usd, 5),
    }
    print(
        f"  [LLM {model}] in={in_tok} (cached={cached_tok}) out={out_tok} | cost=${cost_usd:.4f}",
        flush=True,
    )
    return raw, usage_info


def call_gpt62(system: str, user: str, model: str = "gpt-6.2-sol", expect_json: bool = False) -> str:
    raw, _ = call_llm_with_usage(system, user, model=model, expect_json=expect_json)
    return raw


def has_existing_slot(csv_path: Path, schedule_date: str, pub_time: str) -> bool:
    if not csv_path.exists():
        return False
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["publish_date_est"].strip() == schedule_date and row["publish_time_est"].strip() == pub_time:
                return True
    return False


def next_post_id(csv_path: Path, prefix: str) -> str:
    max_n = 0
    if csv_path.exists():
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                m = re.match(rf"^{re.escape(prefix)}(\d+)$", row["post_id"].strip())
                if m:
                    max_n = max(max_n, int(m.group(1)))
    return f"{prefix}{max_n + 1:02d}"


def upsert_schedule_row(csv_path: Path, new_row: dict) -> None:
    fields = [
        "post_id", "publish_date_est", "publish_time_est", "format",
        "media_files", "caption", "first_comment_hashtags",
        "manychat_keyword", "cta_goal", "status",
    ]
    rows = []
    replaced = False
    if csv_path.exists():
        with open(csv_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["post_id"].strip() == new_row["post_id"]:
                    rows.append(new_row)
                    replaced = True
                else:
                    rows.append(r)
    if not replaced:
        rows.append(new_row)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def record_used_url(url: str) -> None:
    data = {"used_urls": []}
    if HISTORY_FILE.exists():
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    if url not in data["used_urls"]:
        data["used_urls"].append(url)
    HISTORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _enforce_universal_storyboard_invariants(storyboard: dict, mode: str) -> dict:
    """Enforce ONLY universal broadcast invariants (spoken CTA present, valid beat count) — zero creative handcuffs."""
    beats = storyboard.get("beats") or []
    if len(beats) < 4:
        raise RuntimeError(f"Storyboard returned too few beats ({len(beats)}).")
    last = beats[-1]
    spoken_cta = (last.get("spoken") or "").strip()
    if "kystr" not in spoken_cta.lower() or "follow" not in spoken_cta.lower():
        if mode == "glossquote-bonus":
            last["spoken"] = "[confident] Would you trust random sites with private files? Try it free via the link in bio and follow Agent Kystr."
        else:
            last["spoken"] = "[confident] Would you use this in your workflow? Follow Agent Kystr for daily 30-second AI briefings."
    return storyboard


def generate_v40_storyboard(
    title: str,
    target_url: str,
    domain: str,
    mode: str,
    extracted_text: str,
    extra_context: str = "",
) -> dict:
    """Step 1 (`gpt-6.2-sol` Creative Director): Invents a topic-native 5-6 beat narrative & bespoke visual concepts."""
    rules_md = DIRECTOR_RULES_FILE.read_text(encoding="utf-8") if DIRECTOR_RULES_FILE.exists() else ""

    system_msg = (
        "You are an Emmy-caliber Creative Director for @agentkystr (Vox + Apple Keynote + Fireship aesthetic). "
        "Design a genuinely UNIQUE, topic-native Instagram Reel storyboard — NEVER recycle a generic template!\n\n"
        + rules_md
    )

    cta_rule = (
        'Final beat spoken MUST ask a relatable question AND say "Try it free via the link in bio and follow Agent Kystr."'
        if mode == "glossquote-bonus"
        else 'Final beat spoken MUST ask a sharp discussion question AND say "Follow Agent Kystr for daily 30-second AI briefings."'
    )

    user_msg = f"""Design a bespoke 5-or-6-Beat Instagram Reel Storyboard JSON (target 22-27s at 1.25x voice speed; 72-88 total spoken words).

TOPIC: {title}
SOURCE URL: {target_url} (Domain: {domain})
MODE: {mode}
{f"PRODUCT BRIEF: {extra_context}" if extra_context else ""}

GROUNDED PAGE FACTS (stay 100% factually accurate):
{extracted_text[:3200]}

DESIGN BRIEF:
- Pick a custom 2-color accent palette (`accent_hex`, `accent2_hex`) that matches THIS topic's vibe.
- Invent 5 or 6 distinct beats where EVERY beat has a bespoke, topic-native `visual_concept` that SHOWS what the narrator is saying right now (custom animated SVG diagrams, interactive UI workflows, split comparisons, vivid visual metaphors, or a clean showcase of `l1_app_ui.jpg` ONLY where showing the actual web app/page genuinely shines!).
- Beat 1 MUST open with an eye-catching, topic-native VISUAL HOOK right at `t=0.00s` + curiosity/tension spoken hook.
- {cta_rule}

RETURN ONLY VALID RAW JSON:
{{
  "theme": {{
    "accent_hex": "#...",
    "accent2_hex": "#...",
    "mood": "brief art direction vibe"
  }},
  "beats": [
    {{
      "id": "hook",
      "bg_slot": 1,
      "spoken": "[punchy] 10-15 word curiosity hook with exact punctuation & hyphens.",
      "visual_concept": "Detailed art direction for custom animated HTML/SVG/UI visual in THIS beat"
    }}
  ],
  "highlight_keywords": ["14-18 high-impact nouns/numbers/verbs/proper-nouns — ZERO stopwords like the/of/and/to"],
  "image_prompt_1": "Photorealistic dramatic high-contrast dark editorial visual for Beat 1 backdrop (no text/faces)",
  "image_prompt_2": "Distinct second photorealistic dark editorial visual for alternating beats (different lighting/subject, no text/faces)",
  "caption": "DO NOT summarize the video! Give COMPLEMENTARY save-worthy value NOT spoken in the Reel:\\nLine 1 = Save-worthy hook (e.g. 'Bookmark this for the exact setup checklist 👇')\\n\\n3-4 crisp bullet points with NEW practical value (e.g. quick-start commands, 3-step workflow checklist, pro tip, or pitfall to avoid) + plain-text source name (NEVER include http://, https://, github.com, or raw URLs in the IG caption!)\\n\\n1 sharp discussion question\\n\\n4-5 clean niche hashtags"
}}"""

    raw = call_gpt62(system_msg, user_msg, model="gpt-6.2-sol", expect_json=True)
    return _enforce_universal_storyboard_invariants(json.loads(raw), mode)


def generate_v40_creative_bundle(
    work_dir: Path,
    storyboard: dict,
    alignment: dict,
    source_domain: str,
    mode: str,
    width: int = 1080,
    height: int = 1920,
    prev_error: str | None = None,
) -> dict:
    """
    Step 2 (`gpt-6.2-sol` Bespoke Motion Artist):
    Hand-crafts custom CSS, HTML, and deterministic `window.renderCreative(t, beatIdx, localT, prog, BEATS)`
    strictly inside the Iron Shell's safe sandbox (`880 x 772 px` for 9:16).
    """
    rules_md = DIRECTOR_RULES_FILE.read_text(encoding="utf-8") if DIRECTOR_RULES_FILE.exists() else ""
    stage_w, stage_h = (1680, 790) if width > height else (880, 772)

    beats_brief = []
    for i, b in enumerate(storyboard["beats"]):
        s = alignment["beat_starts"][i]
        e = alignment["beat_starts"][i + 1] if i + 1 < len(alignment["beat_starts"]) else alignment["duration"]
        beats_brief.append({
            "beatIdx": i,
            "id": b.get("id", f"beat_{i+1}"),
            "start": s,
            "end": e,
            "duration": round(e - s, 2),
            "spoken": b["spoken"],
            "visual_concept": b["visual_concept"],
        })

    has_app_ui = (work_dir / "l1_app_ui.jpg").exists()
    has_news_photo = (work_dir / "real_news_photo.jpg").exists()
    has_news_card = (work_dir / "real_article_card.jpg").exists()
    news_assets_note = ""
    if has_news_photo:
        news_assets_note += f"\n- `real_news_photo.jpg` (REAL press photo from `{source_domain}` — MANDATORY: prominently frame this real image in Beat 1 or Beat 2 with a crisp bottom-right badge `Source: {source_domain}` for authentic news credibility!)"
    if has_news_card:
        news_assets_note += f"\n- `real_article_card.jpg` (REAL live screenshot of the published article on `{source_domain}` — MANDATORY: showcase this real article card in Beat 1 or Beat 2 inside a clean rounded news frame with a visible bottom-right badge `Source: {source_domain}`!)"
    assets_note = (
        f"- `l2_scene_1.jpg` and `l2_scene_2.jpg` (already animated smoothly as full-bleed ambient backdrops by the Iron Shell; you may ALSO frame either inside a crisp hero panel if desired!)\n"
        + (f"- `l1_app_ui.jpg` (clean, popup-free real screenshot of `{source_domain}` — use ONLY if showing the live web app/page clearly strengthens a beat; NEVER force it if an animated SVG diagram or interactive UI demo is cleaner and sharper!)" if has_app_ui else "")
        + news_assets_note
    )

    system_msg = (
        "You are a world-class broadcast motion-graphics engineer (Apple Keynote + Vox + Fireship). "
        "You are coding ONLY the bespoke visual scenes inside an already-safe Iron Shell container (`#creative-stage`). "
        "Return ONLY valid raw JSON with exact keys `css`, `html`, `js`.\n\n"
        + rules_md
    )

    error_block = f"\nPREVIOUS SMOKE TEST ERROR — FIX THIS IMMEDIATELY:\n{prev_error}\n" if prev_error else ""

    user_msg = f"""Build the bespoke animated scenes for this @agentkystr Reel inside `#creative-stage` (`width: {stage_w}px; height: {stage_h}px; position: relative; overflow: hidden;`).
{error_block}
WHAT THE IRON SHELL ALREADY HANDLES FOR YOU (DO NOT DUPLICATE!):
- Safe Zone margins (Top 14%, Bottom 35%, Right 13% are ALREADY outside `#creative-stage`!)
- Top progress bar (`y=272px`) — ALREADY rendered!
- Bottom zero-reflow keyword-pop subtitles (`y=1076..1236px`) — ALREADY rendered!
- Full-bleed smooth Ken Burns background (`l2_scene_1.jpg` / `l2_scene_2.jpg`) — ALREADY rendered! (Call `window.setShellBackdrop(0.45..0.82)` inside `renderCreative` whenever you want brighter/darker backdrop mood!)
- Helper math functions ALREADY in global scope: `clamp(v,lo,hi)`, `easeOutCubic(u)`, `easeOutBack(u)`, `easeInOut(u)`.
- CSS variables ALREADY defined: `--accent` ({storyboard['theme'].get('accent_hex', '#00F0B5')}), `--accent2` ({storyboard['theme'].get('accent2_hex', '#38BDF8')}), `--ink` (#FFFFFF).

AVAILABLE LOCAL IMAGE FILES (same directory):
{assets_note}

EXACT ALIGNED BEATS TO CHOREOGRAPH (match every single beat's spoken words with rich, bespoke motion!):
{json.dumps(beats_brief, indent=2, ensure_ascii=False)}

CRAFT MANDATES (MAKE THIS FEEL LIKE A 95/100 HAND-CRAFTED STUDIO REEL!):
1. **ZERO COOKIE-CUTTER CLONING**: Build real, custom inline `<svg>` diagrams (animated stroke-dashoffset paths, glowing data packets moving along curves, pulsing hub-and-spoke nodes, animated drag-and-drop file cards, local privacy shields, live wireframe UI assembly, before/after interactive UI cards — whatever genuinely visualizes THIS specific story!).
2. **FRAME 0 VISUAL HOOK (`beatIdx === 0 && localT === 0`)**: Frame 0 MUST ALREADY show a bold, bright, high-contrast **topic-native visual centerpiece** (animated icon/diagram/metaphor/callout) at `opacity: 1` so the first frame immediately stops the scroll! Then punch/reveal the crisp editorial headline smoothly right after (`localT: 0.35..0.70s`) or animate it into place cleanly!
3. **EVERY BEAT LOOKS DISTINCT**: Each beat `0..{len(beats_brief)-1}` has its own `<div class="scene" id="scene-0">` ... `<div class="scene" id="scene-{len(beats_brief)-1}">` (`position: absolute; inset: 0;`). Only the active beat is visible (`opacity: 1; visibility: visible;`), entering with crisp kinetic energy (`easeOutCubic`/`easeOutBack`, `0.25s`) and continuous smooth motion throughout the beat!
4. **FINAL CTA BEAT (`beatIdx === {len(beats_brief)-1}`)**: Include `@AGENTKYSTR`, a sleek subtle geometric brand mark (NEVER rotate > `±16deg` edge-on!), the discussion question from the final beat's spoken text, and a compact glowing HTML Flexbox follow pill (`max-width: 760px; font-size: 28px; padding: 14px 28px;`, concise label: `{"FREE TOOL IN BIO · @AGENTKYSTR" if mode == "glossquote-bonus" else "FOLLOW @AGENTKYSTR"}` — NEVER cram a 40+ char line that hits the 880px stage border!).
5. **PHONE READABILITY, ZERO OVERLAP & CLEANLINESS**:
   - **CRITICAL**: Build ALL buttons, pills, badges, UI rows, and CTA bars using **HTML/CSS Flexbox** (`display: inline-flex; align-items: center; gap: 10px; padding: 10px 22px; max-width: 780px;`) — NEVER fixed-width SVG `<rect>` + `<text>` for buttons/pills (which causes icon-text collision and right-edge overflow!).
   - Every visible text label `>= 28px` (headlines `54–70px`, diagram labels `28–34px`). Zero microscopic `<22px` clutter!
   - Keep EVERY element (including bordered pills and cards!) at least **`20px` inside** `{stage_w}x{stage_h}px` on all 4 sides so nothing ever crowds or clips `#creative-stage` edges.
   - ZERO CSS `@keyframes`, ZERO `requestAnimationFrame`, ZERO `Date.now()`.
   - Define `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` cleanly with ZERO runtime exceptions!

RETURN ONLY VALID RAW JSON WITH EXACT KEYS:
{{
  "css": "pure CSS rules scoped cleanly to .scene and your custom elements (no <style> tags)",
  "html": "pure HTML markup for #scene-0 .. #scene-{len(beats_brief)-1} (no <html>/<body> wrappers)",
  "js": "pure JavaScript defining window.renderCreative(t, beatIdx, localT, prog, BEATS) (no <script> tags)"
}}"""

    raw = call_gpt62(system_msg, user_msg, model="gpt-6.2-sol", expect_json=True)
    bundle = json.loads(raw)
    for k in ("css", "html", "js"):
        if k not in bundle or not isinstance(bundle[k], str):
            raise RuntimeError(f"Creative bundle missing string key '{k}'")
    return bundle


def smoke_test_v40_stage(html_path: Path, beat_starts: list[float], duration: float, width: int, height: int) -> None:
    """
    Automated Playwright Self-Check QA (runs BEFORE rendering a single video frame):
    Verifies zero JS errors, visible content on every beat, AND zero geometry defects:
      1. Zero text/button/pill crowding or clipping within 14px of `#creative-stage` edges
      2. Zero SVG `<text>` overflowing its enclosing `<rect>` pill/box
      3. Zero SVG icon `<path>`/`<polyline>` colliding with sibling `<text>`
      4. Zero HTML button/pill horizontal overflow (`scrollWidth > clientWidth`)
    """
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    layout_issues: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(html_path.resolve().as_uri(), wait_until="load")

        if not page.evaluate("typeof window.renderCreative === 'function'"):
            browser.close()
            raise RuntimeError("window.renderCreative is not defined by creative JS.")

        # Test Frame 0 + midpoint of every beat (when all pills/CTA/elements have settled)
        test_points = [(0, 0.0)]
        for i, s in enumerate(beat_starts):
            e = beat_starts[i + 1] if i + 1 < len(beat_starts) else duration
            test_points.append((i, round(s + (e - s) * 0.62, 2)))

        for b_idx, ts in test_points:
            page.evaluate(f"window.setTime({ts:.3f})")
            if errors:
                browser.close()
                raise RuntimeError(f"JS runtime error at t={ts:.2f}s: {errors[0]}")

            diag = page.evaluate("""(beatIdx) => {
                const st = document.getElementById('creative-stage');
                if (!st) return { vis: 0, issues: ['Missing #creative-stage'] };
                const stR = st.getBoundingClientRect();
                const PAD = 14;
                const visScenes = Array.from(st.children).filter(el => {
                    const cs = getComputedStyle(el);
                    return cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.2;
                });
                const issues = [];
                if (visScenes.length === 0) return { vis: 0, issues: ['No visible scene'] };

                const isVis = (el) => {
                    let cur = el;
                    while (cur && cur !== st) {
                        const cs = getComputedStyle(cur);
                        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.15) return false;
                        cur = cur.parentElement;
                    }
                    return true;
                };

                for (const sc of visScenes) {
                    // 1. Check SVG <text> clipping/crowding stage edge, overflowing its <rect>, or colliding with sibling icon <path>
                    for (const tEl of sc.querySelectorAll('svg text')) {
                        if (!isVis(tEl)) continue;
                        const txt = (tEl.textContent || '').trim();
                        if (!txt) continue;
                        const tr = tEl.getBoundingClientRect();
                        if (tr.width < 2 || tr.height < 2) continue;
                        if (tr.right > stR.right - PAD || tr.left < stR.left + PAD || tr.bottom > stR.bottom - 8 || tr.top < stR.top + 8) {
                            issues.push(`Beat ${beatIdx}: SVG text "${txt.slice(0,36)}" crowds/clips #creative-stage edge (keep >=16px margin)!`);
                        }
                        const parentG = tEl.parentElement;
                        if (parentG && parentG.tagName.toLowerCase() === 'g') {
                            const rects = Array.from(parentG.children).filter(c => c.tagName.toLowerCase() === 'rect' && isVis(c));
                            for (const rc of rects) {
                                const rr = rc.getBoundingClientRect();
                                if (rr.top <= tr.top + 8 && rr.bottom >= tr.bottom - 8 && rr.width > 40) {
                                    if (tr.right > rr.right - 6 || tr.left < rr.left + 6) {
                                        issues.push(`Beat ${beatIdx}: SVG text "${txt.slice(0,36)}" overflows its <rect> border (use HTML Flexbox pill instead)!`);
                                    }
                                }
                            }
                            const icons = Array.from(parentG.children).filter(c =>
                                ['path', 'polyline', 'polygon'].includes(c.tagName.toLowerCase()) && isVis(c)
                            );
                            for (const ic of icons) {
                                const ir = ic.getBoundingClientRect();
                                if (ir.width > 60 || ir.height > 60 || ir.width < 4 || ir.height < 4) continue;
                                const ox = Math.min(tr.right, ir.right) - Math.max(tr.left, ir.left);
                                const oy = Math.min(tr.bottom, ir.bottom) - Math.max(tr.top, ir.top);
                                if (ox > 2 && oy > 2) {
                                    issues.push(`Beat ${beatIdx}: SVG icon overlaps text "${txt.slice(0,30)}" by ${Math.round(ox)}px (use HTML Flexbox gap instead)!`);
                                }
                            }
                        }
                    }

                    // 2. Check HTML text & bordered pill/button boxes for horizontal overflow or crowding stage edges
                    for (const hEl of sc.querySelectorAll('h1, h2, h3, button, a, div, span, p')) {
                        if (!isVis(hEl) || hEl.closest('svg')) continue;
                        const cs = getComputedStyle(hEl);
                        const hr = hEl.getBoundingClientRect();
                        if (hr.width < 4 || hr.height < 4) continue;
                        if (hEl.scrollWidth > hEl.clientWidth + 4 && cs.overflowX !== 'visible') {
                            const txt = (hEl.innerText || '').trim().replace(/\\s+/g, ' ');
                            if (txt) issues.push(`Beat ${beatIdx}: HTML element "${txt.slice(0,36)}" overflows its box horizontally!`);
                        }
                        const hasBorder = parseFloat(cs.borderLeftWidth) >= 1 && parseFloat(cs.borderRightWidth) >= 1 && hr.height <= 120;
                        if ((hEl.children.length === 0 || hasBorder) && (hEl.innerText || '').trim()) {
                            const txt = (hEl.innerText || '').trim().replace(/\\s+/g, ' ');
                            if (hr.right > stR.right - PAD || hr.left < stR.left + PAD || hr.bottom > stR.bottom - 8 || hr.top < stR.top + 8) {
                                issues.push(`Beat ${beatIdx}: HTML pill/text "${txt.slice(0,36)}" crowds/clips #creative-stage edge (shrink font or shorten label)!`);
                            }
                        }
                    }
                }
                return { vis: visScenes.length, issues: Array.from(new Set(issues)) };
            }""", b_idx)

            if diag["vis"] == 0:
                browser.close()
                raise RuntimeError(f"No visible scene inside #creative-stage at t={ts:.2f}s!")
            layout_issues.extend(diag["issues"])

        browser.close()

    if layout_issues:
        uniq = list(dict.fromkeys(layout_issues))[:8]
        raise RuntimeError("Layout self-check failed:\n- " + "\n- ".join(uniq))


def produce_reel(
    mode: str,
    schedule_date: str,
    aspect: str = "9:16",
    force: bool = False,
    override_url: str | None = None,
    override_title: str | None = None,
    override_post_id: str | None = None,
    override_badge: str | None = None,
    reuse_images: bool = False,
) -> Path | None:
    if schedule_date.lower() == "today":
        schedule_date = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    orient = "portrait" if aspect == "9:16" else "landscape"
    extra_context = ""

    if mode == "ai-dispatch":
        csv_path = CORE_SCHEDULE
        pub_time = "18:00"
        if not force and not override_post_id and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled.", flush=True)
            return None
        if override_url and override_title:
            target_url = override_url
            title = override_title
            domain = urllib.parse.urlparse(target_url).netloc.replace("www.", "")
        else:
            topics = fetch_trending_ai_topics(HISTORY_FILE, limit=3)
            if not topics:
                raise RuntimeError("No fresh trending AI topics found on Hacker News.")
            topic = topics[0]
            target_url = topic["url"]
            title = topic["title"]
            domain = topic["domain"]
        post_id = override_post_id or next_post_id(csv_path, "P")
        rel_out = f"reels/{post_id.lower()}_ai_dispatch.mp4"
    elif mode == "evergreen-reel":
        csv_path = CORE_SCHEDULE
        pub_time = "09:00"
        if not force and not override_post_id and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled.", flush=True)
            return None
        if not override_url or not override_title:
            raise ValueError("evergreen-reel mode requires --url and --title.")
        target_url = override_url
        title = override_title
        domain = urllib.parse.urlparse(target_url).netloc.replace("www.", "")
        post_id = override_post_id or next_post_id(csv_path, "P")
        rel_out = f"reels/{post_id.lower()}_evergreen.mp4"
    else:
        csv_path = BONUS_SCHEDULE
        pub_time = "12:30"
        if not force and not override_post_id and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] GlossQuote bonus {schedule_date} {pub_time} EST slot already scheduled.", flush=True)
            return None
        idx = 0
        if BONUS_SCHEDULE.exists():
            with open(BONUS_SCHEDULE, newline="", encoding="utf-8") as f:
                idx = len(list(csv.DictReader(f)))
        tool = next(
            (t for t in GLOSSQUOTE_FEATURED_TOOLS if override_url and t["url"] == override_url),
            GLOSSQUOTE_FEATURED_TOOLS[idx % len(GLOSSQUOTE_FEATURED_TOOLS)],
        )
        target_url = override_url or tool["url"]
        title = override_title or tool["title"]
        extra_context = tool["pain_point"]
        domain = urllib.parse.urlparse(target_url).netloc.replace("www.", "")
        post_id = override_post_id or next_post_id(csv_path, "GQ")
        rel_out = f"reels/{post_id.lower()}_{tool['slug']}.mp4"

    work_dir = BASE_DIR / "studio" / "work" / post_id.lower()
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== [V4.0 Iron Shell + Soul] Producing {post_id} ({mode}) for {schedule_date} {pub_time} EST | {title} ===", flush=True)

    # 1. L1 Clean Page Capture (popup/banner-free!) + grounded text
    l1 = capture_clean_page_asset(target_url, work_dir)
    print(f"[L1] Clean page captured from {domain} ({len(l1['extracted_text'])} chars text)", flush=True)

    # 2. Creative Director (`gpt-6.2-sol`): Bespoke topic-native 5-6 beat storyboard
    storyboard = generate_v40_storyboard(
        title, target_url, domain, mode, l1["extracted_text"], extra_context=extra_context,
    )
    (work_dir / "storyboard_v40.json").write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Director] Theme={storyboard['theme']} | Beats={len(storyboard['beats'])}", flush=True)

    # 3. L2 Photorealistic Backdrops via `gpt-image-2.6-flare`
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    bg1_path = work_dir / "l2_scene_1.jpg"
    bg2_path = work_dir / "l2_scene_2.jpg"
    if not (reuse_images and bg1_path.exists()):
        generate_l2_openai_image(storyboard["image_prompt_1"], bg1_path, model=img_model, orientation=orient)
    if not (reuse_images and bg2_path.exists()):
        generate_l2_openai_image(storyboard["image_prompt_2"], bg2_path, model=img_model, orientation=orient)

    # 4. Voiceover (Fish Drama 3 -> 0.00s trim -> 1.25x @ 48kHz) + Exact Beat-Locked Whisper Alignment
    full_script = " ".join(b["spoken"].strip() for b in storyboard["beats"])
    vo_mp3 = work_dir / "voiceover_v40.mp3"
    vo_meta = synthesize_voiceover(full_script, vo_mp3)
    print(f"[Voice] {vo_meta}", flush=True)

    whisper_json = work_dir / "whisper_v40.json"
    extract_word_timestamps(vo_mp3, whisper_json)
    alignment = align_beats_and_captions(
        storyboard["beats"],
        whisper_json,
        keywords=storyboard.get("highlight_keywords", []),
    )
    (work_dir / "alignment_v40.json").write_text(json.dumps(alignment, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Sync] Beat Starts: {alignment['beat_starts']} | Duration: {alignment['duration']}s | Chunks: {len(alignment['caption_chunks'])}", flush=True)

    # 5. Bespoke Motion Artist (`gpt-6.2-sol`): Hand-craft custom HTML/SVG/JS inside the Iron Shell + Smoke QA!
    html_path = None
    last_err = None
    for attempt in range(1, 3):
        bundle = generate_v40_creative_bundle(
            work_dir, storyboard, alignment, source_domain=domain, mode=mode,
            width=width, height=height, prev_error=last_err,
        )
        (work_dir / "creative_v40.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
        html_path = assemble_v40_shell_html(work_dir, storyboard, alignment, bundle, width=width, height=height)
        try:
            smoke_test_v40_stage(html_path, alignment["beat_starts"], alignment["duration"], width, height)
            print(f"[Motion Artist] Bespoke V4.0 stage PASSED smoke QA on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"[Motion Artist] Attempt {attempt} smoke QA failed: {last_err}", flush=True)
            if attempt == 2:
                raise

    assert html_path is not None

    # 6. Broadcast Mastering (30fps, 12Mbps, bt709, 48kHz Stereo -14 LUFS / -1.4 dBTP) + Automated QA Gate
    out_mp4 = BASE_DIR / "visuals" / rel_out
    render_composite_video(
        html_path, out_mp4, vo_mp3, alignment["duration"],
        fps=30, width=width, height=height,
        beat_times=alignment["transition_times"],
    )

    upsert_schedule_row(csv_path, {
        "post_id": post_id,
        "publish_date_est": schedule_date,
        "publish_time_est": pub_time,
        "format": "Reel",
        "media_files": rel_out,
        "caption": storyboard["caption"],
        "first_comment_hashtags": "",
        "manychat_keyword": "NONE",
        "cta_goal": "GlossQuote Traffic" if mode == "glossquote-bonus" else "Viral Reach + Saves",
        "status": "Ready to Publish",
    })
    if mode == "ai-dispatch":
        record_used_url(target_url)
    print(f"Scheduled {post_id} into {csv_path.name} -> visuals/{rel_out}", flush=True)
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["ai-dispatch", "glossquote-bonus", "evergreen-reel"], required=True)
    ap.add_argument("--schedule-date", default="today", help="YYYY-MM-DD (EST) or 'today'")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    ap.add_argument("--force", action="store_true", help="Produce even if slot already exists")
    ap.add_argument("--reuse-images", action="store_true", help="Reuse existing l2_scene_*.jpg in work_dir")
    ap.add_argument("--url", default=None, help="Optional explicit source URL")
    ap.add_argument("--title", default=None, help="Optional explicit topic title")
    ap.add_argument("--post-id", default=None, help="Optional explicit post_id (e.g. P15)")
    ap.add_argument("--badge", default=None, help="Legacy arg (unused in V4.0)")
    args = ap.parse_args()
    produce_reel(
        args.mode, args.schedule_date, args.aspect,
        force=args.force,
        override_url=args.url,
        override_title=args.title,
        override_post_id=args.post_id,
        override_badge=args.badge,
        reuse_images=args.reuse_images,
    )


if __name__ == "__main__":
    main()
