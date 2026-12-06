#!/usr/bin/env python3
"""
AgentKystr Studio — Broadcast-Grade V2.1 Automated Production Factory
Zero high-cost AI video (no Seedance/Veo) — combines:
  - L1: Real live webpage captures framed cleanly inside dark-chrome browser windows (zero text collision)
  - L2: 2 bespoke photorealistic editorial visuals via OpenAI `gpt-image-2.6-flare` (smooth Ken Burns motion)
  - L4: `gpt-6.2-sol` 5-beat magazine motion graphics + animated stat/callout cards + Whisper millisecond captions
  - Audio: Fish Audio `drama-3` + rotating copyright-free BGM with FFmpeg `sidechaincompress` auto-ducking
  - QA Gate: Automated 5-point luma/black-frame check + zero-error FFmpeg decode verification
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
    capture_l1_browser_media,
    fetch_trending_ai_topics,
    generate_l2_openai_image,
)
from voice_engine import build_caption_chunks, extract_word_timestamps, synthesize_voiceover
from compositor import render_composite_video

HISTORY_FILE = BASE_DIR / "studio" / "topic_history.json"
CORE_SCHEDULE = BASE_DIR / "04_later_schedule_week1.csv"
BONUS_SCHEDULE = BASE_DIR / "glossquote_bonus_schedule.csv"

GLOSSQUOTE_FEATURED_TOOLS = [
    {
        "slug": "images-to-pdf",
        "title": "Images to PDF — 100% Local Browser Merger",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Stop uploading private receipts, IDs, or contracts to sketchy free PDF websites. GlossQuote combines JPEG/PNG into a clean PDF 100% locally in your browser.",
    },
    {
        "slug": "table-reconciliation",
        "title": "CSV Table Reconciliation — Find Row Differences Instantly",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Comparing two huge spreadsheets by eye wastes hours. GlossQuote matches rows by key locally in your browser to flag missing, new, and changed entries in seconds.",
    },
    {
        "slug": "merge-bilingual-subtitles",
        "title": "Merge Bilingual Subtitles — Combine Two SRT Tracks",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Need dual-language subtitles for your videos without paid software? GlossQuote merges two SRT tracks cleanly right in your browser.",
    },
    {
        "slug": "quick-quote-builder",
        "title": "Quick Quote Builder — Clean Client Quotes in 60 Seconds",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Stop rebuilding messy freelance quote spreadsheets. Enter items, quantities, and prices in GlossQuote and export a clean quote instantly.",
    },
]


def call_gpt62(system: str, user: str, model: str = "gpt-6.2-sol") -> str:
    api_key = os.environ["OPENAI_API_KEY"]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw = data["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\n", "", raw)
        raw = re.sub(r"\n```$", "", raw).strip()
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


def build_broadcast_5beat_html(
    work_dir: Path,
    topic_title: str,
    target_url: str,
    source_domain: str,
    badge_text: str,
    script_data: dict,
    words: list[dict],
    duration: float,
    width: int,
    height: int,
) -> Path:
    """
    Generate Broadcast-Grade 5-Beat HTML Motion Stage via `gpt-6.2-sol`.
    Every beat has a rich visual focal point (ZERO empty center, ZERO pitch-black screen, ZERO text collision).
    """
    b1 = round(duration * 0.16, 2)
    b2 = round(duration * 0.34, 2)
    b3 = round(duration * 0.52, 2)
    b4 = round(duration * 0.70, 2)
    b5 = round(duration * 0.86, 2)
    beat_times = [b1, b2, b3, b4, b5]
    caption_chunks = build_caption_chunks(words)
    takeaways = script_data.get("takeaways") or [
        script_data["scene_titles"][0],
        f"{script_data['key_callout']['big_stat']} — {script_data['key_callout']['label']}",
        script_data["scene_titles"][1],
    ]
    has_tall = (work_dir / "l1_tall.jpg").exists()
    beat2_img = "l1_tall.jpg" if has_tall else "l1_shot_1.jpg"

    prompt = f"""You are a world-class viral motion-graphics director (Apple Keynote + Vox + top 1M-view AI Reels) building a {duration}s vertical Instagram Reel ({width}x{height}) as a single self-contained HTML file.
CRITICAL GOAL: MAXIMUM KINETIC DYNAMISM — EVERY SINGLE SECOND MUST FEEL ALIVE, SNAPPY, AND CINEMATIC (NEVER STATIC SLIDESHOW!).

LOCAL VISUAL ASSETS AVAILABLE IN THE EXACT SAME FOLDER:
1. `l2_scene_1.jpg` — Photorealistic cinematic dark tech scene #1
2. `l2_scene_2.jpg` — Photorealistic cinematic dark tech scene #2
3. `{beat2_img}` — Tall live webpage capture of `{target_url}` (use for REAL smooth vertical scrolling inside the 3D browser!)
4. `l1_shot_2.jpg` — Real scrolled webpage capture #2 of `{target_url}` (ALREADY contains a pixel-accurate emerald DOM highlight outline around the exact target paragraph!)

STORY DATA:
- Topic: {topic_title}
- Badge: {badge_text} | Domain: {source_domain}
- 3 Editorial Scene Headlines: {json.dumps(script_data['scene_titles'], ensure_ascii=False)}
- Key Stat / Callout Card (for Beat 3): {json.dumps(script_data['key_callout'], ensure_ascii=False)}
- 3 Fast Kinetic Takeaways (for Beat 5): {json.dumps(takeaways[:3], ensure_ascii=False)}
- PRE-SEGMENTED PHRASE-AWARE CAPTION CHUNKS (duration={duration}s — RENDER THESE EXACT CHUNKS VERBATIM, DO NOT RE-SPLIT!):
{json.dumps(caption_chunks, ensure_ascii=False)}

MANDATORY V3.0 HIGH-MOTION CHOREOGRAPHY RULES (ZERO EXCEPTIONS):
1. ZERO PITCH-BLACK SCREENS & ZERO TEXT COLLISION: Every millisecond from 0.0s to {duration}s has rich visible cinematic imagery behind a balanced editorial scrim (`rgba(6,8,13,0.42)` to `0.76`). Webpage screenshots ALWAYS stay clipped (`overflow: hidden`) inside a sleek dark-chrome browser window card.
2. ZERO MISALIGNED FLOATING BOXES: NEVER draw any floating CSS highlight rectangle or scanner box on top of `{beat2_img}` or `l1_shot_2.jpg`! `l1_shot_2.jpg` ALREADY has the exact DOM paragraph highlighted pixel-accurately inside the image.
3. CONTINUOUS LIVING MOTION LAYER (ALWAYS ACTIVE EVERY FRAME):
   - Subtle animated perspective tech-grid floor + 14 floating luminous emerald micro-particles drifting smoothly (`translate3d` driven by `t`).
   - Punchy **0.30s cubic-ease-out Whip-Zoom + Slide-Up Transitions** (`easeOutCubic = 1 - Math.pow(1 - u, 3)`) on EVERY beat cut (`0.0s, {b1}s, {b2}s, {b3}s, {b4}s, {b5}s`): incoming hero scales smoothly `1.14 -> 1.00` + slides `translateY(65px -> 0)` + crisp 0.14s emerald flash-sweep accent!
   - **Staggered Masked Kinetic Headlines**: Split beat headlines into words/lines that slide up out of `overflow: hidden` masks staggered by `0.06s` per word on beat entry!
   - **Live 12-Bar Voice-Synced Audio Equalizer**: Crisp glowing emerald vertical bars (`y=1305px`) that actively bounce with organic harmonic heights whenever `t` is inside any spoken word (`t >= w.s && t <= w.e`) and settle gently to idle height during pauses!
4. 6 FAST KINETIC BEATS (fresh visual energy every ~3–4 seconds!):
   - **Beat 1 (0.00s – {b1}s) KINETIC CINEMATIC HOOK**: Full-bleed `l2_scene_1.jpg` with dynamic camera zoom-in (`1.02 -> 1.14`) + diagonal light sweep + huge bold kinetic word-stagger headline (`>=80px`) + glowing `{badge_text}` pill.
   - **Beat 2 ({b1}s – {b2}s) LIVE-SCROLLING 3D BROWSER PROOF**: Darkened parallax `l2_scene_1.jpg` + kinetic headline `{script_data['scene_titles'][0]}` + **3D-Tilted Dark-Chrome Browser Window** (`width: 920px; height: 550px; transform: perspective(1200px) rotateX(4deg) rotateY(-2.5deg)`) showing `{beat2_img}` (`width: 100%; height: auto;`) **ACTUALLY SCROLLING SMOOTHLY DOWNWARD** (`translateY(0px)` to `translateY(-420px)`) over the beat duration like a real 60fps screen recording!
   - **Beat 3 ({b2}s – {b3}s) COUNTING STAT + LIVE SVG SIGNAL GRAPH**: Full-bleed `l2_scene_2.jpg` with energetic diagonal Ken Burns pan + dark frosted-glass **3D Floating Stat Card** (`gentle float Math.sin(t*2.4)*6px`) showing big bold metric `{script_data['key_callout']['big_stat']}` (if numeric like `2027` or `100%`, **animate it counting up** over the first `0.9s` of Beat 3!), label `{script_data['key_callout']['label']}`, 1-line insight `{script_data['key_callout']['subtext']}`, and a **live animated SVG trend curve** (`stroke-dashoffset` drawing smoothly across with a glowing moving dot)!
   - **Beat 4 ({b3}s – {b4}s) 3D ZOOM INTO DOM-HIGHLIGHTED EXCERPT**: Darkened `l2_scene_2.jpg` + kinetic headline `{script_data['scene_titles'][1]}` + **3D-Tilted Browser Window** showing `l1_shot_2.jpg` (`object-fit: cover; object-position: center center;`) zooming smoothly (`1.00 -> 1.09`) into the ALREADY-HIGHLIGHTED emerald paragraph (NO floating CSS box overlay!) + clean pill `EXACT SOURCE EXCERPT · {source_domain}`.
   - **Beat 5 ({b4}s – {b5}s) 3-POINT KINETIC TAKEAWAY STACK**: High-contrast darkened `l2_scene_1.jpg` with dynamic zoom + 3 sleek glassmorphic takeaway cards (`{json.dumps(takeaways[:3], ensure_ascii=False)}`) popping in sequentially (`0.35s` apart with spring overshoot `scale(0.88 -> 1.02 -> 1.0)`) with glowing emerald checkmarks!
   - **Beat 6 ({b5}s – {duration}s) HIGH-ENERGY BRAND CTA**: Atmospheric darkened `l2_scene_2.jpg` + expanding emerald radial rings + rotating geometric prism SVG emblem + `@AGENTKYSTR` + kinetic headline `{script_data['scene_titles'][2]}` + pulsing neon `SAVE & FOLLOW` pill button.
5. HEADER & VIRAL POP CAPTIONS (Instagram Safe Zone x:[70,{width-70}], y:[210,{height-370}]):
   - Top editorial header at `y=215px`: `KYSTR / AI DISPATCH` + `{badge_text}` + `{source_domain}`.
   - Bottom kinetic **Viral Pop Captions** at `y=1350px–1495px`: Use the EXACT pre-segmented `CAPTION_CHUNKS` array provided above (DO NOT re-split words!). Render the active chunk (`t >= chunk.s && t < chunk.e`) inside a sleek dark pill (`max-width: 930px; font-size: 44px; font-weight: 800; line-height: 1.3;`). For the currently spoken word (`t >= w.s && t <= w.e`), make it **POP** with `background: #00F0B5; color: #05080F; border-radius: 10px; padding: 2px 12px; transform: scale(1.08); display: inline-block;`!
   - 6-segment glowing emerald progress bar cleanly at `y=1525px`.
6. PERFORMANCE & DETERMINISM:
   - Keep any CSS `filter: blur(...)` <= `6px` (for fast headless Chrome rendering).
   - NO CSS `@keyframes`, NO `requestAnimationFrame`, NO `Date.now()`. Expose `window.setTime(t)` for `t` in `[0.0, {duration}]` that deterministically drives ALL transitions, browser scrolling, counting stats, SVG strokes, particles, equalizer bars, and captions. Call `window.setTime(0)` on load.

Return ONLY complete raw HTML starting with `<!DOCTYPE html>` and ending with `</html>`."""

    html = call_gpt62(
        "Return ONLY valid raw HTML starting with <!DOCTYPE html> and ending with </html>.",
        prompt,
        model="gpt-6.2-sol",
    )
    html = re.sub(r"blur\(\d+px\)", "blur(6px)", html)
    out_html = work_dir / "l4_motion.html"
    out_html.write_text(html, encoding="utf-8")
    return out_html, beat_times


def produce_reel(
    mode: str,
    schedule_date: str,
    aspect: str = "9:16",
    force: bool = False,
    override_url: str | None = None,
    override_title: str | None = None,
    override_post_id: str | None = None,
    override_badge: str | None = None,
) -> Path | None:
    if schedule_date.lower() == "today":
        schedule_date = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    orient = "portrait" if aspect == "9:16" else "landscape"

    if mode == "ai-dispatch":
        csv_path = CORE_SCHEDULE
        pub_time = "18:00"
        if not force and not override_post_id and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled. Pass --force to override.", flush=True)
            return None
        if override_url and override_title:
            target_url = override_url
            title = override_title
            domain = urllib.parse.urlparse(target_url).netloc.replace("www.", "")
            badge = override_badge or "BREAKING AI"
        else:
            topics = fetch_trending_ai_topics(HISTORY_FILE, limit=3)
            if not topics:
                raise RuntimeError("No fresh trending AI topics found on Hacker News.")
            topic = topics[0]
            target_url = topic["url"]
            title = topic["title"]
            domain = topic["domain"]
            badge = f"HN #{topic['score']} PTS"
        post_id = override_post_id or next_post_id(csv_path, "P")
        rel_out = f"reels/{post_id.lower()}_ai_dispatch.mp4"
    elif mode == "evergreen-reel":
        csv_path = CORE_SCHEDULE
        pub_time = "09:00"
        if not force and not override_post_id and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled. Pass --force to override.", flush=True)
            return None
        if not override_url or not override_title:
            raise ValueError("evergreen-reel mode requires --url and --title.")
        target_url = override_url
        title = override_title
        domain = urllib.parse.urlparse(target_url).netloc.replace("www.", "")
        badge = override_badge or "AI PLAYBOOK"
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
        tool = GLOSSQUOTE_FEATURED_TOOLS[idx % len(GLOSSQUOTE_FEATURED_TOOLS)]
        target_url = override_url or tool["url"]
        title = override_title or tool["title"]
        badge = override_badge or "FREE BROWSER TOOL"
        domain = "glossquote.com"
        post_id = override_post_id or next_post_id(csv_path, "GQ")
        rel_out = f"reels/{post_id.lower()}_{tool['slug']}.mp4"

    work_dir = BASE_DIR / "studio" / "work" / post_id.lower()
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== [V2.1 Broadcast] Producing {post_id} ({mode}) for {schedule_date} {pub_time} EST | {title} ===", flush=True)

    # 1. L1: Capture crisp live webpage screenshots + grounded text (no full-screen text bleed!)
    l1 = capture_l1_browser_media(
        target_url, work_dir, record_video=False,
        viewport=(1280, 820), scroll_steps=(0, 620),
    )

    # 2. Script + 2 custom cinematic visual prompts + key stat callout + 3 takeaways via gpt-6.2-sol
    script_prompt = f"""Write a punchy 18-22s English Instagram Reel script & visual direction package for @agentkystr.
Topic: {title} ({target_url})
Grounded page facts:
{l1['extracted_text'][:2500]}

RULES:
- 48-62 English words total, sharp viral hook in first 3s, 100% factual from page text, zero fluff.
- If mode is glossquote-bonus, emphasize 100% local browser privacy (no file upload) and end with: "Try it free via the link in bio. Follow Agent Kystr."
- Otherwise, end with: "Save this and follow Agent Kystr for daily AI drops."

Return ONLY valid raw JSON with exact keys:
- "drama3_text": spoken script with subtle Fish Drama 3 cues ([punchy], [curious], [brief pause], [confident])
- "scene_titles": array of 3 crisp 3-5 word editorial headlines (for Beat 2, Beat 4, Beat 6)
- "key_callout": {{"big_stat": "2-4 char or short impact stat e.g. 2027 or 100% LOCAL", "label": "SHORT UPPERCASE LABEL", "subtext": "One crisp 8-12 word takeaway"}}
- "takeaways": array of 3 punchy 4-6 word takeaway bullets for Beat 5 checklist
- "image_prompt_1": cinematic photorealistic dark tech scene for Hook Beat 1 (no text/faces)
- "image_prompt_2": distinct second cinematic photorealistic dark tech scene for Concept Beat 3 (no text/faces)
- "caption": concise IG caption + 5 niche hashtags"""
    script_data = json.loads(call_gpt62("Return ONLY valid raw JSON.", script_prompt))
    (work_dir / "script_package.json").write_text(json.dumps(script_data, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. L2: Generate 2 distinct bespoke cinematic visuals via OpenAI `gpt-image-2.6-flare` (zero Seedance cost!)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    generate_l2_openai_image(script_data["image_prompt_1"], work_dir / "l2_scene_1.jpg", model=img_model, orientation=orient)
    generate_l2_openai_image(script_data["image_prompt_2"], work_dir / "l2_scene_2.jpg", model=img_model, orientation=orient)

    # 4. Voice (Fish Audio Drama 3) + Whisper exact millisecond word timestamps
    vo_mp3 = work_dir / "voiceover.mp3"
    synthesize_voiceover(script_data["drama3_text"], vo_mp3)
    words, duration = extract_word_timestamps(vo_mp3, work_dir / "whisper_ts.json")

    # 5. L4: Generate V3.0 High-Motion 6-Beat Kinetic HTML embedding all local visuals cleanly
    html_path, beat_times = build_broadcast_5beat_html(
        work_dir, title, target_url, domain, badge,
        script_data, words, duration, width=width, height=height,
    )

    # 6. Render deterministic 24fps MP4 + auto-ducked BGM + beat transition SFX + 5-point visual QA gate
    out_mp4 = BASE_DIR / "visuals" / rel_out
    render_composite_video(
        html_path, out_mp4, vo_mp3, duration,
        fps=24, width=width, height=height,
        bg_clips=None,
        beat_times=beat_times,
    )

    upsert_schedule_row(csv_path, {
        "post_id": post_id,
        "publish_date_est": schedule_date,
        "publish_time_est": pub_time,
        "format": "Reel",
        "media_files": rel_out,
        "caption": script_data["caption"],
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
    ap.add_argument("--url", default=None, help="Optional explicit source URL")
    ap.add_argument("--title", default=None, help="Optional explicit topic title")
    ap.add_argument("--post-id", default=None, help="Optional explicit post_id (e.g. P15)")
    ap.add_argument("--badge", default=None, help="Optional badge label (e.g. HN #929 PTS)")
    args = ap.parse_args()
    produce_reel(
        args.mode, args.schedule_date, args.aspect,
        force=args.force,
        override_url=args.url,
        override_title=args.title,
        override_post_id=args.post_id,
        override_badge=args.badge,
    )


if __name__ == "__main__":
    main()
