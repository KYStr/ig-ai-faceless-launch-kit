#!/usr/bin/env python3
"""
AgentKystr Studio — V3.1 Permanent Broadcast Production Factory
Zero Seedance / Zero SaaS — built for daily fresh AI dispatches AND high-volume evergreen stockpiling:
  - Editorial Director (`gpt-6.2-sol` + `studio/DIRECTOR_RULES.md`): 7-Beat Beat-Locked Storyboard JSON
  - L1 Retina Proof Capturer (`media_fetcher.py`): 2 distinct mobile-retina (2x) verbatim DOM highlight pairs
  - L2 Photorealistic Backdrops (`gpt-image-2.6-flare`): 2 distinct custom dark-tech editorial scenes
  - Voice & Exact Sync (`voice_engine.py`): Fish `drama-3` -> 0.00s silence trim -> 1.25x tempo ->
    script-to-Whisper alignment locking EVERY beat cut + Whoosh SFX to exact sentence starts + keyword-only captions
  - L4 Safe-Zone Stage (`stage_v31.py`): Deterministic Meta IG Safe Zone (Top 14%, Bottom 35%, Right 13% CLEAR),
    100% opaque Frame-0 cover, real marker-pen highlight sweep, strikethrough stat shift, max 3 layers/beat
  - Broadcast Mastering & QA (`compositor.py`): 30fps, 12Mbps H.264 High, bt709, de-banding grain,
    48kHz Stereo 2-pass -14 LUFS / -1 dBTP + automated QA gate + `cover.jpg` + `safezone_qa.jpg`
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
    capture_targeted_proof_pairs,
    extract_numbered_paragraphs,
    fetch_trending_ai_topics,
    generate_l2_openai_image,
)
from voice_engine import align_beats_and_captions, extract_word_timestamps, synthesize_voiceover
from stage_v31 import build_v31_stage_html
from compositor import render_composite_video

HISTORY_FILE = BASE_DIR / "studio" / "topic_history.json"
DIRECTOR_RULES_FILE = BASE_DIR / "studio" / "DIRECTOR_RULES.md"
CORE_SCHEDULE = BASE_DIR / "04_later_schedule_week1.csv"
BONUS_SCHEDULE = BASE_DIR / "glossquote_bonus_schedule.csv"

GLOSSQUOTE_FEATURED_TOOLS = [
    {
        "slug": "images-to-pdf",
        "title": "Images to PDF — 100% Local Browser Merger",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Stop uploading private receipts, IDs, or contracts to sketchy free PDF websites. GlossQuote combines JPEG/PNG into a clean PDF 100% locally in your browser with zero file uploads.",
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
        "pain_point": "Need dual-language subtitles for your videos without paid software? GlossQuote merges two SRT tracks cleanly right in your browser with zero uploads.",
    },
    {
        "slug": "quick-quote-builder",
        "title": "Quick Quote Builder — Clean Client Quotes in 60 Seconds",
        "url": "https://glossquote.com/en/index.html",
        "pain_point": "Stop rebuilding messy freelance quote spreadsheets. Enter items, quantities, and prices in GlossQuote and export a clean client quote instantly in your browser.",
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


def _validate_and_lock_storyboard(storyboard: dict, paragraphs: list[dict], mode: str) -> dict:
    """Hard-enforce non-negotiable V3.1 invariants in Python so LLMs can NEVER break them."""
    beats = storyboard.get("beats") or []
    if len(beats) < 5:
        raise RuntimeError(f"Storyboard returned only {len(beats)} beats (expected 7).")

    # 1. Enforce two DISTINCT paragraph indices for evidence_quote beats
    used_p_indices: set[int] = set()
    max_p = max(0, len(paragraphs) - 1)
    for b in beats:
        if b.get("visual_type") == "evidence_quote":
            p_idx = int(b.get("paragraph_index", 0))
            p_idx = max(0, min(p_idx, max_p))
            if p_idx in used_p_indices and len(paragraphs) > 1:
                for cand in range(len(paragraphs)):
                    if cand not in used_p_indices:
                        p_idx = cand
                        # Update highlight_phrase to a clean substring from the fallback paragraph
                        b["highlight_phrase"] = paragraphs[cand]["text"][:110]
                        break
            b["paragraph_index"] = p_idx
            used_p_indices.add(p_idx)

    # 2. Enforce spoken CTA on the final beat (NEVER silent/missing follow CTA!)
    last = beats[-1]
    last["visual_type"] = "brand_cta"
    spoken_cta = (last.get("spoken") or "").strip()
    if "kystr" not in spoken_cta.lower() or "follow" not in spoken_cta.lower():
        if mode == "glossquote-bonus":
            last["spoken"] = "[confident] Would you trust random sites with private files? Try it free via the link in bio and follow Agent Kystr."
        else:
            last["spoken"] = "[confident] Do you think the industry is ready? Follow Agent Kystr for daily 30-second AI briefings."
    if not last.get("cta_pill"):
        last["cta_pill"] = (
            "FREE TOOL IN BIO · FOLLOW @AGENTKYSTR"
            if mode == "glossquote-bonus"
            else "FOLLOW @AGENTKYSTR · DAILY AI BRIEFINGS"
        )
    return storyboard


def generate_v31_storyboard(
    title: str,
    target_url: str,
    domain: str,
    mode: str,
    paragraphs: list[dict],
    extracted_text: str,
    extra_context: str = "",
) -> dict:
    """Call `gpt-6.2-sol` constrained by `studio/DIRECTOR_RULES.md` to build a 7-Beat Beat-Locked Storyboard."""
    rules_md = DIRECTOR_RULES_FILE.read_text(encoding="utf-8") if DIRECTOR_RULES_FILE.exists() else ""
    numbered_block = "\n".join(f"[P{p['index']}] {p['text']}" for p in paragraphs[:16])

    system_msg = (
        "You are the Executive Broadcast Director for @agentkystr. "
        "Follow EVERY rule in this rulebook strictly and return ONLY valid raw JSON.\n\n"
        + rules_md
    )

    cta_instruction = (
        'Beat 7 spoken MUST ask a relatable privacy/workflow question AND say "Try it free via the link in bio and follow Agent Kystr."'
        if mode == "glossquote-bonus"
        else 'Beat 7 spoken MUST ask a sharp discussion question AND end with "Follow Agent Kystr for daily 30-second AI briefings."'
    )

    user_msg = f"""Create a 7-Beat Beat-Locked Instagram Reel Storyboard JSON (target 22-26s total at 1.25x speed; 75-92 total spoken words across all 7 beats).

TOPIC: {title}
SOURCE URL: {target_url} (Domain: {domain})
MODE: {mode}
{f"EXTRA PRODUCT CONTEXT: {extra_context}" if extra_context else ""}

NUMBERED LIVE WEBPAGE PARAGRAPHS (use ONLY factual details from these; cite exact paragraph_index & verbatim highlight_phrase for Beat 2 & Beat 4):
{numbered_block if numbered_block else extracted_text[:3000]}

EXACT 7-BEAT STRUCTURE REQUIRED:
- Beat 1 (`visual_type`: "hook_fullbleed"): Curiosity/tension hook! Start with stakes/surprise, NOT a press-release title.
- Beat 2 (`visual_type`: "evidence_quote"): Proof #1 from `paragraph_index` A + verbatim `highlight_phrase` (5-15 exact words from [P_A]) matching Beat 2's `spoken` sentence!
- Beat 3 (`visual_type`: "kinetic_twist"): Full-bleed bold typographic twist/clarification (e.g., "ALWAYS IN THE MATH" / "NOT NEW" or key technical reveal) with `tag_left` -> `tag_right`.
- Beat 4 (`visual_type`: "evidence_quote"): Proof #2 from a DIFFERENT `paragraph_index` B (B != A!) + verbatim `highlight_phrase` (5-15 exact words from [P_B]) matching Beat 4's `spoken` sentence!
- Beat 5 (`visual_type`: "stat_shift"): Concrete Before -> After strikethrough shift (`before_label` -> `after_value`, e.g. "Several years" -> "H1 2027" or "Cloud Upload" -> "100% Local") + 1 crisp `subtext` line matching Beat 5's `spoken` sentence!
- Beat 6 (`visual_type`: "why_it_matters"): Urgent real-world stakes answering "Why should I care?" (e.g., "STORE NOW. DECRYPT LATER." or data-leak risk). NEVER a redundant recap!
- Beat 7 (`visual_type`: "brand_cta"): {cta_instruction}

RETURN ONLY VALID RAW JSON WITH THIS EXACT SCHEMA:
{{
  "beats": [
    {{
      "visual_type": "hook_fullbleed",
      "kicker": "2-3 WORD UPPERCASE KICKER (NO HN SCORES!)",
      "headline": "3-6 punchy words (no orphan preposition!)",
      "accent_word": "1-2 words inside headline to highlight emerald",
      "spoken": "[punchy] 10-14 word curiosity hook sentence with exact punctuation & hyphens."
    }},
    {{
      "visual_type": "evidence_quote",
      "headline": "3-5 crisp words matching spoken sentence",
      "accent_word": "1-2 accent words",
      "paragraph_index": 0,
      "highlight_phrase": "exact 6-14 word verbatim substring from that paragraph",
      "spoken": "10-14 word sentence directly backed by that exact quote."
    }},
    {{
      "visual_type": "kinetic_twist",
      "headline": "3-5 punchy twist words",
      "accent_word": "1-2 accent words",
      "tag_left": "2-3 WORD LEFT STATE",
      "tag_right": "2-3 WORD RIGHT STATE",
      "spoken": "[brief pause] 10-14 word clarification/twist sentence."
    }},
    {{
      "visual_type": "evidence_quote",
      "headline": "3-5 crisp words matching Beat 4 spoken sentence",
      "accent_word": "1-2 accent words",
      "paragraph_index": 2,
      "highlight_phrase": "exact 6-14 word verbatim substring from DIFFERENT paragraph",
      "spoken": "10-14 word sentence directly backed by this second quote."
    }},
    {{
      "visual_type": "stat_shift",
      "headline": "3-4 crisp words e.g. Migration Moved Up",
      "accent_word": "Moved Up",
      "before_label": "short old baseline e.g. Several years",
      "after_value": "short bold target e.g. H1 2027",
      "subtext": "One crisp 7-11 word explanation",
      "spoken": "10-14 word sentence explicitly stating the exact before -> after shift!"
    }},
    {{
      "visual_type": "why_it_matters",
      "kicker": "WHY IT MATTERS",
      "headline": "3-5 urgent impact words e.g. Store Now. Decrypt Later.",
      "accent_word": "Decrypt Later.",
      "subtext": "One crisp 7-11 word real-world stakes line",
      "spoken": "[curious] 10-14 word sentence explaining the urgent real-world consequence."
    }},
    {{
      "visual_type": "brand_cta",
      "question": "Short 4-6 word comment question e.g. Is 2027 fast enough?",
      "cta_pill": "FOLLOW @AGENTKYSTR · DAILY AI BRIEFINGS",
      "spoken": "[confident] 11-15 word question + follow Agent Kystr CTA."
    }}
  ],
  "highlight_keywords": ["14-18 high-impact nouns/numbers/verbs/proper-nouns from spoken lines — ZERO stopwords like the/of/and/to"],
  "image_prompt_1": "Photorealistic dramatic high-contrast dark tech editorial visual for Beat 1 Hook (crisp lit focal subject, no text/faces)",
  "image_prompt_2": "Distinct second photorealistic dark tech editorial visual for mid-story beats (different color lighting & subject, no text/faces)",
  "caption": "Line 1 = scroll-stopping 2nd hook\\n\\nConcise 2-sentence summary with natural SEO keywords + Source: {domain}\\n\\nQuestion inviting comments\\n\\n4-5 clean niche hashtags"
}}"""

    raw = call_gpt62(system_msg, user_msg, model="gpt-6.2-sol")
    storyboard = json.loads(raw)
    return _validate_and_lock_storyboard(storyboard, paragraphs, mode)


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
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled. Pass --force to override.", flush=True)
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
            print(f"[Skip] Core {schedule_date} {pub_time} EST slot already scheduled. Pass --force to override.", flush=True)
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
        tool = GLOSSQUOTE_FEATURED_TOOLS[idx % len(GLOSSQUOTE_FEATURED_TOOLS)]
        target_url = override_url or tool["url"]
        title = override_title or tool["title"]
        extra_context = tool["pain_point"]
        domain = "glossquote.com"
        post_id = override_post_id or next_post_id(csv_path, "GQ")
        rel_out = f"reels/{post_id.lower()}_{tool['slug']}.mp4"

    work_dir = BASE_DIR / "studio" / "work" / post_id.lower()
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== [V3.1 Broadcast] Producing {post_id} ({mode}) for {schedule_date} {pub_time} EST | {title} ===", flush=True)

    # 1. L1 Discovery: Extract numbered live webpage paragraphs FIRST
    page_info = extract_numbered_paragraphs(target_url)
    paragraphs = page_info["paragraphs"]
    extracted_text = page_info["extracted_text"]
    print(f"[L1] Extracted {len(paragraphs)} live paragraphs from {domain}", flush=True)

    # 2. Director (`gpt-6.2-sol` + DIRECTOR_RULES.md): Generate 7-Beat Beat-Locked Storyboard JSON
    storyboard = generate_v31_storyboard(
        title, target_url, domain, mode, paragraphs, extracted_text, extra_context=extra_context,
    )
    (work_dir / "storyboard_v31.json").write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. L1 Targeted Retina Proofs: Capture 2 DISTINCT mobile-retina (raw, highlighted) DOM pairs!
    proof_targets = []
    p_num = 0
    for b in storyboard["beats"]:
        if b.get("visual_type") == "evidence_quote":
            p_num += 1
            proof_targets.append({
                "prefix": f"l1_proof_{p_num}",
                "paragraph_index": b.get("paragraph_index", p_num - 1),
                "highlight_phrase": b.get("highlight_phrase", ""),
            })
    if proof_targets:
        proof_res = capture_targeted_proof_pairs(target_url, work_dir, proof_targets)
        for pr in proof_res:
            print(f"[L1 Proof] {pr['prefix']} matched -> {pr['matched_text'][:90]}...", flush=True)

    # 4. L2 Photorealistic Backdrops via `gpt-image-2.6-flare` (reusable with --reuse-images to save quota!)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    bg1_path = work_dir / "l2_scene_1.jpg"
    bg2_path = work_dir / "l2_scene_2.jpg"
    if not (reuse_images and bg1_path.exists()):
        generate_l2_openai_image(storyboard["image_prompt_1"], bg1_path, model=img_model, orientation=orient)
    if not (reuse_images and bg2_path.exists()):
        generate_l2_openai_image(storyboard["image_prompt_2"], bg2_path, model=img_model, orientation=orient)

    # 5. Voiceover (Fish Drama 3 -> 0.00s silence trim -> 1.25x tempo @ 48kHz) + Exact Beat-Locked Alignment
    full_drama3_script = " ".join(b["spoken"].strip() for b in storyboard["beats"])
    vo_mp3 = work_dir / "voiceover_v31.mp3"
    vo_meta = synthesize_voiceover(full_drama3_script, vo_mp3)
    print(f"[Voice] {vo_meta}", flush=True)

    whisper_json = work_dir / "whisper_v31.json"
    extract_word_timestamps(vo_mp3, whisper_json)
    alignment = align_beats_and_captions(
        storyboard["beats"],
        whisper_json,
        keywords=storyboard.get("highlight_keywords", []),
    )
    (work_dir / "alignment_v31.json").write_text(json.dumps(alignment, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Sync] Exact Beat Starts: {alignment['beat_starts']} | Duration: {alignment['duration']}s | Chunks: {len(alignment['caption_chunks'])}", flush=True)

    # 6. L4 Deterministic Safe-Zone-Locked Broadcast Stage HTML (`stage_v31.py`)
    html_path = build_v31_stage_html(
        work_dir, storyboard, alignment, source_domain=domain, width=width, height=height,
    )

    # 7. Broadcast Render (30fps, 12Mbps, bt709, 48kHz Stereo -14 LUFS / -1 dBTP) + Automated QA Gate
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
    ap.add_argument("--reuse-images", action="store_true", help="Reuse existing l2_scene_*.jpg in work_dir to save API quota")
    ap.add_argument("--url", default=None, help="Optional explicit source URL")
    ap.add_argument("--title", default=None, help="Optional explicit topic title")
    ap.add_argument("--post-id", default=None, help="Optional explicit post_id (e.g. P15)")
    ap.add_argument("--badge", default=None, help="Optional legacy badge arg (ignored in V3.1)")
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
