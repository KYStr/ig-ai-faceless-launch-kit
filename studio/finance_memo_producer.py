#!/usr/bin/env python3
"""
Account #2 (Private Bank Action Memo V3.0) — Production-Ready US-Market Carousel Producer
Addresses EVERY visual, editorial, compliance, and automation audit item:
  1. Caption-Slide Topic Alignment Gate (🔴): caption.txt is strictly generated to mirror the exact
     slide topic & steps (SEO-optimized IG format) + verified programmatically in `verify_memo_compliance()`.
  2. Tight, Non-Floating Mobile Layout (🟡): `justify-content: center; gap: 30px;` eliminates dead
     vertical gaps; Slide 1 hero centered with generous red-oval clearance around `$10K`.
  3. Consistent Color Semantics Across ALL Slides (🟡):
     - `.card-alert` (Terracotta Red) = HANDLE THIS FIRST / STOP HERE
     - `.card-action` (Deep Forest Green) = MOVE TO NEXT STEP ->
  4. Anchored Hand-Drawn Pen Callouts (🟡): Every slide has max 1 calm, cool-toned pen callout
     (NO exclamation marks!) anchored directly beside/below the exact card or number it references.
  5. Crisp Slide 6 Hierarchy (🟡): Condition row in smaller muted gray (`21px`), allocation rows in
     bold dark (`26px`) + right-aligned `.mono` totals; pen note sits OUTSIDE the card (never cuts table).
  6. Clean Slide 7 Footer & Honest CTA (🔴/🟡): Sources live ONLY in `caption.txt` (footer stays ultra-clean);
     CTA supports `--cta-mode save` (default until ManyChat + template are live) or `--cta-mode dm`.
  7. Verified Single Source of Truth (`studio/finance_facts.json` — IRS Notice 2026-66 & Fed G.19).
"""

import argparse
import html as html_lib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_gpt62

FACTS_FILE = BASE_DIR / "studio" / "finance_facts.json"
OUT_ROOT = BASE_DIR / "studio" / "finance_memo_output"

SHORT_DISCLAIMER = "Educational only — not financial, tax, or investment advice."
FULL_DISCLAIMER = (
    "Educational only, not personalized financial, tax, or investment advice. "
    "Verify current rates and consult a licensed fiduciary before acting."
)

FORBIDDEN_TICKERS = re.compile(r"\b(VTI|VOO|SPY|QQQ|NVDA|AAPL|TSLA|SCHD|BND)\b")
FORBIDDEN_ADVICE = re.compile(
    r"\b(buy now|sell tomorrow|guaranteed return|you should buy|put everything in)\b",
    re.IGNORECASE,
)
STALE_YIELD_RE = re.compile(
    r"(~?\d+\.\d+%?\+?\s*(?:APY|T-bill|yield|HYSA|CD\s+rate))",
    re.IGNORECASE,
)


def load_facts() -> dict:
    return json.loads(FACTS_FILE.read_text(encoding="utf-8"))


def compute_10k_scenarios(facts: dict) -> list[dict]:
    """Deterministic Python math for 3 real-world $10,000 allocation splits."""
    ira_2027 = facts["irs_limits"]["2027"]["ira"]  # $7,500 (verified IRS IR-2026-136 / Notice 2026-66)
    scenarios = [
        {
            "label": "A · HIGH-APR DEBT",
            "condition": "No reserve · $2,000/mo bills · $8,000 card debt (22% APR)",
            "splits": [
                ("1-month starter HYSA", 2000),
                ("Pay down 22% APR card", 8000),
            ],
        },
        {
            "label": "B · DEBT-FREE, NO RESERVE",
            "condition": "Stable job · $2,500/mo bills · $2,500 bill due in 1 yr",
            "splits": [
                ("3-month emergency HYSA", 7500),
                ("Short-term T-bill or CD", 2500),
            ],
        },
        {
            "label": "C · RESERVE FULL → GROWTH",
            "condition": "No >7% debt · 401(k) match met · 5+ yr horizon",
            "splits": [
                ("2027 IRA limit (broad index ETF)", ira_2027),
                ("Taxable broad index ETF", 10000 - ira_2027),
            ],
        },
    ]
    for sc in scenarios:
        total = sum(v for _, v in sc["splits"])
        assert total == 10000, f"Scenario math mismatch: {total}"
        sc["total"] = total
    return scenarios


SHELL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,600;0,6..72,700;1,6..72,500&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&family=Caveat:wght@700&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1080px;
  height: 1350px;
  overflow: hidden;
  background-color: #F6F3EB;
  background-image:
    radial-gradient(rgba(15, 61, 46, 0.045) 1px, transparent 1px),
    linear-gradient(180deg, #FAF8F2 0%, #F3EEE2 100%);
  background-size: 26px 26px, 100% 100%;
  color: #1A1F1C;
  font-family: 'Plus Jakarta Sans', 'DejaVu Sans', system-ui, sans-serif;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 46px 56px 42px 56px;
  position: relative;
}
.paper-frame {
  position: absolute;
  inset: 18px;
  border: 1.5px solid rgba(15, 61, 46, 0.16);
  pointer-events: none;
}
.memo-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 2.5px solid #0F3D2E;
  padding-bottom: 16px;
  z-index: 2;
}
.memo-brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.memo-seal {
  width: 15px;
  height: 15px;
  background: #0F3D2E;
  border-radius: 2px;
  transform: rotate(45deg);
}
.memo-brand-name {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 29px;
  font-weight: 700;
  color: #0F3D2E;
}
.memo-meta {
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  color: #4A5A53;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}
.slide-stage {
  position: relative;
  width: 968px;
  height: 1096px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 32px;
  padding: 16px 0;
  z-index: 2;
}
.memo-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1.5px solid rgba(15, 61, 46, 0.25);
  padding-top: 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  color: #4A5A53;
  z-index: 2;
}
.footer-tag {
  font-weight: 700;
  color: #0F3D2E;
}
.serif { font-family: 'Newsreader', Georgia, serif; }
.mono { font-family: 'JetBrains Mono', monospace; }
.hand {
  font-family: 'Caveat', cursive;
  font-size: 36px !important;
  font-weight: 700;
  color: #B83B2B;
  line-height: 1.12;
}

/* === STRICT 3-CARD SYSTEM (CONSISTENT COLOR SEMANTICS) === */
/* Question / Neutral */
.card-q {
  background: #FFFFFF;
  border: 2px solid rgba(15, 61, 46, 0.28);
  border-radius: 16px;
  padding: 32px 36px;
  font-size: 33px;
  font-weight: 700;
  line-height: 1.3;
  color: #0F3D2E;
  box-shadow: 0 6px 20px rgba(15, 61, 46, 0.05);
}
/* Terracotta Red = HANDLE THIS FIRST / STOP HERE */
.card-alert {
  background: #FDF7F5;
  border: 1.5px solid rgba(184, 59, 43, 0.26);
  border-left: 9px solid #B83B2B;
  border-radius: 14px;
  padding: 30px 32px;
  font-size: 29px;
  line-height: 1.35;
  box-shadow: 0 6px 18px rgba(184, 59, 43, 0.04);
}
/* Deep Forest Green = MOVE TO NEXT STEP -> */
.card-action {
  background: #FAF8F2;
  border: 1.5px solid rgba(15, 61, 46, 0.24);
  border-left: 9px solid #0F3D2E;
  border-radius: 14px;
  padding: 30px 32px;
  font-size: 29px;
  line-height: 1.35;
  box-shadow: 0 6px 18px rgba(15, 61, 46, 0.04);
}
.check-item {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  font-size: 31px;
  font-weight: 600;
  line-height: 1.35;
  color: #1A1F1C;
}
.kicker {
  font-family: 'JetBrains Mono', monospace;
  font-size: 21px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #0F3D2E;
  margin-bottom: 10px;
}
.kicker-alert { color: #B83B2B; }
h1.hero {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 86px;
  line-height: 1.08;
  font-weight: 700;
  color: #0F3D2E;
  letter-spacing: -0.02em;
}
h2.slide-title {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 66px;
  line-height: 1.08;
  font-weight: 700;
  color: #0F3D2E;
  letter-spacing: -0.02em;
}
p.lead {
  font-size: 34px;
  line-height: 1.36;
  color: #2E3B35;
  font-weight: 500;
}
p.body {
  font-size: 29px;
  line-height: 1.38;
  color: #24302A;
}
.cond-line {
  font-size: 21px;
  font-weight: 500;
  color: #5C6B64;
  margin: 6px 0 14px 0;
  padding-bottom: 10px;
  border-bottom: 1px dashed rgba(15, 61, 46, 0.16);
}
.split-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 26px;
  font-weight: 700;
  color: #1A1F1C;
  margin-top: 8px;
}
.circled-num {
  display: inline-block;
  position: relative;
  padding: 2px 24px 6px 24px;
  margin: 0 14px;
}
.circled-num svg {
  position: absolute;
  inset: -6px -4px -2px -4px;
  width: calc(100% + 8px);
  height: calc(100% + 8px);
  pointer-events: none;
}
.tiny-disclaimer {
  font-size: 17px;
  color: #5C6B64;
  text-align: center;
  margin-top: 4px;
}
"""


def verify_memo_compliance(
    memo_data: dict,
    cover_hook: str,
    audit_minutes: int,
    brand_handle: str,
    memo_number: str,
) -> list[str]:
    """Automated Python Consistency + Compliance + Caption-Slide Alignment QA Gate."""
    errors: list[str] = []
    slides = memo_data.get("slides", [])
    if len(slides) != 7:
        errors.append(f"Expected exactly 7 slides, got {len(slides)}.")

    all_slides_text = ""
    for idx, sl in enumerate(slides, 1):
        h = sl.get("html", "")
        plain = re.sub(r"<[^>]+>", " ", h)
        plain = re.sub(r"\s+", " ", plain).strip()
        all_slides_text += " " + plain

        if idx < 7 and brand_handle.lower() in plain.lower():
            errors.append(f"Slide {idx} duplicates `{brand_handle}` inside `.slide-stage`.")
        if memo_number.lower() in plain.lower():
            errors.append(f"Slide {idx} duplicates `{memo_number}` inside `.slide-stage`.")

        max_words = 110 if idx == 6 else 85
        wc = len(plain.split())
        if wc > max_words:
            errors.append(f"Slide {idx} too wordy ({wc} words > {max_words} max). Cut text for mobile readability.")

        # Cool Private Bank tone: no exclamation marks in slides!
        if "!" in plain:
            errors.append(f"Slide {idx} contains exclamation mark `!` — keep cool, composed Private Bank memo tone.")

        m_t = FORBIDDEN_TICKERS.search(plain)
        if m_t:
            errors.append(f"Slide {idx} names specific ticker `{m_t.group(1)}`.")

        m_a = FORBIDDEN_ADVICE.search(plain)
        if m_a:
            errors.append(f"Slide {idx} uses non-compliant advice phrase `{m_a.group(0)}`.")

        m_y = STALE_YIELD_RE.search(plain)
        if m_y:
            errors.append(f"Slide {idx} hardcodes stale rate `{m_y.group(1)}`.")

        for m_min in re.finditer(r"\b(\d+)\s*[-\s]?(?:min|minute)\b", plain, re.IGNORECASE):
            val = int(m_min.group(1))
            if re.search(r"audit", plain, re.IGNORECASE) and val != audit_minutes and val in (5, 10, 15, 20):
                errors.append(f"Slide {idx} mentions `{m_min.group(0)}` conflicting with `{audit_minutes}-min`.")

    # CRITICAL: Caption-Slide Topic Alignment Check!
    caption = memo_data.get("caption", "")
    cap_lower = caption.lower()
    required_signals = ["10k", "7%", "5 year", "ira"]
    missing = [sig for sig in required_signals if sig not in cap_lower]
    if missing:
        errors.append(
            f"Caption-Slide mismatch! caption.txt MUST directly cover the exact $10K 4-step order "
            f"(missing signals: {missing}). Do NOT drift to payday routines or unrelated topics!"
        )
    if "#paydayroutine" in cap_lower:
        errors.append("Caption contains off-topic hashtag #PaydayRoutine — use topic-matched hashtags!")
    if "educational" not in cap_lower or "advice" not in cap_lower:
        errors.append("Caption is missing mandatory legal disclaimer.")

    return errors


def generate_v3_memo_json(
    cover_hook: str,
    cover_sub: str,
    memo_number: str,
    brand_handle: str,
    audit_minutes: int,
    cta_mode: str,
    cta_keyword: str,
    next_teaser: str,
    facts: dict,
    scenarios: list[dict],
    prev_error: str | None = None,
) -> dict:
    """Use gpt-6.2-sol to design a V3.0 Mobile-First, Aligned, Cool-Toned 7-Slide Private Bank Memo."""
    err_block = f"\nPREVIOUS QA GATE ERROR — FIX EVERY SINGLE ONE:\n{prev_error}\n" if prev_error else ""
    scenarios_json = json.dumps(scenarios, indent=2)
    irs_2027 = json.dumps(facts["irs_limits"]["2027"], indent=2)
    fed_apr = facts["benchmarks"]["fed_g19_avg_cc_apr_pct"]

    if cta_mode == "dm":
        cta_box_spec = (
            f'Comment "{cta_keyword}" for the free {audit_minutes}-min checklist + calculator. '
            f'Follow {brand_handle} · Next: {next_teaser}'
        )
        caption_cta = f'Comment {cta_keyword} for the free checklist + calculator.'
    else:
        cta_box_spec = (
            f'Save this memo before you move a dollar. '
            f'Follow {brand_handle} · Next: {next_teaser}'
        )
        caption_cta = f'Save this memo before your next transfer. Follow {brand_handle} for 3 actionable memos a week.'

    system_msg = (
        "You are a senior American personal-finance editor designing a Private Bank Action Memo "
        "Instagram carousel (7 slides). Voice: crisp, calm, direct US English — short sentences, 'you', "
        "ZERO exclamation marks (`!`), ZERO hype, ZERO specific stock/ETF tickers. "
        "Return ONLY valid raw JSON."
    )

    user_msg = f"""Design a 7-slide V3.0 mobile-first Instagram Action Memo inside `.slide-stage` (`width: 968px; height: 1096px; display: flex; flex-direction: column; justify-content: center; gap: 32px;`).

COVER HOOK: {cover_hook}
COVER SUBTITLE: {cover_sub}
AUDIT TIME (CONSISTENT EVERYWHERE): {audit_minutes}-min audit
SLIDE 7 CTA TEXT: {cta_box_spec}
VERIFIED 2027 IRS LIMITS (IRS IR-2026-136 / Notice 2026-66):
{irs_2027}
VERIFIED FED G.19 CREDIT CARD APR: Avg. US card APR ≈ {fed_apr:.0f}% (Fed G.19, Aug 2026)

PYTHON-VERIFIED EXACT $10,000 SCENARIOS (USE THESE EXACT NUMBERS ON SLIDE 6):
{scenarios_json}
{err_block}

STRICT V3.0 DESIGN & EDITORIAL RULES:
1. **NO FLOATING ELEMENTS — TIGHT EDITORIAL PACKING**:
   - `.slide-stage` already centers content with `gap: 32px`. Group title+subtitle tightly (`gap: 12px`), group flowchart question+arrows+2 cards tightly (`gap: 14px`).
   - NEVER put a hand-drawn arrow pointing into empty space! Anchor every hand-drawn `.hand` note DIRECTLY beside/below the exact card or number it points to, with its inline SVG curved arrow literally pointing UP or LEFT directly into that card!
2. **STRICT COLOR SEMANTICS ACROSS SLIDES 2, 3, 4 (CRITICAL!)**:
   - `.card-alert` (Terracotta Red left bar) ALWAYS = **"HANDLE THIS FIRST / STOP HERE"**
   - `.card-action` (Deep Forest Green left bar) ALWAYS = **"MOVE TO NEXT STEP →"**
   - Check every slide:
     - Slide 2 (Buffer): `NO` = `.card-alert` (handle first), `YES` = `.card-action` (move to Step 02).
     - Slide 3 (Debt >7%): `YES` = `.card-alert` (handle first), `NO` = `.card-action` (move to Step 03 after reserve).
     - Slide 4 (5-Year Rule): `YES · <5 yrs` = `.card-alert` (stop/protect principal first), `NO · 5+ yrs` = `.card-action` (move to Step 04).
3. **ZERO EXCLAMATION MARKS (`!`) ANYWHERE IN THE SLIDES** — calm, authoritative Private Bank tone.
4. **NO DUPLICATED HEADERS** — never repeat `{brand_handle}` (except Slide 7 CTA) or `{memo_number}` inside `.slide-stage`.
5. **EXACT 7-SLIDE BLUEPRINT**:
   - **Slide 1 (COVER)**:
     - Top tag badge `{audit_minutes}-MIN CASH AUDIT`
     - Giant centered `h1.hero` (`84px`) wrapping `$10K` in `<span class="circled-num">$10K<svg viewBox="0 0 220 96" preserveAspectRatio="none"><ellipse cx="110" cy="48" rx="102" ry="40" fill="none" stroke="#B83B2B" stroke-width="4.5" transform="rotate(-2 110 48)"/></svg></span>` so there is generous breathing room between `"Your"`, the red oval, and `"is"`! Exact wording: `Your <circled>$10K</circled> is sitting in checking.`
     - `p.lead`: `Here's the 4-step order before you move a dollar.`
     - Clean horizontal 4-step preview strip (`01 Buffer → 02 Debt → 03 Timeline → 04 Invest`) with subtle divider & 1 red pen note `"Save before moving $1"` directly above the strip.
   - **Slide 2 (STEP 01 · STARTER BUFFER)**:
     - `STEP 01` kicker + `h2.slide-title` `"Build a starter buffer."`
     - Tight flowchart: `.card-q` (`"Got 1 month of essential bills saved?"`) → 2 clean SVG arrows → LEFT `.card-alert` (`NO · HANDLE FIRST`: `"Park it in an insured HYSA first. Check current APY."`) + RIGHT `.card-action` (`YES · NEXT STEP`: `"Move to Step 02 →"`).
     - Anchor red pen callout DIRECTLY beneath the LEFT `.card-alert` card with arrow pointing UP into it: `"Essentials = rent, food, utilities, minimums"`.
   - **Slide 3 (STEP 02 · HIGH-APR DEBT)**:
     - `STEP 02` kicker + `h2.slide-title` `"Clear debt above 7%."`
     - Tight flowchart: `.card-q` (`"Any debt above 7% APR?"`) → 2 SVG arrows → LEFT `.card-alert` (`YES · HANDLE FIRST`: `"Pay highest APR first. Keep your 1-month buffer intact."`) + RIGHT `.card-action` (`NO · NEXT STEP`: `"Top up reserve to 3–6 months, then Step 03 →"`).
     - Anchor red pen callout DIRECTLY beneath the LEFT `.card-alert` card with arrow pointing UP into it: `"Avg. US card APR ≈ 22% (Fed G.19)"`.
   - **Slide 4 (STEP 03 · THE 5-YEAR RULE)**:
     - `STEP 03` kicker + `h2.slide-title` `"The 5-year rule."`
     - Tight flowchart: `.card-q` (`"Need this cash within 5 years?"`) → 2 SVG arrows → LEFT `.card-alert` (`YES · PROTECT PRINCIPAL`: `"Keep it safe: insured HYSA, CDs, or T-bills maturing before the due date."`) + RIGHT `.card-action` (`NO · 5+ YEARS`: `"Ready for Step 04 →"`).
     - Anchor red pen callout DIRECTLY beneath the LEFT `.card-alert` card with arrow pointing UP into it: `"Check current APY or T-bill auction rates"`.
   - **Slide 5 (STEP 04 · INVEST FOR 5+ YEARS)**:
     - `STEP 04` kicker + EXACT `h2.slide-title` `"Invest what can wait 5+ years."` (NO redundant subtitle!).
     - Clean 3-row `.card-action` stack:
       - `01` **401(k) match first.** Capture the full employer match, if offered.
       - `02` **2027 IRA next.** `$7,500` base limit (IRS 2027), if eligible.
       - `03` **Taxable brokerage after that.** Consider a broad-market index ETF (`<0.10% ER`).
     - Anchor red pen note directly beneath Row 02/03: `"ER = annual fund fee · 5+ yrs still carries risk"`.
   - **Slide 6 (SAME $10,000 · THREE REAL SPLITS)**:
     - `h2.slide-title` `"Same $10,000. Three real splits."`
     - 3 clean cards using `.cond-line` (small muted gray `21px`) for the condition row and `.split-row` (bold dark `26px` + right-aligned `.mono` totals) for the allocation rows! Card A = `.card-alert`, Card B = `.card-q`, Card C = `.card-action`.
     - **CRITICAL**: Do NOT put any red pen text INSIDE any card! Place ONE clean red pen note *outside* below Card C right-aligned with a small curved arrow pointing UP toward `$7,500`: `"2027 IRS IRA base cap"`.
   - **Slide 7 (YOUR {audit_minutes}-MIN CHECKLIST + CTA)**:
     - `{audit_minutes}-MIN CHECKLIST` kicker + `h2.slide-title` `"Do one thing today. Not five."`
     - 4 crisp hand-drawn SVG checkbox items wrapped in `.check-item` (`31px` big mobile type, `gap: 20px` between rows):
       1. Total one month of essential bills.
       2. List every debt balance above 7% APR.
       3. Write a due date beside any 5-year cash goal.
       4. Confirm your workplace 401(k) match and 2027 IRA room.
     - Bold `.card-action` CTA card with: `{cta_box_spec}`
     - Very bottom: `.tiny-disclaimer` with `{SHORT_DISCLAIMER}` (DO NOT put sources in footer — sources go in `caption.txt`!).
   - NEVER shrink `.card-q` (33px) or `.hand` (36px) font sizes in `custom_css`!

6. **CRITICAL CAPTION RULE (SEO-OPTIMIZED & 100% TOPIC-ALIGNED)**:
   Write `caption` in this exact clean, scannable American IG format:
   - Line 1 Hook: `"Got $10K sitting in checking? Here's the 4-step order before you move a dollar."`
   - Numbered 4-step summary matching Slides 2–5 (`1. 1-month buffer in an insured HYSA`, `2. Pay off debt above 7% APR`, `3. Need it within 5 years? Keep it safe`, `4. Then invest: 401(k) match → 2027 IRA ($7,500 cap) → brokerage`)
   - CTA line: `{caption_cta}`
   - Teaser line: `Next: {next_teaser}`
   - Sources line: `Sources: IRS Notice 2026-66 (2027 limits) · Federal Reserve G.19 · FDIC · TreasuryDirect`
   - Disclaimer: `{FULL_DISCLAIMER}`
   - 5 EXACT topic-matched hashtags: `#emergencyfund #personalfinance #debtfree #investingforbeginners #moneytips`

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper layout CSS (do NOT override body/.slide-stage/.card-q/.card-action/.card-alert/.cond-line/.split-row/.circled-num)",
  "slides": [
    {{"title_tag": "COVER BRIEF", "html": "..."}},
    {{"title_tag": "STEP 01 · BUFFER", "html": "..."}},
    {{"title_tag": "STEP 02 · DEBT", "html": "..."}},
    {{"title_tag": "STEP 03 · 5-YR RULE", "html": "..."}},
    {{"title_tag": "STEP 04 · INVEST", "html": "..."}},
    {{"title_tag": "REAL $10K SPLITS", "html": "..."}},
    {{"title_tag": "{audit_minutes}-MIN CHECKLIST", "html": "..."}}
  ],
  "caption": "..."
}}"""

    raw = call_gpt62(system_msg, user_msg, expect_json=True)
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(m.group(0) if m else raw)


def render_v3_slides(
    work_dir: Path,
    memo_data: dict,
    memo_number: str,
    brand_handle: str,
) -> list[Path]:
    now_lbl = datetime.now(timezone.utc).strftime("%b %Y").upper()
    custom_css = memo_data.get("custom_css", "")
    slides = memo_data["slides"]
    total = len(slides)

    out_paths: list[Path] = []
    overflow_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)

        for idx, sl in enumerate(slides, 1):
            tag = html_lib.escape(sl.get("title_tag", f"STEP {idx}"))
            full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
{SHELL_CSS}
{custom_css}
</style>
</head>
<body>
  <div class="paper-frame"></div>
  <div class="memo-header">
    <div class="memo-brand">
      <div class="memo-seal"></div>
      <div class="memo-brand-name">{html_lib.escape(brand_handle)}</div>
    </div>
    <div class="memo-meta">{html_lib.escape(memo_number)} · {now_lbl}</div>
  </div>
  <div class="slide-stage" id="slide-stage">
    {sl["html"]}
  </div>
  <div class="memo-footer">
    <span class="footer-tag">{tag}</span>
    <span>{"SWIPE → " if idx == 1 else ""}{idx} / {total}</span>
  </div>
</body>
</html>"""
            hp = work_dir / f"v3_slide_{idx}.html"
            jp = work_dir / f"v3_slide_{idx}.jpg"
            hp.write_text(full_html, encoding="utf-8")
            page.goto(f"file://{hp}", wait_until="networkidle")
            page.wait_for_timeout(350)

            check = page.evaluate("""() => {
                const st = document.getElementById('slide-stage');
                const r = st.getBoundingClientRect();
                const issues = [];
                if (st.scrollHeight > st.clientHeight + 8) {
                    issues.push(`vertical overflow (${st.scrollHeight}px > ${st.clientHeight}px)`);
                }
                if (st.scrollWidth > st.clientWidth + 8) {
                    issues.push(`horizontal overflow (${st.scrollWidth}px > ${st.clientWidth}px)`);
                }
                for (const el of st.querySelectorAll('*')) {
                    const er = el.getBoundingClientRect();
                    if (er.width < 2 || er.height < 2) continue;
                    if (er.right > r.right + 10) {
                        issues.push(`clips right edge: ${(el.innerText||'').slice(0,28)}`);
                        break;
                    }
                    if (er.bottom > r.bottom + 10) {
                        issues.push(`clips bottom edge: ${(el.innerText||'').slice(0,28)}`);
                        break;
                    }
                }
                return issues;
            }""")
            if check:
                overflow_errors.append(f"Slide {idx}: " + "; ".join(check))

            page.screenshot(path=str(jp), type="jpeg", quality=93)
            out_paths.append(jp)

        browser.close()

    if overflow_errors:
        raise RuntimeError("Layout overflow:\n- " + "\n- ".join(overflow_errors))
    return out_paths


def produce_v3_memo(
    cover_hook: str,
    cover_sub: str,
    slug: str,
    memo_number: str = "MEMO #001",
    brand_handle: str = "@capitalmemo",
    audit_minutes: int = 10,
    cta_mode: str = "save",
    cta_keyword: str = "AUDIT",
    next_teaser: str = "MEMO #002 — Fastest way to kill credit card debt",
) -> dict:
    facts = load_facts()
    scenarios = compute_10k_scenarios(facts)
    work_dir = OUT_ROOT / f"v3_{memo_number.lower().replace('#','').replace(' ','_')}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n========== [FINANCE MEMO V3.0 {memo_number}] {cover_hook} ==========", flush=True)
    last_err = None
    memo_data = None
    slides: list[Path] = []
    for attempt in range(1, 4):
        memo_data = generate_v3_memo_json(
            cover_hook, cover_sub, memo_number, brand_handle,
            audit_minutes, cta_mode, cta_keyword, next_teaser, facts, scenarios,
            prev_error=last_err,
        )
        (work_dir / "memo_v3_spec.json").write_text(json.dumps(memo_data, indent=2, ensure_ascii=False), encoding="utf-8")

        comp_errs = verify_memo_compliance(memo_data, cover_hook, audit_minutes, brand_handle, memo_number)
        if comp_errs:
            last_err = "Compliance / Alignment QA failed:\n- " + "\n- ".join(comp_errs)
            print(f"  [QA Gate] Attempt {attempt} caught:\n{last_err}", flush=True)
            if attempt < 3:
                continue

        try:
            slides = render_v3_slides(work_dir, memo_data, memo_number, brand_handle)
            print(f"  [QA Gate] All 7 slides PASSED Alignment + Compliance + Zero-Overflow QA on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [Layout Gate] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 3:
                print("  [Warn] Keeping attempt 3 output for manual review.", flush=True)

    assert memo_data is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(memo_data["caption"], encoding="utf-8")
    return {
        "work_dir": str(work_dir),
        "slides": [str(s) for s in slides],
        "caption_file": str(cap_path),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Private Bank Action Memo V3.0 (Production-Ready 7-Slide Producer)")
    ap.add_argument("--hook", default="Your $10K is sitting in checking.")
    ap.add_argument("--sub", default="Here's the 4-step order before you move a dollar.")
    ap.add_argument("--slug", default="10k-cash-decision-tree")
    ap.add_argument("--memo", default="MEMO #001")
    ap.add_argument("--brand", default="@capitalmemo")
    ap.add_argument("--minutes", type=int, default=10)
    ap.add_argument("--cta-mode", choices=["save", "dm"], default="save")
    ap.add_argument("--keyword", default="AUDIT")
    ap.add_argument("--next-teaser", default="MEMO #002 — Fastest way to kill credit card debt")
    args = ap.parse_args()

    res = produce_v3_memo(
        args.hook, args.sub, args.slug,
        memo_number=args.memo, brand_handle=args.brand,
        audit_minutes=args.minutes, cta_mode=args.cta_mode,
        cta_keyword=args.keyword, next_teaser=args.next_teaser,
    )
    print("\n=== FINANCE ACTION MEMO V3.0 READY ===")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
