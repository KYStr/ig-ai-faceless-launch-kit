#!/usr/bin/env python3
"""
Account #3 (Health & Fitness — @pheasyque Style) — Anatomical Sports-Science Carousel Producer
Visual Signature:
  - Clean Editorial Sports-Science / Anatomical Diagram aesthetic on crisp warm-lab canvas (#F6F7F9)
  - Uses `gpt-image-2.6-flare` to generate bespoke, ZERO-TEXT studio anatomical / biomechanical illustrations
    (target muscle highlighted in Crimson #E63946, secondary muscles in Warm Amber #E9963A, clean slate linework)
  - `gpt-6.2-sol` + Playwright overlays razor-sharp mobile-readable form cues, `AVOID ✕` vs `DO THIS ✓`
    comparisons, biomechanics specs, and real peer-reviewed sports-science citations!
  - Automated Playwright zero-overflow & readability QA gate.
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
from media_fetcher import generate_l2_openai_image

OUT_ROOT = BASE_DIR / "studio" / "health_pheasyque_output"

SHELL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1080px;
  height: 1350px;
  overflow: hidden;
  background: linear-gradient(180deg, #F8F9FB 0%, #EFF2F6 100%);
  color: #141923;
  font-family: 'Plus Jakarta Sans', 'DejaVu Sans', system-ui, sans-serif;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 44px 52px 40px 52px;
  position: relative;
}
.lab-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 2.5px solid #141923;
  padding-bottom: 14px;
}
.lab-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: 'Space Grotesk', sans-serif;
  font-size: 28px;
  font-weight: 700;
  color: #141923;
}
.lab-dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #E63946;
}
.lab-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  color: #4B5565;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
.slide-stage {
  position: relative;
  width: 976px;
  height: 1110px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 26px;
  padding: 12px 0;
}
.lab-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1.5px solid rgba(20, 25, 35, 0.20);
  padding-top: 12px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 19px;
  color: #4B5565;
}
.footer-cat { font-weight: 700; color: #141923; }
h1.hero {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 72px;
  line-height: 1.05;
  font-weight: 700;
  color: #141923;
  letter-spacing: -0.025em;
}
h2.title {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 56px;
  line-height: 1.08;
  font-weight: 700;
  color: #141923;
  letter-spacing: -0.02em;
}
p.lead { font-size: 30px; line-height: 1.35; color: #364152; font-weight: 500; }
.art-frame {
  width: 100%;
  border-radius: 20px;
  overflow: hidden;
  border: 2px solid rgba(20, 25, 35, 0.14);
  background: #FFFFFF;
  box-shadow: 0 14px 36px rgba(20, 25, 35, 0.08);
  position: relative;
}
.art-frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.cmp-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 22px;
  align-items: stretch;
}
.card-bad {
  background: #FFF5F5;
  border: 1.5px solid rgba(230, 57, 70, 0.28);
  border-top: 7px solid #E63946;
  border-radius: 16px;
  padding: 24px 26px;
  font-size: 26px;
  line-height: 1.36;
}
.card-good {
  background: #F2FBF7;
  border: 1.5px solid rgba(21, 128, 61, 0.28);
  border-top: 7px solid #15803D;
  border-radius: 16px;
  padding: 24px 26px;
  font-size: 26px;
  line-height: 1.36;
}
.card-lab {
  background: #FFFFFF;
  border: 1.5px solid rgba(20, 25, 35, 0.16);
  border-left: 8px solid #141923;
  border-radius: 14px;
  padding: 24px 28px;
  font-size: 27px;
  line-height: 1.38;
  box-shadow: 0 6px 18px rgba(20, 25, 35, 0.04);
}
.badge-bad {
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  color: #E63946;
  margin-bottom: 10px;
  text-transform: uppercase;
}
.badge-good {
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px;
  font-weight: 700;
  color: #15803D;
  margin-bottom: 10px;
  text-transform: uppercase;
}
.mono { font-family: 'JetBrains Mono', monospace; }
.accent-red { color: #E63946; }
.accent-green { color: #15803D; }
"""


def generate_health_carousel(topic: str, slug: str, brand: str = "@biomechlab") -> dict:
    work_dir = OUT_ROOT / slug
    work_dir.mkdir(parents=True, exist_ok=True)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")

    print(f"\n========== [ACCOUNT #3 HEALTH (@pheasyque style)] {topic} ==========", flush=True)

    # 1. Generate 2 bespoke ZERO-TEXT anatomical sports-science editorial illustrations!
    art1 = work_dir / "anatomy_hero.jpg"
    art2 = work_dir / "anatomy_angles.jpg"
    if not art1.exists():
        generate_l2_openai_image(
            "Clean flat-shaded modern sports-science anatomical illustration of an athletic human upper body "
            "performing a dumbbell lateral raise, white clean medical studio background, crisp dark slate ink outlines "
            "(Pheasyque editorial infographic illustration style), lateral deltoid muscle highlighted in vibrant crimson red "
            "and upper trapezius highlighted in soft amber, clean geometric vector-like shading, ZERO text, ZERO labels, "
            "ZERO letters, ZERO numbers anywhere in the image",
            art1,
            model=img_model,
            orientation="landscape",
        )
    if not art2.exists():
        generate_l2_openai_image(
            "Clean modern sports-science anatomical top-down shoulder biomechanics diagram of an athletic person "
            "holding dumbbells angled slightly 30 degrees forward in the scapular plane, crisp white studio background, "
            "clean slate linework with glowing crimson red side deltoid muscle highlight, editorial fitness textbook illustration "
            "style, ZERO text, ZERO letters, ZERO numbers, ZERO watermarks anywhere in the image",
            art2,
            model=img_model,
            orientation="landscape",
        )

    # 2. Ask gpt-6.2-sol to build the 5-slide mobile-first sports-science carousel
    prompt = f"""Design a 5-slide mobile-first Instagram Sports-Science & Anatomy Carousel (in the iconic @pheasyque educational illustration style) inside `.slide-stage` (`976px x 1110px`).

TOPIC: {topic}
BRAND: {brand}
AVAILABLE LOCAL IMAGES IN WORK_DIR (ZERO TEXT INSIDE ART — YOU ADD CLEAN HTML LABELS/CALLOUTS!):
- `anatomy_hero.jpg` (Athletic upper-body dumbbell lateral raise with crimson side-delt & amber upper-trap highlights)
- `anatomy_angles.jpg` (Scapular-plane 30-degree forward angle shoulder biomechanics illustration)

STRICT VISUAL & EDITORIAL RULES:
1. Mobile-First Readability: Big clean headlines (`h1.hero` 72px, `h2.title` 56px), body >= 26px, MAX 65-80 words per slide!
2. Do NOT duplicate `{brand}` inside Slides 1-4 (outer shell already has header & footer).
3. Use `.cmp-grid` (equal-height 2 columns) with `.card-bad` (AVOID ✕) and `.card-good` (DO THIS ✓) for crisp visual contrasts.
4. Keep every slide grounded in real exercise biomechanics (scapular plane 20-30 deg forward, neutral/slight pinkie-down avoids impingement, lead with elbows not wrists, controlled eccentric).
5. EXACT 5-SLIDE ARC:
   - **Slide 1 (COVER)**: Bold `h1.hero` ("Why your lateral raises hit traps, not side delts."), `p.lead` ("3 biomechanics fixes for wider shoulders."), large crisp `.art-frame` (`height: 520px`) displaying `anatomy_hero.jpg` with clean bottom HTML legend pills (`Crimson = Target Side Delt` · `Amber = Overactive Upper Trap`).
   - **Slide 2 (FIX 01 · THE SCAPULAR PLANE)**: `h2.title` ("Stop lifting straight out to your sides."), `.art-frame` (`height: 410px`) displaying `anatomy_angles.jpg`, plus `.cmp-grid` comparing `.card-bad` (`✕ 0° STRICT T-POSE: Pins rotator cuff, lets traps take over`) vs `.card-good` (`✓ 20–30° FORWARD: Aligns fibers with the scapular plane`).
   - **Slide 3 (FIX 02 · STOP POURING THE PITCHER)**: `h2.title` ("Drop the 'pour the pitcher' cue."), `.cmp-grid` comparing `.card-bad` (`✕ INTERNAL ROTATION: Pinkies high crowds the subacromial space`) vs `.card-good` (`✓ NEUTRAL THUMBS: Keep knuckles level or thumbs slightly up`), plus a crisp `.card-lab` bottom takeaway (`Cue: Push dumbbells OUT toward the walls, not UP toward your ears.`).
   - **Slide 4 (FIX 03 · WEIGHT & TEMPO PROTOCOL)**: `h2.title` ("Ego weight kills side-delt tension."), 3 stacked `.card-lab` rows with bold `.mono` numbers:
     - `12–20 REPS` — Moderate load beats heavy swinging every time.
     - `2-SEC LOWER` — Control the eccentric to keep traps silent.
     - `12–16 SETS/WK` — Split across 2–3 sessions for peak hypertrophy.
   - **Slide 5 (GYM FLOOR CHECKLIST + CTA)**: `h2.title` ("Run these 3 cues next shoulder day."), 3 bold check rows + `.card-good` CTA box (`Save this before your next push/shoulder session. Follow {brand} for evidence-based anatomy guides.`) + small 1-line educational note (`Educational anatomy guide — adjust load/range if you have shoulder pain.`).

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper CSS (do NOT override body/.slide-stage/.card-bad/.card-good/.card-lab/.cmp-grid)",
  "slides": [
    {{"tag": "ANATOMY BREAKDOWN", "html": "..."}},
    {{"tag": "FIX 01 · ANGLE", "html": "..."}},
    {{"tag": "FIX 02 · ROTATION", "html": "..."}},
    {{"tag": "FIX 03 · PROTOCOL", "html": "..."}},
    {{"tag": "GYM CHECKLIST", "html": "..."}}
  ],
  "caption": "Punchy, science-backed US fitness IG caption (110-150 words) matching the exact 3 lateral raise fixes, citing real sports-science references (Scapular plane EMG & subacromial clearance research), ending with Save CTA + 5 niche hashtags (#shoulderworkout #lateralraises #hypertrophy #exercisephysiology #gymscience)."
}}"""

    last_err = None
    data = None
    out_paths: list[Path] = []
    for attempt in range(1, 3):
        full_prompt = prompt + (f"\nPREVIOUS OVERFLOW ERROR — FIX IMMEDIATELY:\n{last_err}" if last_err else "")
        raw = call_gpt62("You are a Sports-Science Infographic Designer (@pheasyque style). Return ONLY valid JSON.", full_prompt, expect_json=True)
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(m.group(0) if m else raw)
        (work_dir / "spec.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        overflow_errs = []
        out_paths = []
        with sync_playwright() as p:
            br = p.chromium.launch(headless=True)
            pg = br.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
            for idx, sl in enumerate(data["slides"], 1):
                h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{SHELL_CSS}\n{data.get('custom_css','')}</style></head>
                <body>
                  <div class="lab-header">
                    <div class="lab-brand"><span class="lab-dot"></span>{html_lib.escape(brand)}</div>
                    <div class="lab-tag">BIOMECHANICS · #001</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{sl['html']}</div>
                  <div class="lab-footer">
                    <span class="footer-cat">{html_lib.escape(sl.get('tag','GUIDE'))}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / 5</span>
                  </div>
                </body></html>"""
                hp = work_dir / f"health_slide_{idx}.html"
                jp = work_dir / f"health_slide_{idx}.jpg"
                hp.write_text(h, encoding="utf-8")
                pg.goto(f"file://{hp}", wait_until="networkidle")
                pg.wait_for_timeout(300)
                ov = pg.evaluate("""() => {
                    const st = document.getElementById('slide-stage');
                    return st.scrollHeight > st.clientHeight + 8 ? `vertical overflow (${st.scrollHeight} > ${st.clientHeight})` : '';
                }""")
                if ov:
                    overflow_errs.append(f"Slide {idx}: {ov}")
                pg.screenshot(path=str(jp), type="jpeg", quality=93)
                out_paths.append(jp)
            br.close()
        if not overflow_errs:
            print(f"  [Health QA] All 5 slides PASSED on attempt {attempt}!", flush=True)
            break
        last_err = "; ".join(overflow_errs)
        print(f"  [Health QA] Attempt {attempt} caught: {last_err}", flush=True)

    assert data is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(data["caption"], encoding="utf-8")
    return {"work_dir": str(work_dir), "slides": [str(x) for x in out_paths], "caption": str(cap_path)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="Why Your Lateral Raises Hit Traps Instead of Side Delts (3 Fixes)")
    ap.add_argument("--slug", default="sample_001_lateral_raises")
    ap.add_argument("--brand", default="@biomechlab")
    args = ap.parse_args()
    res = generate_health_carousel(args.topic, args.slug, args.brand)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
