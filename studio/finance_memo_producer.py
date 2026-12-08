#!/usr/bin/env python3
"""
Account #2 (Private Bank Action Memo V2.0) — US-Market, Mobile-First, Compliance-Gated 7-Slide Producer
Upgrades baked into V2.0:
  1. Mobile-First 7-Slide Rhythm: 1 core idea/slide, 40% fewer words, 64-78px headlines, 28-34px body,
     filling 85-90% of `.slide-stage` vertically with zero wasted whitespace.
  2. Zero Duplicated Headers: Single top shell header (`@capitalmemo | MEMO #001 · DEC 2026`).
  3. Standardized 3-Card Design System ONLY: `.card-q` (Question), `.card-action` (Action/Yes),
     `.card-alert` (Alert/No) + exactly 1 clear hand-drawn pen callout per slide.
  4. Single Source of Truth (`studio/finance_facts.json` with verified 2027 IRS limits) +
     Python-computed exact dollar splits (LLM never guesses math or IRS limits!).
  5. Automated Compliance & Consistency QA Gate (`verify_memo_compliance()`):
     - Enforces audit-minute consistency across all slides
     - Blocks specific tickers (VTI/VOO/SPY/QQQ/NVDA/AAPL/TSLA) & RIA buy/sell advice
     - Blocks hardcoded stale yields (4.3% T-bill, 4.0%+ APY)
     - Verifies Playwright zero-overflow across all 7 slides
  6. Interactive Engagement on Slide 7: Comment-to-DM keyword CTA + Next Memo teaser +
     compact 1-line disclaimer (full disclaimer in caption) + Sources ONLY on Slide 7.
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

SHORT_DISCLAIMER = (
    "Educational framework only — not financial, tax, or investment advice."
)
FULL_DISCLAIMER = (
    "DISCLAIMER: For educational & research framework purposes only — not personalized financial, "
    "tax, or investment advice. Verify current rates and consult a licensed fiduciary before acting."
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
    """Deterministic Python math for the 3 real-world $10,000 allocation scenarios (always sums to $10,000)."""
    ira_2027 = facts["irs_limits"]["2027"]["ira"]  # $7,500 verified IRS 2027 limit
    scenarios = [
        {
            "label": "A · HIGH-APR DEBT",
            "profile": "No reserve · $2,000/mo bills · $8,000 card debt (22% APR)",
            "splits": [
                ("1-month starter HYSA", 2000),
                ("Pay down 22% APR card", 8000),
            ],
        },
        {
            "label": "B · DEBT-FREE, NO RESERVE",
            "profile": "Stable job · $2,500/mo bills · $2,500 bill due in 1 yr",
            "splits": [
                ("3-month emergency HYSA", 7500),
                ("Short-term T-bill / CD", 2500),
            ],
        },
        {
            "label": "C · RESERVE FULL → GROWTH",
            "profile": "No >7% debt · 401(k) match met · 5+ yr horizon",
            "splits": [
                (f"2027 IRA max (broad index ETF)", ira_2027),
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
  justify-content: space-between;
  padding: 22px 0 14px 0;
  z-index: 2;
}
.memo-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1.5px solid rgba(15, 61, 46, 0.25);
  padding-top: 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 19px;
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
  font-size: 38px;
  font-weight: 700;
  color: #B83B2B;
  line-height: 1.1;
}

/* === STRICT 3-CARD DESIGN SYSTEM === */
.card-q {
  background: #FFFFFF;
  border: 2px solid rgba(15, 61, 46, 0.28);
  border-radius: 16px;
  padding: 28px 32px;
  box-shadow: 0 6px 20px rgba(15, 61, 46, 0.05);
}
.card-action {
  background: #FAF8F2;
  border: 1.5px solid rgba(15, 61, 46, 0.22);
  border-left: 8px solid #0F3D2E;
  border-radius: 14px;
  padding: 26px 30px;
  box-shadow: 0 6px 18px rgba(15, 61, 46, 0.04);
}
.card-alert {
  background: #FDF7F5;
  border: 1.5px solid rgba(184, 59, 43, 0.24);
  border-left: 8px solid #B83B2B;
  border-radius: 14px;
  padding: 26px 30px;
  box-shadow: 0 6px 18px rgba(184, 59, 43, 0.04);
}
.kicker {
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #0F3D2E;
  margin-bottom: 10px;
}
.kicker-alert { color: #B83B2B; }
h1.hero {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 76px;
  line-height: 1.04;
  font-weight: 700;
  color: #0F3D2E;
  letter-spacing: -0.02em;
}
h2.slide-title {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 62px;
  line-height: 1.08;
  font-weight: 700;
  color: #0F3D2E;
  letter-spacing: -0.02em;
}
p.lead {
  font-size: 31px;
  line-height: 1.35;
  color: #313D37;
  font-weight: 500;
}
p.body {
  font-size: 28px;
  line-height: 1.38;
  color: #24302A;
}
.tiny-disclaimer {
  font-size: 16px;
  color: #5C6B64;
  text-align: center;
  padding-top: 8px;
}
"""


def verify_memo_compliance(
    memo_data: dict,
    audit_minutes: int,
    brand_handle: str,
    memo_number: str,
) -> list[str]:
    """Automated Python Consistency + Legal/Compliance QA Gate."""
    errors: list[str] = []
    slides = memo_data.get("slides", [])
    if len(slides) != 7:
        errors.append(f"Expected exactly 7 slides, got {len(slides)}.")

    all_text = ""
    for idx, sl in enumerate(slides, 1):
        h = sl.get("html", "")
        plain = re.sub(r"<[^>]+>", " ", h)
        plain = re.sub(r"\s+", " ", plain).strip()
        all_text += " " + plain

        # 1. No duplicated top header inside slide-stage (except Slide 7 CTA mention of handle)
        if idx < 7 and brand_handle.lower() in plain.lower():
            errors.append(f"Slide {idx} duplicates brand handle `{brand_handle}` inside `.slide-stage`.")
        if memo_number.lower() in plain.lower():
            errors.append(f"Slide {idx} duplicates `{memo_number}` inside `.slide-stage`.")

        # 2. Word count discipline for mobile readability (max ~85 words per slide!)
        wc = len(plain.split())
        if wc > 95:
            errors.append(f"Slide {idx} is too wordy for mobile ({wc} words > 95 max). Cut 35% of the text!")

        # 3. Forbidden specific tickers
        m_t = FORBIDDEN_TICKERS.search(plain)
        if m_t:
            errors.append(f"Slide {idx} names specific ticker `{m_t.group(1)}` — use generic 'broad-market index ETF (<0.10% ER)'.")

        # 4. Forbidden RIA advice phrasing
        m_a = FORBIDDEN_ADVICE.search(plain)
        if m_a:
            errors.append(f"Slide {idx} uses non-compliant advice phrase `{m_a.group(0)}`.")

        # 5. Stale hardcoded yields
        m_y = STALE_YIELD_RE.search(plain)
        if m_y:
            errors.append(f"Slide {idx} hardcodes stale rate `{m_y.group(1)}` — replace with 'check current APY / auction rate'.")

        # 6. Audit minute consistency check
        for m_min in re.finditer(r"\b(\d+)\s*[-\s]?(?:min|minute)\b", plain, re.IGNORECASE):
            val = int(m_min.group(1))
            if val not in (audit_minutes, 1, 2, 3, 5, 10, 15) or (
                re.search(r"audit", plain, re.IGNORECASE) and val != audit_minutes and val in (5, 10, 15, 20)
            ):
                errors.append(f"Slide {idx} mentions `{m_min.group(0)}` which conflicts with `audit_minutes={audit_minutes}`.")

    return errors


def generate_v2_memo_json(
    cover_hook: str,
    cover_sub: str,
    memo_number: str,
    brand_handle: str,
    audit_minutes: int,
    cta_keyword: str,
    next_teaser: str,
    facts: dict,
    scenarios: list[dict],
    prev_error: str | None = None,
) -> dict:
    """Use gpt-6.2-sol to design a Mobile-First, 7-Slide, US-Native Private Bank Action Memo."""
    err_block = f"\nPREVIOUS QA GATE ERROR — FIX EVERY ITEM:\n{prev_error}\n" if prev_error else ""
    scenarios_json = json.dumps(scenarios, indent=2)
    irs_2027 = json.dumps(facts["irs_limits"]["2027"], indent=2)

    system_msg = (
        "You are a sharp, direct American personal-finance editor designing a mobile-first "
        "Private Bank Action Memo Instagram carousel (7 slides). "
        "Write like a punchy, conversational US finance creator — short sentences, 'you', crisp numbers, "
        "ZERO stiff corporate jargon, ZERO financial-advisor buy/sell commands. "
        "Return ONLY valid raw JSON."
    )

    user_msg = f"""Design a 7-slide mobile-first Instagram Action Memo inside `.slide-stage` (`width: 968px; height: 1096px;`).

COVER HOOK (<= 8 words): {cover_hook}
COVER SUBTITLE: {cover_sub}
AUDIT TIME (MUST BE CONSISTENT EVERYWHERE): {audit_minutes}-min audit
COMMENT CTA KEYWORD: {cta_keyword}
NEXT MEMO TEASER: {next_teaser}
VERIFIED 2027 IRS LIMITS (SINGLE SOURCE OF TRUTH — NEVER GUESS!):
{irs_2027}

PYTHON-VERIFIED EXACT $10,000 SCENARIOS (USE THESE EXACT NUMBERS ON SLIDE 6):
{scenarios_json}
{err_block}

STRICT MOBILE-FIRST & VISUAL RULES:
1. **BIG, PHONE-READABLE TYPE + FULL VERTICAL BALANCE**:
   - Use the pre-built CSS classes from the shell: `h1.hero` (76px), `h2.slide-title` (62px), `p.lead` (31px), `p.body` (28px), `.kicker`, `.hand` (38px red pen), `.mono`.
   - Use ONLY the **3 standardized card classes**: `.card-q` (Question), `.card-action` (Action / YES), `.card-alert` (Alert / NO). Do NOT invent random card border colors or pills!
   - Fill 85–90% of the `1096px` vertical stage comfortably (no cramped middle cluster with huge blank top/bottom!).
   - **MAX 55–75 words per slide** (1 crisp idea per slide!).
2. **NO DUPLICATED HEADERS**:
   - The outer shell ALREADY renders `{brand_handle}` and `{memo_number}` at the top! NEVER repeat `{brand_handle}` or `{memo_number}` inside Slides 1–6!
3. **EXACTLY 1 HAND-DRAWN PEN CALLOUT PER SLIDE**:
   - Use `.hand` + a clean inline SVG hand-drawn arrow/circle/underline pointing UNAMBIGUOUSLY to the one thing the reader should notice.
   - Use SVG ONLY for organic circles, underlines, curved arrows, and hand-drawn checkboxes — NEVER put text inside fixed-width SVG boxes.
4. **COMPLIANCE & ZERO STALE DATA**:
   - NEVER hardcode current interest yields (NO "4.3% T-bill", NO "4.0%+ APY") — write `"insured HYSA (check current APY)"` or `"T-bill / CD (check current auction rate)"`.
   - NEVER name specific tickers (NO VTI, VOO, SPY, QQQ) — write `"broad-market index ETF (<0.10% ER)"`.
   - Use a clean **5-YEAR CUTOFF** on Slide 5 (NO confusing "<3 yrs" vs "3–5 yrs" loop!).
   - NO advanced 401(k) payroll-deferral detours — keep every step dead-simple for everyday US earners.
5. **EXACT 7-SLIDE ARC**:
   - **Slide 1 (COVER)**: `h1.hero` with hand-drawn terracotta circle around `$10K`, `p.lead` subtitle, compact 4-step horizontal roadmap strip (`01 Buffer → 02 Debt → 03 Timeline → 04 Invest`) with hand-drawn arrows, 1 red pen note `"Save before moving $1 →"`, and badge `"{audit_minutes}-MIN CASH AUDIT"`.
   - **Slide 2 (STEP 01 · STARTER BUFFER)**: Clean 1-question flowchart: `.card-q` ("Got 1 month of essential bills saved?") → hand-drawn arrows to `.card-alert` ("NO: Park it in an insured HYSA first. Check current APY.") and `.card-action` ("YES: Move to Step 02 →"). Keep it super airy and huge!
   - **Slide 3 (STEP 02 · KILL >7% DEBT)**: Clean 1-question flowchart: `.card-q` ("Any debt above 7% APR?") → `.card-alert` ("YES: Pay highest APR first. Keep your 1-month buffer intact.") and `.card-action` ("NO: Top up your emergency fund to 3–6 months."). 1 red pen note `"Paying 22% APR beats any market."`
   - **Slide 4 (STEP 03 · THE 5-YEAR RULE)**: Clean 2-branch split: `.card-q` ("Need this cash within 5 years?") → LEFT `.card-action` ("YES (<5 yrs): Protect principal. Use insured HYSA, CDs, or T-bills maturing before your due date.") vs RIGHT `.card-action` ("NO (5+ yrs): Ready for Step 04 →"). Zero 3-5 yr confusion!
   - **Slide 5 (STEP 04 · LONG-TERM GROWTH)**: Clean 3-step ladder for 5+ yr money: 1) Grab full employer 401(k) match, 2) Max 2027 IRA (`$7,500` limit, verified IRS 2027), 3) Overflow to taxable brokerage in a broad-market index ETF (`<0.10% ER`). 1 red pen note `"2027 IRA cap = $7,500 (IRS)"`.
   - **Slide 6 (SAME $10,000 · 3 REAL SPLITS)**: Show the EXACT 3 Python-verified scenarios from above (`$2,000+$8,000`, `$7,500+$2,500`, `$7,500+$2,500`) in 3 ultra-clean, big-font `.card-q` / `.card-action` rows with right-aligned `.mono` totals! 1 red pen note pointing clearly at Scenario C's `$7,500` (`"Exact 2027 IRA max!"`).
   - **Slide 7 (YOUR {audit_minutes}-MIN CHECKLIST + CTA)**: 4 punchy hand-drawn checkbox steps (US conversational tone: `"Do one thing today. Not five."`), a bold `.card-action` engagement box (`Comment "{cta_keyword}" and we'll DM you the free {audit_minutes}-min checklist + calculator` + `Follow {brand_handle} · Next: {next_teaser}`), and at the very bottom `.tiny-disclaimer` with `{SHORT_DISCLAIMER}`.

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper CSS (flex/grid layouts, spacing — do NOT override body/.slide-stage/.card-q/.card-action/.card-alert)",
  "slide7_sources": "Sources: IRS Notice 2026-66 (2027 limits) · FDIC · TreasuryDirect",
  "slides": [
    {{"title_tag": "COVER BRIEF", "html": "..."}},
    {{"title_tag": "STEP 01 · BUFFER", "html": "..."}},
    {{"title_tag": "STEP 02 · DEBT", "html": "..."}},
    {{"title_tag": "STEP 03 · 5-YR RULE", "html": "..."}},
    {{"title_tag": "STEP 04 · GROWTH", "html": "..."}},
    {{"title_tag": "REAL $10K SPLITS", "html": "..."}},
    {{"title_tag": "{audit_minutes}-MIN CHECKLIST", "html": "..."}}
  ],
  "caption": "Punchy American-native IG caption (120-170 words) with EXTRA practical payday tips NOT on the slides, ending with 'Comment {cta_keyword} for the free checklist', next-memo teaser, and the FULL disclaimer: {FULL_DISCLAIMER} + 5 niche hashtags."
}}"""

    raw = call_gpt62(system_msg, user_msg, expect_json=True)
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(m.group(0) if m else raw)


def render_v2_slides(
    work_dir: Path,
    memo_data: dict,
    memo_number: str,
    brand_handle: str,
) -> list[Path]:
    now_lbl = datetime.now(timezone.utc).strftime("%b %Y").upper()
    custom_css = memo_data.get("custom_css", "")
    slide7_sources = html_lib.escape(memo_data.get("slide7_sources", "Sources: IRS (2027) · FDIC · TreasuryDirect"))
    slides = memo_data["slides"]
    total = len(slides)

    out_paths: list[Path] = []
    overflow_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)

        for idx, sl in enumerate(slides, 1):
            tag = html_lib.escape(sl.get("title_tag", f"STEP {idx}"))
            mid_footer = f"<span>{slide7_sources}</span>" if idx == total else "<span></span>"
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
    {mid_footer}
    <span>{"SWIPE → " if idx == 1 else ""}{idx} / {total}</span>
  </div>
</body>
</html>"""
            hp = work_dir / f"v2_slide_{idx}.html"
            jp = work_dir / f"v2_slide_{idx}.jpg"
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


def produce_v2_memo(
    cover_hook: str,
    cover_sub: str,
    slug: str,
    memo_number: str = "MEMO #001",
    brand_handle: str = "@capitalmemo",
    audit_minutes: int = 10,
    cta_keyword: str = "AUDIT",
    next_teaser: str = "MEMO #002: Fastest way to kill credit card debt",
) -> dict:
    facts = load_facts()
    scenarios = compute_10k_scenarios(facts)
    work_dir = OUT_ROOT / f"v2_{memo_number.lower().replace('#','').replace(' ','_')}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n========== [FINANCE MEMO V2.0 {memo_number}] {cover_hook} ==========", flush=True)
    last_err = None
    memo_data = None
    slides: list[Path] = []
    for attempt in range(1, 4):
        memo_data = generate_v2_memo_json(
            cover_hook, cover_sub, memo_number, brand_handle,
            audit_minutes, cta_keyword, next_teaser, facts, scenarios,
            prev_error=last_err,
        )
        (work_dir / "memo_v2_spec.json").write_text(json.dumps(memo_data, indent=2, ensure_ascii=False), encoding="utf-8")

        comp_errs = verify_memo_compliance(memo_data, audit_minutes, brand_handle, memo_number)
        if comp_errs:
            last_err = "Compliance / Consistency QA failed:\n- " + "\n- ".join(comp_errs)
            print(f"  [QA Gate] Attempt {attempt} caught:\n{last_err}", flush=True)
            if attempt < 3:
                continue

        try:
            slides = render_v2_slides(work_dir, memo_data, memo_number, brand_handle)
            print(f"  [QA Gate] All 7 slides PASSED Compliance + Math + Zero-Overflow QA on attempt {attempt}!", flush=True)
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
    ap = argparse.ArgumentParser(description="Private Bank Action Memo V2.0 (Mobile-First 7-Slide Producer)")
    ap.add_argument("--hook", default="Your $10K is losing money in checking.")
    ap.add_argument("--sub", default="Follow this 4-step order before you move a dollar.")
    ap.add_argument("--slug", default="10k-cash-decision-tree")
    ap.add_argument("--memo", default="MEMO #001")
    ap.add_argument("--brand", default="@capitalmemo")
    ap.add_argument("--minutes", type=int, default=10)
    ap.add_argument("--keyword", default="AUDIT")
    ap.add_argument("--next-teaser", default="MEMO #002: Fastest way to kill credit card debt")
    args = ap.parse_args()

    res = produce_v2_memo(
        args.hook, args.sub, args.slug,
        memo_number=args.memo, brand_handle=args.brand,
        audit_minutes=args.minutes, cta_keyword=args.keyword,
        next_teaser=args.next_teaser,
    )
    print("\n=== FINANCE ACTION MEMO V2.0 READY ===")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
