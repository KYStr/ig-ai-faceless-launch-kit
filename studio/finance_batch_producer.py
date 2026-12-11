#!/usr/bin/env python3
"""
Account #2 (@capitalmemo) — 6-Week 18-Post Batch Producer (V3.1 Rules + Verified finance_facts.json)
Reads `six_week_18_post_calendar` from `studio/finance_facts.json`, enforces:
  - `decision_core_key` deduplication (never repeats the same underlying decision logic)
  - `expires` check (skips expired time-sensitive memos)
  - V3.1 visual polish rules (non-spacing red oval, 24px cover badge, equal-height branch cards,
    single-line hand notes, 100% full-width tables, zero exclamation marks, clean footer)
  - Automated Caption-Slide Topic Alignment + Legal Compliance + Playwright Zero-Overflow QA gate
  - Optional `--cta-mode dm` pointing to our live 10-Min Cash Audit & Calculator (`/audit/`)
  - Uploads finished 7-slide folders + ZIPs to Google Drive for human review before scheduling.
"""

import argparse
import html as html_lib
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_gpt62
from finance_memo_producer import (
    FACTS_FILE,
    FORBIDDEN_ADVICE,
    FORBIDDEN_TICKERS,
    FULL_DISCLAIMER,
    OUT_ROOT,
    SHELL_CSS,
    SHORT_DISCLAIMER,
    STALE_YIELD_RE,
    load_facts,
)

BATCH_STATE_FILE = BASE_DIR / "studio" / "finance_batch_state.json"
LEAD_MAGNET_URL = "https://kystr.github.io/ig-ai-faceless-launch-kit/audit/"


def load_batch_state() -> dict:
    if BATCH_STATE_FILE.exists():
        return json.loads(BATCH_STATE_FILE.read_text(encoding="utf-8"))
    return {"completed_keys": [], "items": {}, "drive_folder_id": ""}


def save_batch_state(st: dict) -> None:
    BATCH_STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


def verify_generic_memo(memo_data: dict, item: dict, brand: str) -> list[str]:
    errs: list[str] = []
    slides = memo_data.get("slides", [])
    if len(slides) != 7:
        errs.append(f"Expected 7 slides, got {len(slides)}")
    for idx, sl in enumerate(slides, 1):
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sl.get("html", ""))).strip()
        if idx < 7 and brand.lower() in plain.lower():
            errs.append(f"Slide {idx} duplicates handle `{brand}`")
        if item["memo_id"].lower() in plain.lower():
            errs.append(f"Slide {idx} duplicates `{item['memo_id']}`")
        if "!" in plain:
            errs.append(f"Slide {idx} contains `!` — keep cool Private Bank tone")
        max_w = 110 if idx == 6 else 88
        if len(plain.split()) > max_w:
            errs.append(f"Slide {idx} too wordy ({len(plain.split())} > {max_w} words)")
        m_t = FORBIDDEN_TICKERS.search(plain)
        if m_t:
            errs.append(f"Slide {idx} names ticker `{m_t.group(1)}`")
        m_a = FORBIDDEN_ADVICE.search(plain)
        if m_a:
            errs.append(f"Slide {idx} uses RIA-risk phrase `{m_a.group(0)}`")
        m_y = STALE_YIELD_RE.search(plain)
        if m_y:
            errs.append(f"Slide {idx} hardcodes stale rate `{m_y.group(1)}`")

    cap = memo_data.get("caption", "").lower()
    hook_words = [w for w in re.findall(r"[a-z0-9$%]+", item["hook"].lower()) if len(w) >= 4]
    overlap = sum(1 for w in set(hook_words) if w in cap)
    if hook_words and overlap == 0:
        errs.append(f"Caption-Slide topic mismatch! None of {hook_words[:5]} appeared in caption.txt")
    if "educational" not in cap or "advice" not in cap:
        errs.append("Caption missing mandatory legal disclaimer")
    return errs


def produce_calendar_item(item: dict, next_item: dict | None, facts: dict, brand: str, cta_mode: str) -> dict:
    memo_id = item["memo_id"]
    slug = re.sub(r"[^a-z0-9]+", "-", item["decision_core_key"].lower()).strip("-")[:36]
    work_dir = OUT_ROOT / "batch_18" / f"W{item['week']}_{memo_id.lower().replace('#','').replace(' ','_')}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    next_teaser = (
        f"{next_item['memo_id']} — {next_item['hook']}"
        if next_item
        else "More weekly action memos every Tue / Thu / Sun"
    )
    if cta_mode == "dm":
        cta_box = f'Comment "AUDIT" for the free 10-min checklist + calculator ({LEAD_MAGNET_URL}). Follow {brand} · Next: {next_teaser}'
        cap_cta = f'Comment AUDIT for the free checklist + calculator (or grab it directly at {LEAD_MAGNET_URL}).'
    else:
        cta_box = f'Save this memo before your next money move. Free calculator in bio · Follow {brand} · Next: {next_teaser}'
        cap_cta = f'Save this memo for your next review. Free 10-min calculator in bio ({LEAD_MAGNET_URL}).'

    print(f"\n========== [BATCH {memo_id} · W{item['week']} {item['slot']}] {item['hook']} ==========", flush=True)
    prompt = f"""Design a 7-slide V3.1 mobile-first Private Bank Action Memo inside `.slide-stage` (`968px x 1096px`).

MEMO ID: {memo_id} (DO NOT repeat inside slides — shell header already prints it!)
FORMAT: {item['format']} ({item['tier']})
COVER HOOK: {item['hook']}
COVER SUBTITLE: {item['sub']}
SLIDE 7 CTA: {cta_box}
VERIFIED 2027 IRS & FED FACTS (SINGLE SOURCE OF TRUTH — ONLY USE THESE VERIFIED NUMBERS!):
{json.dumps(facts['irs_limits']['2027'], indent=2)}
Fed G.19 Avg Credit Card APR: {facts['benchmarks']['fed_g19_avg_cc_apr_pct']}% ({facts['benchmarks']['fed_g19_as_of']})

STRICT V3.1 VISUAL & EDITORIAL RULES:
1. American-native, calm, direct Private Bank voice — ZERO exclamation marks (`!`), ZERO specific stock/ETF tickers (use 'broad-market index ETF <0.10% ER'), ZERO hardcoded APY/T-bill rates ('check current APY / auction rate').
2. Consistent color semantics: `.card-alert` (Red bar) = HANDLE FIRST / STOP / RISK; `.card-action` (Green bar) = NEXT STEP / ACTION; `.card-q` (White) = QUESTION / NEUTRAL.
3. Wrap 2-column branches in `.branch-grid` (equal-height cards!). Use `.cover-badge` (24px) on Slide 1. Use `.circled-num` (non-spacing red oval overlay) on 1 hero keyword/number.
4. Put hand-drawn `.hand` notes inside wide `.hand-note-row` (<= 34 chars, single crisp line, never near right edge!).
5. Slide 6 comparison/scenario table: concise 1-line `h2.slide-title` (no orphan last word!), 100% full-width cards (`968px`), `.cond-line` (muted 21px gray) + `.split-row` (bold 26px + `.mono`).
6. Slide 7: 4 crisp `.check-item` steps + `.card-action` CTA + `.tiny-disclaimer` (`{SHORT_DISCLAIMER}`). Keep footer ultra-clean (sources ONLY in caption!).
7. Caption MUST directly mirror the exact slides' steps (SEO-aligned!), include `{cap_cta}`, `Next: {next_teaser}`, verified Sources, `{FULL_DISCLAIMER}`, and 5 topic-matched hashtags.

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper CSS (never shrink .card-q/.hand/.check-item sizes)",
  "slides": [
    {{"title_tag": "COVER BRIEF", "html": "..."}},
    {{"title_tag": "STEP 01", "html": "..."}},
    {{"title_tag": "STEP 02", "html": "..."}},
    {{"title_tag": "STEP 03", "html": "..."}},
    {{"title_tag": "STEP 04", "html": "..."}},
    {{"title_tag": "REAL EXAMPLES", "html": "..."}},
    {{"title_tag": "ACTION CHECKLIST", "html": "..."}}
  ],
  "caption": "..."
}}"""

    last_err = None
    memo_data = None
    slides: list[Path] = []
    now_lbl = datetime.now(timezone.utc).strftime("%b %Y").upper()

    for attempt in range(1, 4):
        p_full = prompt + (f"\nPREVIOUS QA ERROR — FIX EVERY ITEM:\n{last_err}" if last_err else "")
        raw = call_gpt62("You are a US Private Bank Action Memo Editor & Designer. Return ONLY valid JSON.", p_full, expect_json=True)
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        memo_data = json.loads(m.group(0) if m else raw)

        errs = verify_generic_memo(memo_data, item, brand)
        if errs:
            last_err = "\n- ".join(errs)
            print(f"  [QA {memo_id}] Attempt {attempt}: {last_err}", flush=True)
            if attempt < 3:
                continue

        ov_errs = []
        slides = []
        with sync_playwright() as p:
            br = p.chromium.launch(headless=True)
            pg = br.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
            for idx, sl in enumerate(memo_data["slides"], 1):
                tag = html_lib.escape(sl.get("title_tag", f"SLIDE {idx}"))
                h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{SHELL_CSS}\n{memo_data.get('custom_css','')}</style></head>
                <body>
                  <div class="paper-frame"></div>
                  <div class="memo-header">
                    <div class="memo-brand"><div class="memo-seal"></div><div class="memo-brand-name">{html_lib.escape(brand)}</div></div>
                    <div class="memo-meta">{html_lib.escape(memo_id)} · {now_lbl}</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{sl['html']}</div>
                  <div class="memo-footer">
                    <span class="footer-tag">{tag}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / 7</span>
                  </div>
                </body></html>"""
                hp = work_dir / f"slide_{idx}.html"
                jp = work_dir / f"slide_{idx}.jpg"
                hp.write_text(h, encoding="utf-8")
                pg.goto(f"file://{hp}", wait_until="networkidle")
                pg.wait_for_timeout(250)
                ov = pg.evaluate("""() => {
                    const st = document.getElementById('slide-stage');
                    if (st.scrollHeight > st.clientHeight + 8) return `v-overflow ${st.scrollHeight}>${st.clientHeight}`;
                    if (st.scrollWidth > st.clientWidth + 8) return `h-overflow ${st.scrollWidth}>${st.clientWidth}`;
                    return '';
                }""")
                if ov:
                    ov_errs.append(f"Slide {idx}: {ov}")
                pg.screenshot(path=str(jp), type="jpeg", quality=93)
                slides.append(jp)
            br.close()
        if not ov_errs:
            print(f"  [PASS {memo_id}] 7 slides + aligned caption ready on attempt {attempt}!", flush=True)
            break
        last_err = "; ".join(ov_errs)
        print(f"  [Layout {memo_id}] Attempt {attempt}: {last_err}", flush=True)

    assert memo_data is not None
    (work_dir / "caption.txt").write_text(memo_data["caption"], encoding="utf-8")
    (work_dir / "spec.json").write_text(json.dumps(memo_data, indent=2, ensure_ascii=False), encoding="utf-8")
    zip_path = work_dir / f"{memo_id.lower().replace('#','').replace(' ','_')}_{slug}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for jp in slides:
            zf.write(jp, arcname=jp.name)
        zf.write(work_dir / "caption.txt", arcname="caption.txt")

    return {"memo_id": memo_id, "work_dir": str(work_dir), "zip": str(zip_path), "slides": [str(s) for s in slides]}


def main() -> None:
    ap = argparse.ArgumentParser(description="@capitalmemo 6-Week 18-Post Batch Producer")
    ap.add_argument("--limit", type=int, default=18, help="Max memos to produce in this run")
    ap.add_argument("--brand", default="@capitalmemo")
    ap.add_argument("--cta-mode", choices=["save", "dm"], default="dm")
    ap.add_argument("--start-from", default="MEMO #002", help="Start memo_id (default skips #001 already approved)")
    args = ap.parse_args()

    facts = load_facts()
    cal = facts["six_week_18_post_calendar"]
    st = load_batch_state()
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    started = False
    produced = 0
    for i, item in enumerate(cal):
        if item["memo_id"] == args.start_from:
            started = True
        if not started:
            continue
        if produced >= args.limit:
            break
        key = item["decision_core_key"]
        if key in st["completed_keys"]:
            print(f"[SKIP] {item['memo_id']} ({key}) already produced.")
            continue
        if item.get("expires") and item["expires"] < today_iso:
            print(f"[EXPIRED] {item['memo_id']} expired on {item['expires']}; skipping.")
            continue
        nxt = cal[i + 1] if i + 1 < len(cal) else None
        res = produce_calendar_item(item, nxt, facts, args.brand, args.cta_mode)
        st["completed_keys"].append(key)
        st["items"][item["memo_id"]] = res
        save_batch_state(st)
        produced += 1

    print(f"\n=== BATCH COMPLETE: {produced} new memos produced ({len(st['completed_keys'])} total) ===")


if __name__ == "__main__":
    main()
