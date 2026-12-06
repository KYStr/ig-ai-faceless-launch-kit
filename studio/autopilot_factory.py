#!/usr/bin/env python3
"""
AgentKystr Studio — Modular Automated Production Factory (v2)
Supports both:
  1. Core AI Track (`--mode ai-dispatch`): Real-world trending AI news (L1+L2+L3+L4 + Fish Drama 3 + BGM)
  2. GlossQuote Bonus Track (`--mode glossquote-bonus`): Isolated `glossquote.com` live tool demo (never touches core schedule!)
  3. High-Spec / Long-Form Ready (`--aspect 9:16` or `16:9`, L1–L5 toggleable via env vars)

Usage:
  python3 studio/autopilot_factory.py --mode ai-dispatch --schedule-date 2026-12-10
  python3 studio/autopilot_factory.py --mode glossquote-bonus --schedule-date 2026-12-11
"""

import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from media_fetcher import (
    capture_l1_browser_media,
    fetch_l2_pexels_broll,
    fetch_l5_ai_video_hook,
    fetch_trending_ai_topics,
    generate_l2_openai_image_clip,
)
from voice_engine import extract_word_timestamps, synthesize_voiceover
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
        "pexels_query": "person working on laptop dark office",
    },
    {
        "slug": "table-reconciliation",
        "title": "CSV Table Reconciliation — Find Row Differences Instantly",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Comparing two huge spreadsheets by eye wastes hours. GlossQuote matches rows by key locally in your browser to flag missing, new, and changed entries in seconds.",
        "pexels_query": "data analytics screen dark minimal",
    },
    {
        "slug": "merge-bilingual-subtitles",
        "title": "Merge Bilingual Subtitles — Combine Two SRT Tracks",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Need dual-language subtitles for your videos without paid software? GlossQuote merges two SRT tracks cleanly right in your browser.",
        "pexels_query": "video editing timeline monitor dark",
    },
    {
        "slug": "quick-quote-builder",
        "title": "Quick Quote Builder — Clean Client Quotes in 60 Seconds",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Stop rebuilding messy freelance quote spreadsheets. Enter items, quantities, and prices in GlossQuote and export a clean quote instantly.",
        "pexels_query": "freelancer desk minimal aesthetic",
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


def next_post_id(csv_path: Path, prefix: str) -> str:
    max_n = 0
    if csv_path.exists():
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                m = re.match(rf"^{re.escape(prefix)}(\d+)$", row["post_id"].strip())
                if m:
                    max_n = max(max_n, int(m.group(1)))
    return f"{prefix}{max_n + 1:02d}"


def append_schedule_row(csv_path: Path, row: dict) -> None:
    fields = [
        "post_id", "publish_date_est", "publish_time_est", "format",
        "media_files", "caption", "first_comment_hashtags",
        "manychat_keyword", "cta_goal", "status",
    ]
    exists = csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            w.writeheader()
        w.writerow(row)


def record_used_url(url: str) -> None:
    data = {"used_urls": []}
    if HISTORY_FILE.exists():
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    if url not in data["used_urls"]:
        data["used_urls"].append(url)
    HISTORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def build_l4_overlay_html(
    work_dir: Path,
    topic_title: str,
    source_domain: str,
    badge_text: str,
    scene_titles: list[str],
    words: list[dict],
    duration: float,
    has_bg_video: bool,
    width: int,
    height: int,
) -> Path:
    """Use gpt-6.2-sol to generate L4 editorial motion HTML (transparent overlay if real video exists, or full-canvas with L1 screenshots)."""
    bg_instruction = (
        "CRITICAL: `html, body` MUST have `background: transparent !important;` because a real-world MP4 video track (Playwright live browser capture + Pexels B-Roll) plays directly behind this transparent overlay! Use dark frosted glass panels (`rgba(7,9,14,0.78)`) for headers, titles, and captions so text pops cleanly over moving real footage."
        if has_bg_video
        else "Embed `l1_shot_1.jpg`, `l1_shot_2.jpg`, `l1_shot_3.jpg` inside a sleek dark browser frame with smooth Ken Burns zoom/pan on an obsidian `#07090E` editorial canvas (keep CSS blur <= 10px for fast rendering)."
    )

    prompt = f"""Build a {duration}s motion-graphics HTML composition ({width}x{height}) for @agentkystr.

TOPIC: {topic_title}
SOURCE BADGE: {badge_text} | {source_domain}
SCENE HEADLINES: {json.dumps(scene_titles, ensure_ascii=False)}
EXACT WHISPER WORD TIMESTAMPS (duration={duration}s):
{json.dumps(words, ensure_ascii=False)}

RENDER MODE:
{bg_instruction}

LAYOUT & STYLE (`KYSTR / AI DISPATCH` magazine aesthetic):
- Safe zone for 9:16 IG Reels: keep key text inside x:[70,{width-70}], y:[220,{height-380}].
- Top header: `KYSTR / AI DISPATCH` + emerald pill `{badge_text}` + `{source_domain}`.
- 3 crisp animated section headlines rotating across the timeline + 5-segment emerald progress bar.
- Bottom kinetic captions (4-5 words per chunk, >=44px bold white, highlighting exact active word `t >= w.s && t <= w.e` in glowing emerald `#00F0B5`).
- End CTA (last 2.8s): `@agentkystr` + `SAVE & FOLLOW`.
- Deterministic contract: NO CSS `@keyframes` or `Date.now()`. Expose `window.setTime(t)` for `t` in `[0.0, {duration}]` and call `window.setTime(0)` on load.

Return ONLY raw HTML starting with `<!DOCTYPE html>` and ending with `</html>`."""

    html = call_gpt62(
        "Return ONLY valid raw HTML starting with <!DOCTYPE html> and ending with </html>.",
        prompt,
        model="gpt-6.2-sol",
    )
    # Guard against heavy software blur slowdowns
    html = re.sub(r"blur\(\d+px\)", "blur(8px)", html)
    out_html = work_dir / "l4_motion.html"
    out_html.write_text(html, encoding="utf-8")
    return out_html


def has_existing_slot(csv_path: Path, schedule_date: str, pub_time: str) -> bool:
    if not csv_path.exists():
        return False
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["publish_date_est"].strip() == schedule_date and row["publish_time_est"].strip() == pub_time:
                return True
    return False


def produce_reel(
    mode: str,
    schedule_date: str,
    aspect: str = "9:16",
    force: bool = False,
) -> None:
    from datetime import datetime
    from zoneinfo import ZoneInfo

    if schedule_date.lower() == "today":
        schedule_date = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)

    if mode == "ai-dispatch":
        csv_path = CORE_SCHEDULE
        pub_time = "18:00"
        if not force and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled. Pass --force to override.", flush=True)
            return
        topics = fetch_trending_ai_topics(HISTORY_FILE, limit=3)
        if not topics:
            raise RuntimeError("No fresh trending AI topics found on Hacker News.")
        topic = topics[0]
        target_url = topic["url"]
        title = topic["title"]
        badge = f"HN #{topic['score']} PTS"
        domain = topic["domain"]
        post_id = next_post_id(csv_path, "P")
        rel_out = f"reels/{post_id.lower()}_ai_dispatch.mp4"
    else:
        csv_path = BONUS_SCHEDULE
        pub_time = "12:30"
        if not force and has_existing_slot(csv_path, schedule_date, pub_time):
            print(f"[Skip] GlossQuote bonus {schedule_date} {pub_time} EST slot already scheduled.", flush=True)
            return
        idx = 0
        if BONUS_SCHEDULE.exists():
            with open(BONUS_SCHEDULE, newline="", encoding="utf-8") as f:
                idx = len(list(csv.DictReader(f)))
        tool = GLOSSQUOTE_FEATURED_TOOLS[idx % len(GLOSSQUOTE_FEATURED_TOOLS)]
        target_url = tool["url"]
        title = tool["title"]
        badge = "FREE BROWSER TOOL"
        domain = "glossquote.com"
        post_id = next_post_id(csv_path, "GQ")
        rel_out = f"reels/{post_id.lower()}_{tool['slug']}.mp4"

    work_dir = BASE_DIR / "studio" / "work" / post_id.lower()
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== Producing {post_id} ({mode}) for {schedule_date} {pub_time} EST | {title} ===", flush=True)

    # L1: Live browser video recording + screenshots + real text
    l1 = capture_l1_browser_media(target_url, work_dir, record_video=True)

    # Script generation via gpt-6.2-sol
    script_prompt = f"""Write a punchy 16-20s English Instagram Reel script for @agentkystr.
Topic: {title} ({target_url})
Grounded facts: {l1['extracted_text'][:2200]}
Rules:
- 45-58 English words total, sharp viral hook in first 3s, zero fluff.
- If mode is glossquote-bonus, highlight that it runs 100% locally in the browser with no file upload, and end with: "Try it free via the link in bio. Follow Agent Kystr."
- If mode is ai-dispatch, end with: "Save this and follow Agent Kystr for daily AI drops."
Return ONLY raw JSON with keys:
- "drama3_text": script with subtle Fish Drama 3 cues ([punchy], [curious], [confident])
- "scene_titles": 3 short headlines (3-5 words each)
- "pexels_query": 3-word English search query for dark tech real-world B-roll
- "caption": short IG caption + 5 niche hashtags"""
    script_data = json.loads(call_gpt62("Return ONLY valid raw JSON.", script_prompt))

    # L2: Pexels B-Roll or automatic OpenAI gpt-image-2.6-flare Ken Burns MP4
    bg_clips: list[Path] = []
    if l1.get("video_mp4"):
        bg_clips.append(Path(l1["video_mp4"]))
    l2_query = script_data.get("pexels_query", "technology workspace dark")
    l2_orient = "portrait" if aspect == "9:16" else "landscape"
    l2_clip = fetch_l2_pexels_broll(l2_query, work_dir / "l2_pexels.mp4", orientation=l2_orient)
    if not l2_clip:
        l2_clip = generate_l2_openai_image_clip(
            l2_query,
            work_dir / "l2_image26.mp4",
            model=os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare"),
            orientation=l2_orient,
        )
    if l2_clip:
        bg_clips.insert(0, l2_clip)

    # L5: Optional flagship AI video hook
    l5_clip = fetch_l5_ai_video_hook(title, work_dir / "l5_ai_clip.mp4")
    if l5_clip:
        bg_clips.append(l5_clip)

    # Voice (Fish Audio Drama 3) + Millisecond Whisper timestamps
    vo_mp3 = work_dir / "voiceover.mp3"
    synthesize_voiceover(script_data["drama3_text"], vo_mp3)
    words, duration = extract_word_timestamps(vo_mp3, work_dir / "whisper_ts.json")

    # L4: HTML Motion Graphics (transparent overlay over L1/L2 video, or full-canvas with L1 screenshots)
    use_video_bg = len(bg_clips) > 0 and os.environ.get("USE_VIDEO_BG_COMPOSITE", "true").lower() == "true"
    html_path = build_l4_overlay_html(
        work_dir, title, domain, badge, script_data["scene_titles"],
        words, duration, has_bg_video=use_video_bg, width=width, height=height,
    )

    out_mp4 = BASE_DIR / "visuals" / rel_out
    render_composite_video(
        html_path, out_mp4, vo_mp3, duration,
        fps=24, width=width, height=height,
        bg_clips=bg_clips if use_video_bg else None,
    )

    append_schedule_row(csv_path, {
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["ai-dispatch", "glossquote-bonus"], required=True)
    ap.add_argument("--schedule-date", default="today", help="YYYY-MM-DD (EST) or 'today'")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    ap.add_argument("--force", action="store_true", help="Produce even if slot already exists")
    args = ap.parse_args()
    produce_reel(args.mode, args.schedule_date, args.aspect, force=args.force)


if __name__ == "__main__":
    main()
