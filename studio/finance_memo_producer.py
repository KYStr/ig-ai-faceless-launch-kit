#!/usr/bin/env python3
"""
Account #2 (Private Bank Action Memo) — gpt-6.2-sol Powered 5-Slide PPT Carousel Producer
Visual Aesthetic:
  - Quiet Wealth / Private Bank Research Memo on warm ivory archival paper (#F6F3EB)
  - Deep Forest Green (#0F3D2E), Charcoal Ink (#1A1F1C), Muted Brass (#B58938), Action Crimson (#B83B2B)
  - Editorial Hand-Drawn Pen Accents (organic SVG underlines, circled numbers, sketchy branch arrows,
    highlighter sweeps, hand-drawn checkboxes) — like a senior portfolio manager annotated the memo in pen.
  - Iron Shell guarantees crisp 1080x1350 framing, top memo header, bottom pagination/source footer,
    and mandatory legal disclaimer on Slide 5.
  - Creative body of every slide is bespoke HTML/SVG designed by `gpt-6.2-sol`!
  - Includes Playwright bounding-box overflow self-check before finalizing.
"""

import argparse
import html as html_lib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_gpt62

OUT_ROOT = BASE_DIR / "studio" / "finance_memo_output"

DISCLAIMER_TEXT = (
    "DISCLAIMER: For educational & research framework purposes only — not personalized financial, "
    "tax, or investment advice. Conduct your own due diligence or consult a licensed fiduciary."
)

# 6-Axis Infinite Evergreen Topic Engine (for zero-news days!)
INFINITE_TOPIC_PILLARS = {
    "dollar_decision_tree": "Exact step-by-step capital deployment flowchart for a specific cash amount ($1K, $5K, $10K, $25K, $50K, $100K) and reader profile",
    "life_event_playbook": "Actionable financial checklist for a major life event (job switch, bonus, layoff 72-hr triage, first home, marriage, freelance launch)",
    "calendar_money_audit": "Repeatable 15-minute audit checklist (monthly subscription purge, quarterly rebalance, year-end tax-loss harvesting, cash yield audit)",
    "a_vs_b_matrix": "Math-backed IF/THEN decision matrix comparing two concrete choices (pay off mortgage vs S&P 500, HYSA vs T-Bills, Roth vs Traditional, rent vs buy)",
    "risk_stress_test": "Portfolio defense & crash-response playbook (single-stock >15% trim rules, -20% market drawdown buy ladder, inflation hedge audit)",
    "evergreen_filing_skill": "5-minute balance sheet / moat audit framework readers can apply to any stock (FCF yield, ROIC vs WACC, Debt/EBITDA red flags)",
}


SHELL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,700;1,6..72,500&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@500;700&family=Caveat:wght@600;700&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1080px;
  height: 1350px;
  overflow: hidden;
  background-color: #F6F3EB;
  background-image:
    radial-gradient(rgba(15, 61, 46, 0.045) 1px, transparent 1px),
    linear-gradient(180deg, #FAF8F2 0%, #F4EFE4 100%);
  background-size: 24px 24px, 100% 100%;
  color: #1A1F1C;
  font-family: 'Plus Jakarta Sans', 'DejaVu Sans', system-ui, sans-serif;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 50px 58px 44px 58px;
  position: relative;
}
/* Subtle archival border inset */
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
  border-bottom: 2px solid #0F3D2E;
  padding-bottom: 16px;
  z-index: 2;
}
.memo-brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.memo-seal {
  width: 14px;
  height: 14px;
  background: #0F3D2E;
  border-radius: 2px;
  transform: rotate(45deg);
}
.memo-brand-name {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 26px;
  font-weight: 700;
  color: #0F3D2E;
  letter-spacing: -0.01em;
}
.memo-meta {
  font-family: 'JetBrains Mono', monospace;
  font-size: 18px;
  font-weight: 700;
  color: #4A5A53;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.slide-stage {
  position: relative;
  width: 964px;
  height: 1085px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 12px 0;
  z-index: 2;
}
.memo-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1.5px solid rgba(15, 61, 46, 0.25);
  padding-top: 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 17px;
  color: #4A5A53;
  z-index: 2;
}
.footer-tag {
  font-weight: 700;
  color: #0F3D2E;
}
.serif { font-family: 'Newsreader', Georgia, serif; }
.mono { font-family: 'JetBrains Mono', monospace; }
.hand { font-family: 'Caveat', cursive; }
.hl-gold {
  background: linear-gradient(180deg, transparent 52%, rgba(218, 178, 76, 0.38) 52%, rgba(218, 178, 76, 0.38) 92%, transparent 92%);
  padding: 0 4px;
}
.hl-green {
  background: linear-gradient(180deg, transparent 52%, rgba(15, 61, 46, 0.14) 52%, rgba(15, 61, 46, 0.14) 92%, transparent 92%);
  padding: 0 4px;
}
.disclaimer-box {
  margin-top: 16px;
  padding: 12px 16px;
  background: rgba(15, 61, 46, 0.05);
  border-left: 3px solid #6B7B74;
  font-size: 15px;
  line-height: 1.38;
  color: #4A5A53;
}
"""


def generate_memo_slides_json(
    topic: str,
    memo_number: str = "MEMO #001",
    brand_handle: str = "@capitalmemo",
    pillar: str = "dollar_decision_tree",
    prev_error: str | None = None,
) -> dict:
    """Use gpt-6.2-sol to design a bespoke 5-slide Private Bank + Hand-Drawn Sketch Action Memo."""
    err_block = f"\nPREVIOUS LAYOUT CHECK ERROR — FIX THIS IMMEDIATELY:\n{prev_error}\n" if prev_error else ""
    system_msg = (
        "You are the Chief Investment Editor & Visual Designer of an elite Private Bank Research Memo "
        "Instagram channel (Quiet Wealth editorial paper aesthetic + hand-drawn pen annotations). "
        "Every post MUST be action-first (decision trees, IF/THEN rules, exact numeric thresholds, "
        "concrete checkboxes — NEVER vague generic advice). "
        "Return ONLY valid raw JSON."
    )

    user_msg = f"""Design a 5-slide Instagram PPT Action Memo (each slide's `.slide-stage` is EXACTLY 964px wide × 1085px tall!).

TOPIC: {topic}
MEMO ID: {memo_number}
BRAND: {brand_handle}
PILLAR: {pillar}
{err_block}

VISUAL & EDITORIAL RULES (STRICT):
1. Palette:
   - Ivory paper background is ALREADY provided by the shell (`#F6F3EB`). Build crisp cards on `#FFFFFF` or `#FAF8F2` with thin `1.5px solid rgba(15,61,46,0.22)` borders and subtle shadows.
   - Primary Ink: Deep Forest Green (`#0F3D2E`) & Charcoal (`#1A1F1C`).
   - Action / Risk Accent: Terracotta Crimson (`#B83B2B`) for warnings/NO branches; Muted Brass Gold (`#B58938`) for highlights; Sage Green (`#1E6B52`) for YES/Action steps.
2. Hand-Drawn Editorial Pen Accents (CRITICAL — DO NOT SKIP!):
   - Use `.hand` (`Caveat` cursive font, 28-36px, rotated `-2deg` to `2deg`, color `#B83B2B` or `#0F3D2E`) for margin annotations like `"Start here ↓"`, `"Most people skip this!"`, `"Free 7%+ risk-free return!"`.
   - Include clean inline SVG hand-drawn elements: organic slightly-wobbly underlines (`<path d="M2 8 Q 90 2, 180 7" stroke="#B58938" stroke-width="4" fill="none" stroke-linecap="round"/>`), hand-drawn curved arrows pointing between flowchart boxes, circled key numbers, and hand-drawn checkboxes!
   - NEVER put text inside fixed-width SVG `<rect>` pills — ALWAYS use HTML Flexbox boxes for text/nodes, and use SVG ONLY for arrows, underlines, circles, brackets, and small icons!
3. Typography & Layout Density (Zero Overflow!):
   - Every slide's content MUST fit comfortably inside `964px × 1085px` with breathing room (target height <= 1020px so nothing clips!).
   - Headlines: `.serif` (`Newsreader`), `48px–62px`, bold, dark forest green `#0F3D2E`.
   - Body text: `22px–26px`, crisp readable contrast.
   - Numbers / Thresholds: `.mono` (`JetBrains Mono`), bold.
4. 5-Slide Narrative Arc (Action-First!):
   - **Slide 1 (Cover Hook + Visual Mini-Map)**: Bold serif title, hand-drawn circled `$10,000` (or key number), a punchy 1-line subtitle, a crisp visual preview of the 4-tier decision path (compact flowchart preview with hand-drawn curved arrows + margin pen note `"Save this before moving a dollar →"`), and an Action Status badge (`ACTION FRAMEWORK · 5-MIN AUDIT`).
   - **Slide 2 (Step 1 & 2 — The Decision Tree Part 1: Defense & High-Interest Debt)**: True visual flowchart with YES / NO branches, exact numeric thresholds (e.g., `3–6 Months Expenses` in `4.0%+ HYSA`, `>7% APR Debt`), hand-drawn SVG connecting arrows between nodes, and a bottom `ACTION BOX` telling the reader exactly what to execute first.
   - **Slide 3 (Step 3 & 4 — The Decision Tree Part 2: Horizon & Wealth Compounding)**: Visual split branch (`Need cash in <3 yrs?` → T-Bills / CDs vs `3+ yr horizon?` → Tax-Advantaged IRA/401k + Low-Cost Index ETFs), showing exact fee/yield numbers (`0.03% ER`, `~4.3% T-Bill`), with hand-drawn pen callouts.
   - **Slide 4 (Real-World Allocation Blueprint — 3 Reader Scenarios)**: Clean 3-row comparative table/cards showing exact dollar splits for 3 real profiles (e.g., *Scenario A: Has Credit Card Debt*, *Scenario B: Debt-Free + No Safety Net*, *Scenario C: Safety Net Full → Growth Mode*) with exact `$` amounts adding up to `$10,000`!
   - **Slide 5 (The 15-Minute Execution Checklist + Mandatory Disclaimer)**: 5 concrete `☐` checkbox items the reader can literally complete today, a Save/Bookmark CTA for `{brand_handle}`, AND a clean `.disclaimer-box` at the bottom containing the exact disclaimer text: `{DISCLAIMER_TEXT}`.

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Additional CSS classes used across the 5 slides (do NOT redefine body/.slide-stage/.memo-header/.memo-footer)",
  "footer_source": "Short citation label, e.g. 'Framework: Vanguard / Federal Reserve H.15 Benchmarks'",
  "slides": [
    {{"title_tag": "COVER BRIEF", "html": "<div ...>...</div>"}},
    {{"title_tag": "DECISION TREE · PART 1", "html": "<div ...>...</div>"}},
    {{"title_tag": "DECISION TREE · PART 2", "html": "<div ...>...</div>"}},
    {{"title_tag": "EXACT DOLLAR SPLITS", "html": "<div ...>...</div>"}},
    {{"title_tag": "ACTION CHECKLIST", "html": "<div ...>...</div>"}}
  ],
  "caption": "COMPLEMENTARY Instagram caption (130-190 words) giving EXTRA practical steps NOT printed on the slides (e.g. exact questions to check on your bank statement, how to automate transfers on payday, and 1 contrarian rule), ending with Save CTA + the exact legal disclaimer + 5 niche hashtags."
}}"""

    raw = call_gpt62(system_msg, user_msg, expect_json=True)
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(m.group(0) if m else raw)


def render_and_check_slides(
    work_dir: Path,
    memo_data: dict,
    memo_number: str,
    brand_handle: str,
) -> list[Path]:
    """Assemble each slide into the Private Bank Iron Shell, render 1080x1350 JPGs, and verify zero overflow."""
    now_lbl = datetime.now(timezone.utc).strftime("%b %Y").upper()
    custom_css = memo_data.get("custom_css", "")
    footer_source = html_lib.escape(memo_data.get("footer_source", "Research Action Framework"))
    slides = memo_data["slides"]
    assert len(slides) == 5, f"Expected 5 slides, got {len(slides)}"

    out_paths: list[Path] = []
    overflow_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)

        for idx, sl in enumerate(slides, 1):
            tag = html_lib.escape(sl.get("title_tag", f"SECTION {idx}"))
            body_html = sl["html"]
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
    {body_html}
  </div>
  <div class="memo-footer">
    <span class="footer-tag">{tag}</span>
    <span>{footer_source}</span>
    <span>{"SWIPE → " if idx == 1 else ""}{idx} / 5</span>
  </div>
</body>
</html>"""
            hp = work_dir / f"memo_slide_{idx}.html"
            jp = work_dir / f"memo_slide_{idx}.jpg"
            hp.write_text(full_html, encoding="utf-8")
            page.goto(f"file://{hp}", wait_until="networkidle")
            page.wait_for_timeout(350)

            # Playwright overflow self-check on #slide-stage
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
                        issues.push(`element clips right edge: ${(el.innerText||'').slice(0,30)}`);
                        break;
                    }
                    if (er.bottom > r.bottom + 10) {
                        issues.push(`element clips bottom edge: ${(el.innerText||'').slice(0,30)}`);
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
        raise RuntimeError("Slide layout overflow detected:\n- " + "\n- ".join(overflow_errors))
    return out_paths


def produce_finance_memo(
    topic: str,
    slug: str,
    memo_number: str = "MEMO #001",
    brand_handle: str = "@capitalmemo",
    pillar: str = "dollar_decision_tree",
) -> dict:
    work_dir = OUT_ROOT / f"{memo_number.lower().replace('#','').replace(' ','_')}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n========== [FINANCE MEMO {memo_number}] {topic} ==========", flush=True)
    last_err = None
    memo_data = None
    slides: list[Path] = []
    for attempt in range(1, 3):
        memo_data = generate_memo_slides_json(
            topic, memo_number=memo_number, brand_handle=brand_handle, pillar=pillar, prev_error=last_err
        )
        (work_dir / "memo_spec.json").write_text(json.dumps(memo_data, indent=2, ensure_ascii=False), encoding="utf-8")
        try:
            slides = render_and_check_slides(work_dir, memo_data, memo_number, brand_handle)
            print(f"  [Self-Check] All 5 slides PASSED zero-overflow QA on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [Self-Check] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 2:
                print("  [Warn] Keeping attempt 2 output for manual review.", flush=True)

    assert memo_data is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(memo_data["caption"], encoding="utf-8")
    return {
        "work_dir": str(work_dir),
        "slides": [str(s) for s in slides],
        "caption_file": str(cap_path),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Private Bank + Hand-Drawn Action Memo Carousel Producer")
    ap.add_argument("--topic", required=True, help="Action memo topic/title")
    ap.add_argument("--slug", default="", help="Short output folder slug")
    ap.add_argument("--memo", default="MEMO #001", help="Memo serial label")
    ap.add_argument("--brand", default="@capitalmemo", help="IG handle shown on header")
    ap.add_argument("--pillar", default="dollar_decision_tree", choices=list(INFINITE_TOPIC_PILLARS.keys()))
    args = ap.parse_args()

    slug = args.slug.strip() or re.sub(r"[^a-z0-9]+", "-", args.topic.lower()).strip("-")[:32] or "memo"
    res = produce_finance_memo(args.topic, slug, memo_number=args.memo, brand_handle=args.brand, pillar=args.pillar)
    print("\n=== FINANCE ACTION MEMO READY ===")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
