#!/usr/bin/env python3
"""
AgentKystr Studio — Option 1 (`gpt-6.3-astra` OpenAI Batch API 50% OFF) Mass-Production Factory

Produces 160 evergreen high-craft assets across 3 channels at 50% LLM discount:
  - 30x @securepatterns Line 2 (REL_ADV_001..030): Relationship Advice & Dialogue Repair Reels (Naomi + Male s3-pro)
  - 30x @securepatterns Line 3 (REL_STY_001..030): Late-Night Pure Storytelling Reels (a66157c8 solo storyteller s3-pro)
  - 40x @biomechlab     Line 2 (HLT_BIO_001..040): Biomechanics Anatomy Reels (onyx @ 1.06x)
  - 20x @capitalmemo    Line 1 (FIN_PPT_001..020): V3 Private Bank Action Memo 7-Slide Carousels
  - 20x @biomechlab     Line 1 (HLT_PPT_001..020): @pheasyque Anatomy 5-Slide Carousels
  - 20x @securepatterns Line 1 (REL_PPT_001..020): @the.holistic.psychologist 5-Slide Carousels

Resumable 4-Phase Cloud Architecture (Zero Sleep, Zero Duplicate Work):
  1. `submit-phase1` : Uploads 160-request JSONL (100 Reel Storyboards + 60 PPT Carousels) to OpenAI Batch API (50% OFF).
  2. `advance`       : Idempotent GitHub Actions cron entrypoint:
       - Phase 1 complete -> Downloads 160 specs -> Renders all 60 PPT Carousels -> Uploads PPT zips to `astra-stockpile-v1`.
       - Phase 2 media    -> Generates 200 images + 100 voiceovers + 100 Whisper alignments (4 threads, checkpointed to `astra-stockpile-v1`).
       - Phase 2 Batch #2 -> Submits 100 bespoke `gpt-6.3-astra` Stage HTML/SVG/JS requests to OpenAI Batch API (50% OFF).
       - Phase 2 complete -> Assembles all 100 `l4_stage_v40.html`, smoke-tests (+ 1 targeted repair if needed), uploads 100 render `.zip` bundles to `astra-render-queue`, and automatically triggers `astra_render_farm.yml` (10 parallel cloud workers)!
"""

import argparse
import concurrent.futures
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_llm_with_usage, smoke_test_v40_stage
from media_fetcher import generate_l2_openai_image
from shell_v40 import assemble_v40_shell_html
from voice_engine import (
    RELATIONSHIP_FISH_VOICE_ID,
    RELATIONSHIP_MALE_FISH_VOICE_ID,
    RELATIONSHIP_STORY_FISH_VOICE_ID,
    align_beats_and_captions,
    extract_word_timestamps,
    synthesize_voiceover,
)
import finance_memo_producer as fin_mod
import health_pheasyque_producer as hlt_mod
import relationship_psych_producer as rel_mod

CATALOG_FILE = BASE_DIR / "studio" / "batch_topics_160.json"
STATE_FILE = BASE_DIR / "studio" / "batch_astra_state.json"
FACTS_FILE = BASE_DIR / "studio" / "finance_facts.json"
WORK_ROOT = BASE_DIR / "studio" / "batch_astra_work"

STOCKPILE_RELEASE = "astra-stockpile-v1"
QUEUE_RELEASE = "astra-render-queue"
MP4_RELEASE = "astra-rendered-mp4s"

BATCH_MODEL = "gpt-6.3-astra"
# Batch API is 50% off standard pricing ($8/$40 -> $4/$20 per 1M tokens)
BATCH_IN_PER_M = 4.00
BATCH_OUT_PER_M = 20.00


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_catalog() -> list[dict]:
    return json.loads(CATALOG_FILE.read_text(encoding="utf-8"))["items"]


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {
        "stage": "idle",
        "model": BATCH_MODEL,
        "phase1_batch_id": None,
        "phase1_status": None,
        "phase1_cost_usd": 0.0,
        "ppts_done_ids": [],
        "ppt_zips_uploaded": False,
        "phase2_assets_done_ids": [],
        "phase2_batch_id": None,
        "phase2_status": None,
        "phase2_cost_usd": 0.0,
        "queued_render_ids": [],
        "render_farm_dispatched": False,
        "updated_at": now_iso(),
    }


def save_state(state: dict) -> None:
    state["updated_at"] = now_iso()
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# OpenAI Batch API Helpers
# ---------------------------------------------------------------------------

def _oa_headers(content_type: str | None = "application/json") -> dict:
    h = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY'].strip()}"}
    if content_type:
        h["Content-Type"] = content_type
    return h


def openai_upload_batch_jsonl(jsonl_text: str, filename: str) -> str:
    boundary = f"----AstraBatch{int(time.time())}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="purpose"\r\n\r\n'
        f"batch\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: application/jsonl\r\n\r\n"
        f"{jsonl_text}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/files",
        data=body,
        headers=_oa_headers(f"multipart/form-data; boundary={boundary}"),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["id"]


def openai_create_batch(input_file_id: str, metadata: dict) -> dict:
    payload = {
        "input_file_id": input_file_id,
        "endpoint": "/v1/chat/completions",
        "completion_window": "24h",
        "metadata": metadata,
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/batches",
        data=json.dumps(payload).encode("utf-8"),
        headers=_oa_headers(),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def openai_get_batch(batch_id: str) -> dict:
    req = urllib.request.Request(
        f"https://api.openai.com/v1/batches/{batch_id}",
        headers=_oa_headers(None),
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def openai_download_file(file_id: str) -> str:
    req = urllib.request.Request(
        f"https://api.openai.com/v1/files/{file_id}/content",
        headers=_oa_headers(None),
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return resp.read().decode("utf-8")


def parse_batch_output_jsonl(raw_jsonl: str) -> tuple[dict[str, dict], float, list[str]]:
    """Parse OpenAI Batch output JSONL -> (results_by_custom_id, total_batch_usd, errors)."""
    results: dict[str, dict] = {}
    errors: list[str] = []
    total_usd = 0.0
    for line in raw_jsonl.splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        cid = row.get("custom_id", "unknown")
        if row.get("error"):
            errors.append(f"{cid}: {row['error']}")
            continue
        resp = row.get("response") or {}
        if resp.get("status_code") != 200:
            errors.append(f"{cid}: HTTP {resp.get('status_code')}")
            continue
        body = resp["body"]
        usage = body.get("usage") or {}
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))
        total_usd += (in_tok * BATCH_IN_PER_M + out_tok * BATCH_OUT_PER_M) / 1e6
        content = body["choices"][0]["message"]["content"]
        try:
            m = re.search(r"\{.*\}", content, re.DOTALL)
            parsed = json.loads(m.group(0) if m else content)
            results[cid] = parsed
        except Exception as exc:
            errors.append(f"{cid}: JSON parse failed ({exc})")
    return results, round(total_usd, 4), errors


# ---------------------------------------------------------------------------
# GitHub Releases Helpers (Persistent Cross-Run Cloud Storage)
# ---------------------------------------------------------------------------

def _gh_repo() -> str:
    return os.environ.get("GITHUB_REPOSITORY", "KYStr/ig-ai-faceless-launch-kit")


def gh_ensure_release(tag: str, title: str, notes: str) -> None:
    repo = _gh_repo()
    chk = subprocess.run(["gh", "release", "view", tag, "--repo", repo], capture_output=True)
    if chk.returncode != 0:
        subprocess.run(
            ["gh", "release", "create", tag, "--repo", repo, "--title", title, "--notes", notes],
            check=True,
        )


def gh_upload_asset(tag: str, file_path: Path) -> None:
    subprocess.run(
        ["gh", "release", "upload", tag, "--repo", _gh_repo(), "--clobber", str(file_path)],
        check=True,
    )


def gh_download_asset(tag: str, pattern: str, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["gh", "release", "download", tag, "--repo", _gh_repo(), "-p", pattern, "-D", str(dest_dir), "--clobber"],
        check=True,
    )
    return dest_dir / pattern


def gh_list_assets(tag: str) -> set[str]:
    chk = subprocess.run(
        ["gh", "release", "view", tag, "--repo", _gh_repo(), "--json", "assets"],
        capture_output=True, text=True,
    )
    if chk.returncode != 0:
        return set()
    return {a["name"] for a in json.loads(chk.stdout).get("assets", [])}


# ---------------------------------------------------------------------------
# Phase 1 Prompt Builders (100 Reel Storyboards + 60 PPT Carousels)
# ---------------------------------------------------------------------------

def build_phase1_request(item: dict, facts: dict) -> dict:
    pl = item["pipeline"]
    topic = item["topic"]
    brand = item["brand"]

    if pl == "rel_advice":
        sys_msg = "You are an A24-caliber Relationship Storyteller & Attachment Psychology Director. Return ONLY valid JSON."
        user_msg = f"""Craft a gripping 55–70 second vertical Instagram Reel storyboard (6 beats, ~140–170 spoken words total excluding speaker/bracket tags) for {brand}.

TOPIC: {topic}

LINE 2 FORMAT — MULTI-SPEAKER DIALOGUE & REPAIR:
- `<|speaker:0|>` = Naomi (warm female narrator, grounded life mentor, and female partner).
- `<|speaker:1|>` = Deep, calm male partner voice.
- Start EVERY beat's `spoken` text with `<|speaker:0|>` or `<|speaker:1|>` (switch tags whenever the speaker changes).
- Arc (6 beats):
  1. Vivid late-night relatable hook scene (`<|speaker:0|>`).
  2. Raw 2-line realistic couple conflict exchange (`<|speaker:0|>` and `<|speaker:1|>`).
  3. Naomi mentor freeze-frame naming what BOTH nervous systems are actually protecting (`<|speaker:0|>`).
  4. Soft, compassionate empathy beat (`<|speaker:0|>` using `[Quiet, low, softly voiced, a little breathy, not whispering]`).
  5. Concrete secure repair dialogue replay both partners can actually say word-for-word (`<|speaker:0|>` + `<|speaker:1|>`).
  6. Grounded closing takeaway mentioning `{brand}` naturally (e.g., "Follow Secure Patterns").
- PRONUNCIATION SAFETY: Never write standalone ambiguous homographs like `"Read, two hours ago"` (write `"Left on read, two hours ago"`).
- Keep English deeply natural, compassionate, zero blame, zero clichés, zero exclamation marks.
- Use Fish Audio S3 Pro `[bracket]` delivery cues cleanly across beats (blending warm grounded mentor tone with occasional quiet intimacy).
- `image_prompt_1` & `image_prompt_2`: Painterly/cinematic vertical warm-evening interiors with clean negative space, ZERO text, ZERO letters, ZERO speech bubbles.

RETURN STRICT JSON ONLY:
{{
  "theme": {{"accent_hex": "#E8B88A", "accent2_hex": "#7AB394", "mood": "Warm evening reflection"}},
  "image_prompt_1": "...",
  "image_prompt_2": "...",
  "highlight_keywords": ["8-10 emotionally resonant single words from the script"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_6", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Resonant US English IG Reel caption (90-140 words) extending the insight with 1-2 copy-paste scripts, NOT repeating the script word-for-word, ending with a save/share CTA, a 1-line psychoeducational disclaimer ('Educational relationship psychology content — not a substitute for licensed therapy.'), and 5 niche hashtags."
}}"""

    elif pl == "rel_story":
        sys_msg = "You are an A24 / Modern Love-caliber Literary Storyteller & Creative Director. Return ONLY valid JSON."
        user_msg = f"""Craft an unforgettable 45–60 second vertical Instagram Reel micro-story storyboard (6 beats, ~125–155 spoken words total excluding bracket tags) for {brand}.

TOPIC / SEED: {topic}

LINE 3 FORMAT — PURE CINEMATIC STORYTELLING (NOT AN ADVICE LISTICLE!):
- Tell ONE specific, quiet, emotionally piercing real-life human micro-story from start to finish.
- NO therapy buzzwords ("anxious-avoidant", "attachment style", "gaslighting"), NO bullet-point advice, NO lecturing!
- Let emotional truth emerge from small, concrete sensory details (an apple left off a grocery list, a porch light, a quiet drive, a coat left on a chair).
- `<|speaker:0|>` = Naomi (intimate storyteller, dynamically blending `[Quiet, low, softly voiced, a little breathy, not whispering]` during tender memories and `[warm, steady, grounded, resonant]` during realization).
- `<|speaker:1|>` = Optional brief raw spoken line from the male partner at the emotional pivot (1 short realistic line so the story feels startlingly alive!).
- PRONUNCIATION SAFETY: Never write standalone ambiguous homographs like `"Read, two hours ago"`.
- Zero clichés, zero exclamation marks. End with ONE unforgettable final line that earns a 2-second silence and a Save.
- `image_prompt_1` & `image_prompt_2`: Painterly atmospheric A24-style vertical scenes with deep shadows, warm practical light, generous negative space, ZERO text, ZERO letters.

RETURN STRICT JSON ONLY:
{{
  "theme": {{"accent_hex": "#E8B88A", "accent2_hex": "#7AB394", "mood": "Quiet late-night cinema"}},
  "image_prompt_1": "...",
  "image_prompt_2": "...",
  "highlight_keywords": ["8-10 emotionally resonant single words from the script"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_6", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Poetic US English IG Reel caption (90-135 words) acting as a quiet epilogue reflection on the story (never summarizing clinically), ending with a gentle save/share line + 5 niche hashtags."
}}"""

    elif pl == "hlt_biomech":
        sys_msg = "You are an Evidence-Based Biomechanics Coach & Sports-Science Director (@pheasyque caliber). Return ONLY valid JSON."
        user_msg = f"""Write a razor-sharp, scientifically accurate 35–48 second vertical Instagram Reel storyboard (5 beats, ~85–110 spoken words total) for {brand}.

TOPIC: {topic}

WRITING & SCIENCE PRINCIPLES:
- Beat 1 (0s Visual & Verbal Hook): Call out the exact gym sensation/mistake people feel in their own body.
- Beat 2 (Anatomy / Joint-Angle Mechanism): Explain the real biomechanics clearly — muscle fiber line of pull, moment arm, resistance profile, or joint angle (cite real peer-reviewed biomechanics/hypertrophy science accurately; NEVER invent fake study numbers or percentages!).
- Beat 3 (Side-by-Side Comparison): Contrast the common mistake (`AVOID`) vs optimal biomechanical setup (`DO THIS`) with crisp exact angles/cues.
- Beat 4 (1-Cue Execution Fix): Give one unforgettable physical cue they can feel on their very next set.
- Beat 5 (Clean Save/Follow Close): Crisp 1-line gym takeaway + natural spoken handle ("Save this for your next session and follow Biomech Lab").
- Zero bro-science, zero hype, zero exclamation marks.
- `image_prompt_1`: Moody dark athletic biomechanics lab / quiet dim gym studio background with soft rim lighting, clean negative space, ZERO text, ZERO faces.
- `anatomy_art_prompt`: Clean `@pheasyque`-style medical/sports-science anatomical illustration on pure soft-white `#F8F9FB` background showing the exact exercise/muscles with target muscle highlighted in vibrant Crimson `#E63946` and competing synergist in Warm Amber `#E9963A`, crisp ink linework, ZERO text, ZERO labels, ZERO arrows.

RETURN STRICT JSON ONLY:
{{
  "theme": {{"accent_hex": "#E63946", "accent2_hex": "#2A9D8F", "mood": "Crisp clinical sports-science lab"}},
  "image_prompt_1": "...",
  "anatomy_art_prompt": "...",
  "highlight_keywords": ["8-10 key biomechanics terms or angles from the script"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Authoritative, practical US fitness-science IG Reel caption (100-140 words) with 4 numbered execution cues, honest scientific nuance, 'Educational content only, not individualized medical advice.', and 5 niche hashtags (#biomechanics #hypertrophy #exercisephysiology #strengthscience #formcheck)."
}}"""

    elif pl == "fin_ppt":
        memo_id = item.get("memo_id", "MEMO")
        sys_msg = "You are a Senior Private-Bank Personal Finance Editor designing crisp, compliant US mobile carousels. Return ONLY valid JSON."
        user_msg = f"""Design a 7-slide mobile-first US Personal Finance Action Memo Carousel for {brand} ({memo_id}) inside `.slide-stage` (`968px x 1096px`).

TOPIC: {topic}
VERIFIED FACTS SINGLE SOURCE OF TRUTH (ONLY cite numbers from here — NEVER invent IRS notices or hardcode fluctuating APY/T-bill rates!):
{json.dumps(facts["irs_limits"], indent=2)}
Benchmarks: Fed G.19 Avg Credit Card APR = {facts["benchmarks"]["fed_g19_avg_cc_apr_pct"]}% ({facts["benchmarks"]["fed_g19_as_of"]}).
Verified Citations:
- {facts["sources"]["irs_retirement_2027"]["citation"]}
- {facts["sources"]["irs_hsa_2027"]["citation"]}
- {facts["sources"]["fed_g19_credit_card_apr"]["citation"]}

STRICT DESIGN, TONE & COMPLIANCE RULES:
1. Natural, punchy, direct US English (short sentences, zero stiff textbook prose, ZERO exclamation marks `!`).
2. NEVER name specific stock/ETF tickers (no VTI/VOO/SPY/QQQ/etc. — write "broad low-cost index ETF, ER < 0.10%").
3. NEVER hardcode live HYSA/T-bill/CD yields (write "check current APY/yield").
4. NEVER give individualized advice ("you should buy") — keep strictly educational decision frameworks.
5. Consistent 3-card semantic system ONLY (already styled in SHELL_CSS):
   - `.card-q` (Question / Neutral frame)
   - `.card-alert` (Terracotta Red = HANDLE THIS FIRST / STOP / AVOID)
   - `.card-action` (Deep Forest Green = MOVE TO NEXT STEP / DO THIS)
   - Use `.branch-grid` for equal-height 2-column YES/NO comparisons, `.check-item`, `.kicker`, `.kicker-alert`, `h1.hero`, `h2.slide-title`, `p.lead`, `p.body`, `.mono`, `.cond-line`, `.split-row`, `.cover-badge`, `.hand` (MAX 1 calm hand-written note per slide, zero `!`).
6. Mobile readability: MAX 65-80 words per slide (Slide 6 comparison up to 100 words). Do NOT duplicate `{brand}` on Slides 1-6 or `{memo_id}` inside `.slide-stage` (outer shell already renders header + footer!).
7. EXACT 7-SLIDE ARC:
   - Slide 1 (COVER): `.cover-badge` (e.g. `10-MIN MONEY AUDIT`), punchy `h1.hero` (<= 8 words), sharp `p.lead` subtitle.
   - Slides 2–5: One clear decision step, math rule, script, or checklist item per slide using `.card-q` / `.card-alert` / `.card-action`.
   - Slide 6 (REAL COMPARISON / SCENARIO TABLE): 3 crisp real-world scenarios with **concrete illustrative dollar-amount math comparisons** (e.g., `$X` vs `$Y` annual tax/interest saved or 10-yr compounding delta using `.cond-line` + `.split-row` + `.mono` numbers, labeled "Illustrative math").
   - Slide 7 (ONE-ACTION CHECKLIST + CTA): 3 crisp `.check-item` steps you can finish in 10 minutes + `.card-action` Save/Follow & **explicit comment CTA** (e.g., prompt readers to comment a specific 1-word keyword or their current step number) mentioning `{brand}` + `<p class="tiny-disclaimer">{fin_mod.SHORT_DISCLAIMER}</p>`.
8. CAPTION ALIGNMENT: `caption` MUST mirror the EXACT topic & steps of these 7 slides, include an explicit comment question/keyword CTA to drive engagement, list verified sources in the caption (NOT in slide footers), include full educational disclaimer + 5 US personal finance hashtags.

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper CSS only (do NOT override body/.slide-stage/.card-q/.card-alert/.card-action)",
  "slides": [
    {{"tag": "COVER BRIEF", "html": "..."}},
    {{"tag": "STEP 01", "html": "..."}},
    {{"tag": "STEP 02", "html": "..."}},
    {{"tag": "STEP 03", "html": "..."}},
    {{"tag": "STEP 04", "html": "..."}},
    {{"tag": "REAL SCENARIOS", "html": "..."}},
    {{"tag": "ACTION CHECKLIST", "html": "..."}}
  ],
  "caption": "..."
}}"""

    elif pl == "hlt_ppt":
        sys_msg = "You are a Sports-Science Infographic Designer (@pheasyque style). Return ONLY valid JSON."
        user_msg = f"""Design a 5-slide mobile-first Instagram Sports-Science & Anatomy Carousel (@pheasyque style) for {brand} inside `.slide-stage` (`976px x 1110px`).

TOPIC: {topic}
LOCAL ANATOMY ART IMAGES AVAILABLE NEXT TO HTML (describe both cleanly in your JSON so our image generator draws them with ZERO text!):
- `anatomy_hero.jpg` (displayed inside `.art-frame` height `460px` on Slide 1)
- `anatomy_angles.jpg` (displayed inside `.art-frame` height `380px` on Slide 2)

STRICT RULES:
1. Mobile-first readability: `h1.hero` 70px, `h2.title` 54px, body >= 26px, MAX 65-80 words per slide.
2. Do NOT duplicate `{brand}` on Slides 1-4.
3. Use `.art-frame`, `.cmp-grid`, `.card-bad` (`✕ AVOID`), `.card-good` (`✓ DO THIS`), `.card-lab`, `.badge-bad`, `.badge-good`, `.mono`, `.accent-red`, `.accent-green`.
4. 100% evidence-based biomechanics & physiology — zero bro-science, zero fabricated study percentages, zero exclamation marks.
5. EXACT 5-SLIDE ARC:
   - Slide 1 (COVER): `h1.hero` + `p.lead` + `<div class="art-frame" style="height:460px"><img src="anatomy_hero.jpg" alt=""></div>` + clean HTML muscle color legend pills (Crimson = Target · Amber = Synergist/Compensator).
   - Slide 2 (ANATOMY & MECHANISM): `h2.title` + `<div class="art-frame" style="height:380px"><img src="anatomy_angles.jpg" alt=""></div>` + `.cmp-grid` (`.card-bad` vs `.card-good`).
   - Slide 3 (KEY FORM FIX): `h2.title` + `.cmp-grid` (`.card-bad` vs `.card-good`) + crisp `.card-lab` tactile cue.
   - Slide 4 (NUMBERS & PROTOCOL): `h2.title` + 3 stacked `.card-lab` rows with bold `.mono` training/recovery parameters.
   - Slide 5 (GYM FLOOR CHECKLIST + CTA): `h2.title` + 3 concise check rows + `.card-good` Save/Follow CTA mentioning `{brand}` + 1-line educational disclaimer.

RETURN STRICT JSON ONLY:
{{
  "anatomy_hero_prompt": "Clean flat-shaded modern sports-science anatomical illustration (@pheasyque editorial infographic style) on pure crisp white studio background, target muscle highlighted in vibrant crimson red #E63946, synergist in soft amber #E9963A, crisp slate ink linework, ZERO text, ZERO labels, ZERO letters, ZERO numbers",
  "anatomy_angles_prompt": "Clean sports-science biomechanics angle/fiber alignment anatomical diagram on pure crisp white studio background, crimson #E63946 target highlight, slate linework, ZERO text, ZERO labels, ZERO letters, ZERO numbers",
  "custom_css": "Minimal helper CSS only",
  "slides": [
    {{"tag": "ANATOMY BREAKDOWN", "html": "..."}},
    {{"tag": "BIOMECHANICS", "html": "..."}},
    {{"tag": "FORM FIX", "html": "..."}},
    {{"tag": "PROTOCOL", "html": "..."}},
    {{"tag": "GYM CHECKLIST", "html": "..."}}
  ],
  "caption": "Science-backed US fitness IG caption (110-150 words) matching all 5 slides, real physiology context, educational disclaimer, Save CTA + 5 niche hashtags."
}}"""

    elif pl == "rel_ppt":
        sys_msg = "You are an Editorial Relationship Psychology Designer (@the.holistic.psychologist style). Return ONLY valid JSON."
        user_msg = f"""Design a 5-slide mobile-first Instagram Relationship & Attachment Psychology Carousel (@the.holistic.psychologist calm warm editorial style) for {brand} inside `.slide-stage` (`960px x 1080px`).

TOPIC: {topic}

STRICT DESIGN & TONE RULES:
1. Voice: Compassionate, crystal-clear, emotionally resonant US English. NEVER blame either partner — explain the nervous-system pattern so BOTH partners feel seen and want to share it with each other. Zero exclamation marks.
2. Typography: `h1.hero` 82px, `h2.title` 64px with `<span class="italic-accent">...</span>` on 1-2 key words, clean body >= 26px, MAX 65-80 words per slide.
3. Do NOT duplicate `{brand}` inside Slides 1-4.
4. Use `.split-grid` (equal height) with `.card-old` & `.card-secure`, `.card-warm`, and iMessage-style chat bubbles `.bubble-them`, `.bubble-old`, `.bubble-secure`!
5. EXACT 5-SLIDE ARC:
   - Slide 1 (COVER): Centered serene editorial cover: subtle uppercase eyebrow, big `h1.hero`, compassionate `p.lead`.
   - Slide 2 (THE PATTERN / CYCLE): `h2.title` + crisp 4-step loop in `.card-warm` rows showing how both partners unintentionally trigger each other.
   - Slide 3 (UNDER THE SURFACE): `h2.title` + `.split-grid` (`.card-old` vs `.card-secure`) explaining what each nervous system is actually feeling.
   - Slide 4 (SAY THIS INSTEAD — HIGHEST SHARE SLIDE): `h2.title` + realistic stacked chat/spoken script rewrite using `.bubble-old` vs `.bubble-secure` + `.bubble-them`.
   - Slide 5 (ONE SHIFT TODAY + CTA): `h2.title` + `.card-warm` with 3 brief grounding steps + `.card-secure` CTA mentioning `{brand}` + tiny 1-line note (`Educational psychology content — not a substitute for licensed therapy.`).

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper layout CSS only (do NOT override body/.slide-stage/.card-old/.card-secure/.card-warm/.split-grid/.bubble-*)",
  "slides": [
    {{"tag": "ATTACHMENT PATTERNS", "html": "..."}},
    {{"tag": "THE CYCLE", "html": "..."}},
    {{"tag": "UNDER THE SURFACE", "html": "..."}},
    {{"tag": "SCRIPT REWRITE", "html": "..."}},
    {{"tag": "TRY THIS TODAY", "html": "..."}}
  ],
  "caption": "Warm, deeply empathetic US English IG carousel caption (100-140 words) expanding on the exact pattern with a reflection prompt for comments, Save/Send CTA, educational disclaimer + 5 niche hashtags."
}}"""
    else:
        raise ValueError(f"Unknown pipeline: {pl}")

    return {
        "custom_id": item["id"],
        "method": "POST",
        "url": "/v1/chat/completions",
        "body": {
            "model": BATCH_MODEL,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_msg},
            ],
            "response_format": {"type": "json_object"},
        },
    }


# ---------------------------------------------------------------------------
# Phase 2 Stage Prompt Builder (100 Bespoke Astra Stages at 50% OFF!)
# ---------------------------------------------------------------------------

def build_phase2_stage_request(item: dict, sb: dict, al: dict) -> dict:
    pl = item["pipeline"]
    brand = item["brand"]
    n_beats = len(sb["beats"])
    beat_summary = [
        {
            "i": i,
            "start": al["beat_starts"][i],
            "end": al["beat_starts"][i + 1] if i + 1 < n_beats else al["duration"],
            "spoken": re.sub(r"\[[^\]]+\]", "", re.sub(r"<\|[^|]+\|>", "", b["spoken"])).strip(),
            "visual": b["visual_concept"],
        }
        for i, b in enumerate(sb["beats"])
    ]

    if pl in ("rel_advice", "rel_story"):
        sys_msg = "You are an A24 / New Yorker-caliber Motion Graphics Director. Return ONLY valid JSON with keys css, html, js."
        mode_note = (
            "This is a PURE CINEMATIC MICRO-STORY: favor poetic arched editorial illustrations, delicate hand-crafted SVG vignettes, warm light choreography, and minimalist serif quote reveals synced cleanly to key spoken phrases. Avoid clinical bullet boxes."
            if pl == "rel_story"
            else "This is an INTIMATE RELATIONSHIP REPAIR DIALOGUE: combine warm editorial atmosphere, realistic translucent iMessage/dialogue bubbles, nervous-system loop diagrams, and clear visual contrast between old pattern vs secure repair."
        )
        user_msg = f"""You are a world-class Motion Designer & Visual Storyteller creating the animated centerpiece for an Instagram Reel ({brand}) inside `#creative-stage`.

GIVE THIS REEL A GENUINE SOUL — YOU HAVE FULL CREATIVE FREEDOM on layout, visual metaphors, typography, bespoke SVG craft, pacing, and mood!
{mode_note}
Give EVERY beat its own distinct visual composition or clear camera/motion evolution so consecutive beats never feel static! Avoid generic tech/cyberpunk tropes.

HARD REELS TECHNICAL LIMITS (ONLY THESE ARE FIXED):
1. Canvas: Your HTML is injected DIRECTLY INSIDE the outer shell's existing `#creative-stage` container (`880px x 772px`, transparent, inside Meta IG Safe Zone). Return ONLY the inner `.scene` elements — do NOT wrap them in `<div id="creative-stage">` and do NOT override `#creative-stage`'s `position`/`top`/`left` in CSS! Keep background transparent so the full-bleed artwork glows behind floating elements.
2. Safe Margin & Zero Overflow: Keep all text/elements >= 16px inside `880x772` so nothing clips. Use HTML Flexbox/Grid for text cards/pills (NEVER fixed-width SVG `<rect>` behind variable text); use SVG freely for bespoke illustrations, organic curves, line art, or motion metaphors.
3. Mobile Legibility: Minimum body font size `22px`, strong contrast against warm linen or translucent dark-espresso glass surfaces.
4. Deterministic Frame Clock (REQUIRED for 30fps headless capture):
   - Define `{n_beats}` `.scene` elements (`#scene-0` .. `#scene-{n_beats - 1}`) positioned `position: absolute; inset: 0;` inside `#creative-stage`.
   - Implement `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` computed 100% deterministically from `(t, beatIdx, localT, prog)` — ZERO CSS animations, ZERO CSS transitions, ZERO `setInterval`/`requestAnimationFrame`.
   - `#scene-0` MUST be clearly visible and gripping right at `t = 0.00s` (Frame 0 = IG Reels cover!).
   - Cross-fade beats crisply in `<= 0.4s` using `localT` (zero ghosting!), and synchronize key text/visual reveals swiftly with the narration.
   - Include `{brand}` tastefully on the final scene only.

STORY BEATS & EXACT TIMING (total duration {al['duration']:.2f}s):
{json.dumps(beat_summary, indent=2, ensure_ascii=False)}

RETURN STRICT JSON ONLY:
{{"css": "...", "html": "...", "js": "..."}}"""

    else:  # hlt_biomech
        sys_msg = "You are a Vox / @pheasyque-caliber Biomechanics Motion Designer. Return ONLY valid JSON with keys css, html, js."
        user_msg = f"""You are a world-class Sports-Science Motion Designer (blending @pheasyque's anatomical clarity with Vox / Apple Fitness+ kinetic infographic precision) creating the centerpiece for an Instagram Reel ({brand}) inside `#creative-stage`.

YOU HAVE FULL CREATIVE FREEDOM to choreograph the cleanest, sharpest, most unforgettable biomechanics visual explanation!
You have a bespoke zero-text anatomical studio illustration saved locally right next to the HTML as `anatomy_art.jpg` (`<img src="anatomy_art.jpg" ...>`). Integrate it cleanly where it adds real anatomical clarity, and freely combine it with live animated SVG protractors, rigid-body joint-angle transitions, force-vector arrows, muscle-fiber highlights, and crisp `AVOID` vs `DO THIS` comparisons! Give EVERY beat its own distinct visual angle/stage.

BRAND DNA: Crisp clinical sports-science lab — clean off-white `#F8F9FB` floating cards (`border-radius: 26px`), deep charcoal ink `#141923`, target-muscle Crimson `#E63946`, synergist Amber `#E9963A`, optimal-form Teal `#2A9D8F`, dark slate summary card for final beat. Zero neon cyberpunk clutter.

HARD REELS TECHNICAL LIMITS (ONLY THESE ARE FIXED):
1. Canvas: Your HTML is injected DIRECTLY INSIDE the outer shell's existing `#creative-stage` container (`880px x 772px`, transparent, inside Meta IG Safe Zone). Return ONLY the inner `.scene` elements — do NOT wrap them in `<div id="creative-stage">` and do NOT override `#creative-stage`'s `position`/`top`/`left` in CSS!
2. Safe Margin & Zero Overflow: Keep all content >= 16px inside `880x772` so nothing clips. Use HTML Flexbox/Grid for text labels/pills (NEVER fixed-width SVG `<rect>` behind text); use SVG freely for animated biomechanics diagrams, angles, protractors, and force vectors.
3. Mobile Legibility: Minimum body size `22px`, bold clear hierarchy, high contrast.
4. Deterministic Frame Clock (REQUIRED for 30fps headless capture):
   - Define `{n_beats}` `.scene` elements (`#scene-0` .. `#scene-{n_beats - 1}`) positioned `position: absolute; inset: 0;` inside `#creative-stage`.
   - Implement `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` computed 100% deterministically from `(t, beatIdx, localT, prog)` — ZERO CSS animations, ZERO CSS transitions, ZERO `setInterval`/`requestAnimationFrame`.
   - `#scene-0` MUST be immediately visible and visually arresting at `t = 0.00s` (Frame 0 = IG Reels cover!).
   - Cross-fade beats crisply in `<= 0.35s` using `localT` (zero ghosting!), with smooth purposeful biomechanics motion driven by `prog`.
   - Display `{brand}` cleanly on the final scene.

BEATS & EXACT TIMING (total duration {al['duration']:.2f}s):
{json.dumps(beat_summary, indent=2, ensure_ascii=False)}

RETURN STRICT JSON ONLY:
{{"css": "...", "html": "...", "js": "..."}}"""

    return {
        "custom_id": item["id"],
        "method": "POST",
        "url": "/v1/chat/completions",
        "body": {
            "model": BATCH_MODEL,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_msg},
            ],
            "response_format": {"type": "json_object"},
        },
    }


# ---------------------------------------------------------------------------
# PPT Carousel Renderer (60 Carousels -> JPEGs + caption.txt -> 3 Channel Zips)
# ---------------------------------------------------------------------------

_INTERNAL_ID_RE = re.compile(
    r"\b(?:FIN|HLT|REL|AG|GQ|AI)_(?:PPT|BIO|ADV|STY|REEL|NEWS)_\d+\b",
    re.IGNORECASE,
)


def _strip_internal_ids(text: str) -> str:
    """Remove any accidentally leaked internal pipeline IDs (e.g. HLT_PPT_017, REL_PPT_018) from visible copy."""
    if not text:
        return text
    cleaned = _INTERNAL_ID_RE.sub("", text)
    cleaned = re.sub(r"\s*·\s*(?=<|$)", "", cleaned)
    return cleaned


def _render_single_ppt(item: dict, spec: dict, out_dir: Path, img_model: str) -> None:
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    pl = item["pipeline"]
    brand = item["brand"]
    slides = spec.get("slides", [])
    custom_css = spec.get("custom_css", "")

    if pl == "hlt_ppt":
        a1 = out_dir / "anatomy_hero.jpg"
        a2 = out_dir / "anatomy_angles.jpg"
        if not a1.exists():
            generate_l2_openai_image(spec.get("anatomy_hero_prompt", item["topic"]), a1, model=img_model, orientation="landscape", raw_prompt=True)
        if not a2.exists():
            generate_l2_openai_image(spec.get("anatomy_angles_prompt", item["topic"]), a2, model=img_model, orientation="landscape", raw_prompt=True)

    n_slides = len(slides)
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for idx, sl in enumerate(slides, 1):
            tag = html_lib.escape(_strip_internal_ids(str(sl.get("tag", f"SLIDE {idx}"))))
            body_html = _strip_internal_ids(sl.get("html", ""))
            if pl == "fin_ppt":
                memo_id = html_lib.escape(_strip_internal_ids(item.get("memo_id", "MEMO")))
                doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{fin_mod.SHELL_CSS}\n{custom_css}</style></head>
                <body>
                  <div class="paper-frame"></div>
                  <div class="memo-header">
                    <div class="memo-brand"><div class="memo-seal"></div><div class="memo-brand-name">{html_lib.escape(brand)}</div></div>
                    <div class="memo-meta">{memo_id} · DEC 2026</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{body_html}</div>
                  <div class="memo-footer">
                    <span class="footer-tag">{tag}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / {n_slides}</span>
                  </div>
                </body></html>"""
            elif pl == "hlt_ppt":
                doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{hlt_mod.SHELL_CSS}\n{custom_css}</style></head>
                <body>
                  <div class="lab-header">
                    <div class="lab-brand"><span class="lab-dot"></span>{html_lib.escape(brand)}</div>
                    <div class="lab-tag">BIOMECHANICS LAB · ANATOMY GUIDE</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{body_html}</div>
                  <div class="lab-footer">
                    <span class="accent-red">{tag}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / {n_slides}</span>
                  </div>
                </body></html>"""
            else:  # rel_ppt
                doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{rel_mod.SHELL_CSS}\n{custom_css}</style></head>
                <body>
                  <div class="inner-border"></div>
                  <div class="psy-header">
                    <div class="psy-brand">{html_lib.escape(brand)}</div>
                    <div class="psy-series">NOTES ON CONNECTION</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{body_html}</div>
                  <div class="psy-footer">
                    <span>{tag}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / {n_slides}</span>
                  </div>
                </body></html>"""
            if _INTERNAL_ID_RE.search(doc):
                raise RuntimeError(f"Internal ID leak guard triggered on {item['id']} slide {idx}!")

            hp = out_dir / f"slide_{idx}.html"
            jp = out_dir / f"slide_{idx}.jpg"
            hp.write_text(doc, encoding="utf-8")
            pg.goto(f"file://{hp.resolve()}", wait_until="networkidle")
            pg.wait_for_timeout(250)
            # Gentle auto-fit guard if a slide slightly overflows vertically
            pg.evaluate("""() => {
                const st = document.getElementById('slide-stage');
                if (st && st.scrollHeight > st.clientHeight + 8) {
                    const ratio = Math.max(0.80, (st.clientHeight - 6) / st.scrollHeight);
                    st.style.transformOrigin = 'top center';
                    st.style.transform = `scale(${ratio.toFixed(3)})`;
                }
            }""")
            pg.wait_for_timeout(50)
            pg.screenshot(path=str(jp), type="jpeg", quality=93)
        br.close()

    (out_dir / "caption.txt").write_text(str(spec.get("caption", "")).strip() + "\n", encoding="utf-8")
    (out_dir / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Phase 2 Media Prep Worker (Voice + Whisper + 2 Bespoke Images per Reel)
# ---------------------------------------------------------------------------

def _prep_reel_assets(item: dict, sb: dict, img_model: str) -> str:
    rid = item["id"]
    pl = item["pipeline"]
    brand = item["brand"]
    tmp = Path(tempfile.mkdtemp(prefix=f"assets_{rid}_"))
    try:
        (tmp / "storyboard.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
        # 1. Bespoke images (raw_prompt=True!)
        generate_l2_openai_image(sb["image_prompt_1"], tmp / "l2_scene_1.jpg", model=img_model, orientation="portrait", raw_prompt=True)
        if pl == "hlt_biomech":
            generate_l2_openai_image(sb["anatomy_art_prompt"], tmp / "anatomy_art.jpg", model=img_model, orientation="landscape", raw_prompt=True)
        else:
            generate_l2_openai_image(sb["image_prompt_2"], tmp / "l2_scene_2.jpg", model=img_model, orientation="portrait", raw_prompt=True)

        # 2. Voiceover (pipeline-locked voice DNA + natural storytelling pauses!)
        from voice_engine import enhance_storytelling_pacing
        vo_mp3 = tmp / "voiceover.mp3"
        if pl == "rel_advice":
            full_script = enhance_storytelling_pacing(sb["beats"], preserve_speakers=True)
            synthesize_voiceover(
                full_script, vo_mp3,
                voice_id=[RELATIONSHIP_FISH_VOICE_ID, RELATIONSHIP_MALE_FISH_VOICE_ID],
                fish_model="s3-pro", speed=1.00, profile="relationship_duet",
            )
        elif pl == "rel_story":
            # Account #4 Line 3 uses Naomi + Male voice pair with rich pauses & rising-falling cadence!
            raw_joined = " ".join(b["spoken"].strip() for b in sb["beats"])
            if "<|speaker:1|>" in raw_joined:
                full_script = enhance_storytelling_pacing(sb["beats"], preserve_speakers=True)
                synthesize_voiceover(
                    full_script, vo_mp3,
                    voice_id=[RELATIONSHIP_FISH_VOICE_ID, RELATIONSHIP_MALE_FISH_VOICE_ID],
                    fish_model="s3-pro", speed=1.00, profile="relationship_duet",
                )
            else:
                full_script = enhance_storytelling_pacing(sb["beats"], preserve_speakers=False)
                synthesize_voiceover(
                    full_script, vo_mp3,
                    voice_id=RELATIONSHIP_FISH_VOICE_ID,
                    fish_model="s3-pro", speed=1.00, profile="relationship",
                )
        else:  # hlt_biomech -> Fish Audio s3-pro voice a66157c89b19428d98fe4db9bba3431a (single ref, 1.00x)
            full_script = " ".join(b["spoken"].strip() for b in sb["beats"])
            synthesize_voiceover(
                full_script, vo_mp3,
                voice_id="a66157c89b19428d98fe4db9bba3431a",
                fish_model="s3-pro", speed=1.00, profile="health_biomech",
            )

        # 3. Whisper millisecond alignment
        wh_json = tmp / "whisper.json"
        extract_word_timestamps(vo_mp3, wh_json, handle_fix=brand)
        al = align_beats_and_captions(sb["beats"], wh_json, keywords=sb.get("highlight_keywords", []), handle_fix=brand)
        (tmp / "alignment.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")

        # 4. Pack & upload intermediate asset bundle to `astra-stockpile-v1`
        zpath = tmp / f"{rid}_assets.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in ["storyboard.json", "alignment.json", "voiceover.mp3", "l2_scene_1.jpg", "l2_scene_2.jpg", "anatomy_art.jpg"]:
                fp = tmp / fn
                if fp.exists():
                    zf.write(fp, fn)
        gh_upload_asset(STOCKPILE_RELEASE, zpath)
        return rid
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# Phase 3 Render Queue Packager (Assemble + Smoke Test + Repair + Upload)
# ---------------------------------------------------------------------------

def _package_render_bundle(item: dict, stage_bundle: dict, assets_zip: Path) -> str:
    rid = item["id"]
    pl = item["pipeline"]
    tmp = Path(tempfile.mkdtemp(prefix=f"pack_{rid}_"))
    try:
        with zipfile.ZipFile(assets_zip, "r") as zf:
            zf.extractall(tmp)
        sb = json.loads((tmp / "storyboard.json").read_text(encoding="utf-8"))
        al = json.loads((tmp / "alignment.json").read_text(encoding="utf-8"))

        html_path = assemble_v40_shell_html(tmp, sb, al, stage_bundle, width=1080, height=1920)
        try:
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)
        except Exception as exc:
            print(f"  [REPAIR] {rid} failed batch smoke test ({exc}) — running 1 targeted gpt-6.3-astra fix...", flush=True)
            req = build_phase2_stage_request(item, sb, al)
            sys_m = req["body"]["messages"][0]["content"]
            usr_m = req["body"]["messages"][1]["content"] + f"\n\nPREVIOUS SMOKE TEST ERROR — FIX IMMEDIATELY:\n{exc}"
            raw_fix, _ = call_llm_with_usage(sys_m, usr_m, model=BATCH_MODEL, expect_json=True)
            m = re.search(r"\{.*\}", raw_fix, re.DOTALL)
            fixed_bundle = json.loads(m.group(0) if m else raw_fix)
            html_path = assemble_v40_shell_html(tmp, sb, al, fixed_bundle, width=1080, height=1920)
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)

        # Audio/BGM mix configuration per pipeline
        if pl == "rel_advice":
            bgm_rel, bgm_vol, sfx_style, sfx_vol = "assets/bgm_warm/01_warm_evening_piano.mp3", 0.11, "soft_paper", 0.11
        elif pl == "rel_story":
            bgm_rel, bgm_vol, sfx_style, sfx_vol = "assets/bgm_warm/02_candlelight_warm_pad.mp3", 0.11, "soft_paper", 0.10
        else:
            bgm_rel, bgm_vol, sfx_style, sfx_vol = "assets/bgm/02_midnight_focus.mp3", 0.10, "soft_paper", 0.16

        (tmp / "caption.txt").write_text(str(sb.get("caption", "")).strip() + "\n", encoding="utf-8")
        meta = {
            "id": rid,
            "channel": item["channel"],
            "pipeline": pl,
            "brand": item["brand"],
            "topic": item["topic"],
            "mp4_filename": f"{rid}.mp4",
            "cap_filename": f"{rid}_caption.txt",
            "duration": float(al["duration"]),
            "fps": 30,
            "width": 1080,
            "height": 1920,
            "transition_times": al.get("transition_times", []),
            "bgm_relpath": bgm_rel,
            "bgm_volume": bgm_vol,
            "sfx_style": sfx_style,
            "sfx_volume": sfx_vol,
        }
        (tmp / "render_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        out_zip = tmp / f"{rid}.zip"
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in ["l4_stage_v40.html", "voiceover.mp3", "l2_scene_1.jpg", "l2_scene_2.jpg", "anatomy_art.jpg", "render_meta.json"]:
                fp = tmp / fn
                if fp.exists():
                    zf.write(fp, fn)
            zf.write(tmp / "caption.txt", meta["cap_filename"])
        gh_upload_asset(QUEUE_RELEASE, out_zip)
        return rid
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# CLI Commands
# ---------------------------------------------------------------------------

def cmd_submit_phase1() -> None:
    state = load_state()
    if state.get("phase1_batch_id") and state.get("stage") != "idle":
        print(f"Phase 1 already submitted: {state['phase1_batch_id']} (stage={state['stage']})", flush=True)
        return
    items = load_catalog()
    facts = json.loads(FACTS_FILE.read_text(encoding="utf-8"))
    lines = [json.dumps(build_phase1_request(it, facts), ensure_ascii=False) for it in items]
    jsonl_text = "\n".join(lines) + "\n"
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    (WORK_ROOT / "phase1_requests.jsonl").write_text(jsonl_text, encoding="utf-8")

    print(f"[Phase 1] Uploading {len(lines)} gpt-6.3-astra requests ({len(jsonl_text)/1024:.1f} KB) to OpenAI Batch API (50% OFF)...", flush=True)
    fid = openai_upload_batch_jsonl(jsonl_text, "astra_phase1_160.jsonl")
    batch = openai_create_batch(fid, {"pipeline": "astra_stockpile_160", "phase": "phase1_storyboards_and_ppts"})
    state["stage"] = "phase1_submitted"
    state["phase1_input_file_id"] = fid
    state["phase1_batch_id"] = batch["id"]
    state["phase1_status"] = batch["status"]
    save_state(state)
    print(f"[Phase 1] LIVE BATCH SUBMITTED! batch_id={batch['id']} status={batch['status']} requests={len(lines)}", flush=True)


def cmd_advance(workers: int = 4, max_minutes: int = 260) -> None:
    t_start = time.time()
    state = load_state()
    items = load_catalog()
    by_id = {it["id"]: it for it in items}
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")

    gh_ensure_release(STOCKPILE_RELEASE, "Astra 50%-Off Batch Stockpile (PPTs & Assets)", "60 PPT Carousels + intermediate assets for 100 gpt-6.3-astra Reels.")
    gh_ensure_release(QUEUE_RELEASE, "Astra 100-Reel Render Queue (.zip bundles)", "Smoke-tested gpt-6.3-astra V4.0 Reel bundles ready for 10-worker cloud render farm.")
    gh_ensure_release(MP4_RELEASE, "Astra 100-Reel Broadcast MP4s", "Finished 30fps / 12Mbps / bt709 / -14 LUFS broadcast Reels across @securepatterns & @biomechlab.")

    print(f"[Advance] Current stage = {state['stage']}", flush=True)

    # --- STEP 1: Poll Phase 1 Batch ---
    if state["stage"] == "phase1_submitted":
        b = openai_get_batch(state["phase1_batch_id"])
        rc = b.get("request_counts") or {}
        state["phase1_status"] = b["status"]
        print(f"  [Phase 1 Batch {b['id']}] status={b['status']} counts={rc}", flush=True)
        if b["status"] != "completed":
            if b["status"] in ("failed", "expired", "cancelled"):
                raise RuntimeError(f"Phase 1 batch terminated abnormally: {b}")
            save_state(state)
            return
        raw_out = openai_download_file(b["output_file_id"])
        results, cost_usd, errs = parse_batch_output_jsonl(raw_out)
        print(f"  [Phase 1 COMPLETE] Parsed {len(results)}/160 | Batch 50%-off cost=${cost_usd:.4f} | Errors={len(errs)}", flush=True)
        if errs:
            print("  [Phase 1 Errors sample]:", errs[:5], flush=True)
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        p1_file = WORK_ROOT / "phase1_results.json"
        p1_file.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        gh_upload_asset(STOCKPILE_RELEASE, p1_file)
        state["phase1_cost_usd"] = cost_usd
        state["stage"] = "phase1_downloaded"
        save_state(state)

    # --- STEP 2: Render 60 PPTs + Generate Phase 2 Media Assets for 100 Reels + Submit Batch #2 ---
    if state["stage"] == "phase1_downloaded":
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        p1_file = WORK_ROOT / "phase1_results.json"
        if not p1_file.exists():
            gh_download_asset(STOCKPILE_RELEASE, "phase1_results.json", WORK_ROOT)
        p1_results = json.loads(p1_file.read_text(encoding="utf-8"))

        # 2A. Render all 60 PPT Carousels (resumable per channel)
        if not state.get("ppt_zips_uploaded"):
            ppt_root = WORK_ROOT / "ppts"
            for pl_key, zip_name in [
                ("fin_ppt", "FIN_PPT_20_capitalmemo.zip"),
                ("hlt_ppt", "HLT_PPT_20_biomechlab.zip"),
                ("rel_ppt", "REL_PPT_20_securepatterns.zip"),
            ]:
                existing_assets = gh_list_assets(STOCKPILE_RELEASE)
                if zip_name in existing_assets:
                    print(f"  [PPT SKIP] {zip_name} already uploaded.", flush=True)
                    continue
                pl_items = [it for it in items if it["pipeline"] == pl_key]
                print(f"  [PPT] Rendering {len(pl_items)} carousels for {pl_key}...", flush=True)
                for it in pl_items:
                    spec = p1_results.get(it["id"])
                    if not spec:
                        print(f"  [WARN] Missing Phase 1 result for {it['id']}", flush=True)
                        continue
                    _render_single_ppt(it, spec, ppt_root / pl_key / it["id"], img_model)
                    if it["id"] not in state["ppts_done_ids"]:
                        state["ppts_done_ids"].append(it["id"])
                zpath = WORK_ROOT / zip_name
                with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
                    base_pl = ppt_root / pl_key
                    for fp in sorted(base_pl.rglob("*")):
                        if fp.is_file() and fp.suffix in (".jpg", ".txt", ".json"):
                            zf.write(fp, str(fp.relative_to(base_pl)))
                gh_upload_asset(STOCKPILE_RELEASE, zpath)
                save_state(state)
                print(f"  [PPT DONE] Uploaded {zip_name} ({zpath.stat().st_size/1e6:.1f} MB)!", flush=True)
            state["ppt_zips_uploaded"] = True
            save_state(state)

        # 2B. Generate Voiceover + Whisper + 2 Images for all 100 Reels (4 parallel workers, resumable!)
        existing_assets = gh_list_assets(STOCKPILE_RELEASE)
        reel_items = [it for it in items if it["kind"] == "reel"]
        for it in reel_items:
            if f"{it['id']}_assets.zip" in existing_assets and it["id"] not in state["phase2_assets_done_ids"]:
                state["phase2_assets_done_ids"].append(it["id"])
        pending_reels = [it for it in reel_items if it["id"] not in state["phase2_assets_done_ids"] and it["id"] in p1_results]
        print(f"  [Phase 2 Media] Done={len(state['phase2_assets_done_ids'])}/100 | Pending={len(pending_reels)}", flush=True)

        if pending_reels:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                fut_map = {}
                for it in pending_reels:
                    if (time.time() - t_start) / 60.0 >= max_minutes:
                        print("  [Time Budget] Pausing cleanly before runner limit — next cron tick resumes automatically.", flush=True)
                        break
                    fut = ex.submit(_prep_reel_assets, it, p1_results[it["id"]], img_model)
                    fut_map[fut] = it["id"]
                for fut in concurrent.futures.as_completed(fut_map):
                    rid = fut_map[fut]
                    try:
                        fut.result()
                        state["phase2_assets_done_ids"].append(rid)
                        if len(state["phase2_assets_done_ids"]) % 5 == 0:
                            save_state(state)
                        print(f"  [Media OK] {rid} ({len(state['phase2_assets_done_ids'])}/100)", flush=True)
                    except Exception as exc:
                        print(f"  [Media ERR] {rid}: {exc}", flush=True)
            save_state(state)

        # 2C. If all 100 Reels have assets & exact Whisper timings -> Submit Batch #2 (50% OFF!)
        if len(state["phase2_assets_done_ids"]) >= len(reel_items):
            print("  [Phase 2 Batch #2] Building 100 bespoke gpt-6.3-astra Stage requests...", flush=True)
            stage_lines = []
            dl_dir = WORK_ROOT / "dl_assets"
            for it in reel_items:
                rid = it["id"]
                zp = dl_dir / f"{rid}_assets.zip"
                if not zp.exists():
                    gh_download_asset(STOCKPILE_RELEASE, f"{rid}_assets.zip", dl_dir)
                with zipfile.ZipFile(zp, "r") as zf:
                    sb = json.loads(zf.read("storyboard.json").decode("utf-8"))
                    al = json.loads(zf.read("alignment.json").decode("utf-8"))
                stage_lines.append(json.dumps(build_phase2_stage_request(it, sb, al), ensure_ascii=False))
            jsonl2 = "\n".join(stage_lines) + "\n"
            fid2 = openai_upload_batch_jsonl(jsonl2, "astra_phase2_stages_100.jsonl")
            b2 = openai_create_batch(fid2, {"pipeline": "astra_stockpile_100", "phase": "phase2_creative_stages"})
            state["phase2_input_file_id"] = fid2
            state["phase2_batch_id"] = b2["id"]
            state["phase2_status"] = b2["status"]
            state["stage"] = "phase2_submitted"
            save_state(state)
            print(f"  [Phase 2 Batch #2 SUBMITTED] batch_id={b2['id']} requests={len(stage_lines)}", flush=True)
        return

    # --- STEP 3: Poll Phase 2 Batch -> Assemble, Smoke-Test, Queue, Dispatch 10-Worker Render Farm ---
    if state["stage"] == "phase2_submitted":
        b2 = openai_get_batch(state["phase2_batch_id"])
        rc = b2.get("request_counts") or {}
        state["phase2_status"] = b2["status"]
        print(f"  [Phase 2 Batch {b2['id']}] status={b2['status']} counts={rc}", flush=True)
        if b2["status"] != "completed":
            if b2["status"] in ("failed", "expired", "cancelled"):
                raise RuntimeError(f"Phase 2 batch terminated abnormally: {b2}")
            save_state(state)
            return

        raw_out2 = openai_download_file(b2["output_file_id"])
        stage_results, cost2_usd, errs2 = parse_batch_output_jsonl(raw_out2)
        state["phase2_cost_usd"] = cost2_usd
        print(f"  [Phase 2 COMPLETE] Parsed {len(stage_results)}/100 stages | Batch 50%-off cost=${cost2_usd:.4f} | Errors={len(errs2)}", flush=True)
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        p2_file = WORK_ROOT / "phase2_stages.json"
        p2_file.write_text(json.dumps(stage_results, indent=2, ensure_ascii=False), encoding="utf-8")
        gh_upload_asset(STOCKPILE_RELEASE, p2_file)
        state["stage"] = "packaging_render_queue"
        save_state(state)

    if state["stage"] == "packaging_render_queue":
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        p2_file = WORK_ROOT / "phase2_stages.json"
        if not p2_file.exists():
            gh_download_asset(STOCKPILE_RELEASE, "phase2_stages.json", WORK_ROOT)
        stage_results = json.loads(p2_file.read_text(encoding="utf-8"))
        already_queued = gh_list_assets(QUEUE_RELEASE)
        reel_items = [it for it in items if it["kind"] == "reel"]
        dl_dir = WORK_ROOT / "dl_assets"

        for it in reel_items:
            rid = it["id"]
            if f"{rid}.zip" in already_queued:
                if rid not in state["queued_render_ids"]:
                    state["queued_render_ids"].append(rid)
                continue
            if (time.time() - t_start) / 60.0 >= max_minutes:
                print("  [Time Budget] Pausing packaging cleanly; resuming next tick.", flush=True)
                save_state(state)
                return
            zp = dl_dir / f"{rid}_assets.zip"
            if not zp.exists():
                gh_download_asset(STOCKPILE_RELEASE, f"{rid}_assets.zip", dl_dir)
            override_fp = BASE_DIR / "studio" / f"{rid.lower()}_fixed_stage.json"
            if override_fp.exists():
                bundle = json.loads(override_fp.read_text(encoding="utf-8"))
                print(f"  [OVERRIDE] Using verified local stage fix for {rid}", flush=True)
            else:
                bundle = stage_results.get(rid)
            if not bundle:
                print(f"  [REGEN] Missing batch stage for {rid}, generating synchronously...", flush=True)
                with zipfile.ZipFile(zp, "r") as zf:
                    sb = json.loads(zf.read("storyboard.json").decode("utf-8"))
                    al = json.loads(zf.read("alignment.json").decode("utf-8"))
                req = build_phase2_stage_request(it, sb, al)
                raw_s, _ = call_llm_with_usage(req["body"]["messages"][0]["content"], req["body"]["messages"][1]["content"], model=BATCH_MODEL, expect_json=True)
                m = re.search(r"\{.*\}", raw_s, re.DOTALL)
                bundle = json.loads(m.group(0) if m else raw_s)
            try:
                _package_render_bundle(it, bundle, zp)
                state["queued_render_ids"].append(rid)
                print(f"  [QUEUED] {rid}.zip ({len(state['queued_render_ids'])}/100)", flush=True)
                if len(state["queued_render_ids"]) % 5 == 0:
                    save_state(state)
            except Exception as exc:
                print(f"  [PACK ERR] {rid}: {exc}", flush=True)

        save_state(state)
        if len(state["queued_render_ids"]) >= len(reel_items):
            print("  [DISPATCH] All 100 smoke-tested bundles queued! Dispatching 10-Worker Cloud Render Farm...", flush=True)
            subprocess.run(
                ["gh", "workflow", "run", "astra_render_farm.yml", "--repo", _gh_repo()],
                check=False,
            )
            state["render_farm_dispatched"] = True
            state["stage"] = "render_farm_dispatched"
            save_state(state)
        return

    if state["stage"] == "render_farm_dispatched":
        done_mp4s = {a for a in gh_list_assets(MP4_RELEASE) if a.endswith(".mp4")}
        print(f"  [Render Farm] Rendered MP4s in {MP4_RELEASE}: {len(done_mp4s)}/100", flush=True)
        if len(done_mp4s) >= 100:
            state["stage"] = "completed"
            save_state(state)
            print("  [ALL COMPLETE] 100 Broadcast Astra Reels + 60 PPT Carousels ready!", flush=True)


def cmd_status() -> None:
    state = load_state()
    if state.get("phase1_batch_id") and state.get("stage") == "phase1_submitted":
        b = openai_get_batch(state["phase1_batch_id"])
        state["live_phase1"] = {"status": b["status"], "counts": b.get("request_counts")}
    if state.get("phase2_batch_id") and state.get("stage") == "phase2_submitted":
        b = openai_get_batch(state["phase2_batch_id"])
        state["live_phase2"] = {"status": b["status"], "counts": b.get("request_counts")}
    print(json.dumps(state, indent=2, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["submit-phase1", "advance", "status"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-minutes", type=int, default=260)
    args = ap.parse_args()
    if args.command == "submit-phase1":
        cmd_submit_phase1()
    elif args.command == "advance":
        cmd_advance(workers=args.workers, max_minutes=args.max_minutes)
    elif args.command == "status":
        cmd_status()


if __name__ == "__main__":
    main()
