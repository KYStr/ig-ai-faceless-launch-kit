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


def produce_health_reel(
    topic: str,
    slug: str,
    brand: str = "@biomechlab",
    llm_model: str = "gpt-6.3-astra",
    speed: float = 1.00,
    sfx_style: str = "soft_paper",
    sfx_volume: float = 0.16,
    bgm_volume: float = 0.10,
    prep_only: bool = False,
) -> dict:
    """
    Account #3 Line 2 — Biomechanics & Sports-Science Voiceover Reel (`@pheasyque`-inspired):
    - Voice: Fish Audio `s3-pro` voice `a66157c89b19428d98fe4db9bba3431a` (clear young US creator/coach @ `1.00x`, profile `health_biomech`).
    - Creative Engine: `gpt-6.3-astra` with ONLY hard Reels technical guardrails (full visual freedom on animated biomechanics diagrams,
      joint-angle protractors, muscle-fiber force vectors, EMG activation comparisons, and clean lab typography!).
    - Assets: Bespoke ZERO-TEXT anatomical illustration (`anatomy_art.jpg`) + clean dark studio mood backdrop (`l2_scene_1.jpg`).
    """
    from autopilot_factory import call_llm_with_usage, smoke_test_v40_stage
    from compositor import render_composite_video
    from shell_v40 import assemble_v40_shell_html
    from voice_engine import align_beats_and_captions, extract_word_timestamps, synthesize_voiceover

    work_dir = OUT_ROOT / f"reel_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    cost_ledger: dict = {"llm_calls": [], "images": 0, "tts_usd": 0.0, "whisper_usd": 0.0}

    print(f"\n========== [ACCOUNT #3 HEALTH BIOMECH REEL ({llm_model})] {topic} ==========", flush=True)
    print(f"  Voice: health_biomech (Fish s3-pro a66157c8 @ {speed}x) | SFX={sfx_style} ({sfx_volume})", flush=True)

    # 1. Sports-Science Script & Visual Concept (35-48s, ~85-110 spoken words, 5 crisp beats)
    sb_prompt = f"""You are the Lead Biomechanics Writer & Visual Director for {brand}, a high-authority English fitness & anatomy science Instagram Reel channel (inspired by @pheasyque's crystal-clear anatomical myth-busting).
Write a razor-sharp, scientifically accurate 35–48 second vertical Reel storyboard (5 beats, ~85–110 spoken words total).

TOPIC: {topic}
BRAND HANDLE: {brand}

WRITING & SCIENCE PRINCIPLES:
- Beat 1 (0s Visual & Verbal Hook): Immediately call out the exact gym mistake people feel in their own body (e.g., shoulder burn instead of upper chest on incline dumbbell press).
- Beat 2 (The Anatomy / Joint-Angle Mechanism): Explain the real biomechanics clearly — muscle fiber line of pull, moment arm, or joint angle (cite real peer-reviewed EMG/biomechanics science accurately; NEVER invent fake study numbers!).
- Beat 3 (Side-by-Side Comparison): Contrast the common mistake (`AVOID`) vs the optimal biomechanical setup (`DO THIS`) with crisp exact angles/cues.
- Beat 4 (1-Cue Execution Fix): Give one unforgettable physical cue they can feel on their very next set.
- Beat 5 (Clean Save/Follow Close): One crisp takeaway + natural save/follow cue mentioning `{brand}` (write spoken handle naturally as "follow Biomech Lab" or "save this for your next push day").
- Confident, intelligent, zero bro-science, zero hype, zero exclamation marks.
- `anatomy_art_prompt`: Describe ONE ultra-clean `@pheasyque`-style medical/sports-science anatomical illustration on a crisp pure-white/light-slate studio canvas showing the exact target muscles highlighted in vibrant Crimson (`#E63946`) and competing synergist muscles in Warm Amber (`#E9963A`), clean ink linework, ZERO text, ZERO labels, ZERO arrows!
- `backdrop_prompt`: Describe ONE moody dark athletic biomechanics lab / quiet dim gym studio background with soft rim lighting and clean negative space, ZERO text, ZERO faces.

RETURN STRICT JSON ONLY:
{{
  "theme": {{
    "accent_hex": "#E63946",
    "accent2_hex": "#2A9D8F",
    "mood": "Crisp clinical sports-science lab"
  }},
  "image_prompt_1": "Moody dark athletic studio backdrop (soft slate shadows, clean negative space, ZERO text, ZERO faces)",
  "anatomy_art_prompt": "Clean @pheasyque-style studio anatomical illustration on pure soft-white #F8F9FB background showing exact muscles highlighted in Crimson #E63946 vs Warm Amber #E9963A, crisp ink linework, ZERO text, ZERO labels, ZERO arrows",
  "highlight_keywords": ["8-10 key biomechanics words or angles from the script"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Authoritative, practical US fitness-science IG Reel caption (100-140 words) with exact setup steps, real biomechanics explanation, educational disclaimer, and 5 niche hashtags (#biomechanics #hypertrophy #exercisephysiology #upperchest #formcheck)."
}}"""

    raw_sb, u_sb = call_llm_with_usage(
        "You are an Evidence-Based Biomechanics Coach & Visual Director (@pheasyque caliber). Return ONLY valid JSON.",
        sb_prompt,
        model=llm_model,
        expect_json=True,
    )
    cost_ledger["llm_calls"].append({"step": "storyboard", **u_sb})
    m_sb = re.search(r"\{.*\}", raw_sb, re.DOTALL)
    sb = json.loads(m_sb.group(0) if m_sb else raw_sb)
    (work_dir / "storyboard_health.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Generate Bespoke Studio Backdrop + Clean @pheasyque Anatomical Illustration (raw_prompt=True!)
    if not (work_dir / "l2_scene_1.jpg").exists():
        generate_l2_openai_image(sb["image_prompt_1"], work_dir / "l2_scene_1.jpg", model=img_model, orientation="portrait", raw_prompt=True)
        cost_ledger["images"] += 1
    if not (work_dir / "anatomy_art.jpg").exists():
        generate_l2_openai_image(sb["anatomy_art_prompt"], work_dir / "anatomy_art.jpg", model=img_model, orientation="landscape", raw_prompt=True)
        cost_ledger["images"] += 1

    # 3. Synthesize Fitness Voiceover (Fish Audio s3-pro a66157c8 @ 1.00x)
    full_script = " ".join(b["spoken"].strip() for b in sb["beats"])
    vo_mp3 = work_dir / "voiceover_health.mp3"
    vo_info = synthesize_voiceover(full_script, vo_mp3, speed=speed, profile="health_biomech")
    print(f"  [Voice] Synthesized -> {vo_info}", flush=True)
    cost_ledger["tts_usd"] = round((vo_info.get("utf8_bytes", len(full_script)) / 1e6) * 15.0, 5) if vo_info.get("provider") == "fish_audio" else round((len(full_script) / 1000.0) * 0.015, 5)

    whisper_json = work_dir / "whisper_health.json"
    extract_word_timestamps(vo_mp3, whisper_json, handle_fix=brand)
    al = align_beats_and_captions(sb["beats"], whisper_json, keywords=sb.get("highlight_keywords", []), handle_fix=brand)
    cost_ledger["whisper_usd"] = round((al["duration"] / 60.0) * 0.006, 5)
    (work_dir / "alignment_health.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [Whisper] Total duration = {al['duration']:.2f}s | Beats = {al['beat_starts']}", flush=True)

    # 4. High-Freedom Creative Stage Design by GPT-6.3 Astra (ONLY Hard Reels Technical Guardrails!)
    beat_summary = [
        {"i": i, "start": al["beat_starts"][i], "spoken": b["spoken"], "visual": b["visual_concept"]}
        for i, b in enumerate(sb["beats"])
    ]
    n_beats = len(sb["beats"])
    stage_prompt_base = f"""You are a world-class Sports-Science Motion Designer (blending @pheasyque's anatomical clarity with Vox / Apple Fitness+ kinetic infographic precision) creating the centerpiece for an Instagram Reel ({brand}) inside `#creative-stage`.

YOU HAVE FULL CREATIVE FREEDOM to choreograph the cleanest, sharpest, most unforgettable biomechanics visual explanation!
You have a bespoke zero-text anatomical studio illustration saved locally right next to the HTML as `anatomy_art.jpg` (`<img src="anatomy_art.jpg" ...>`). Use it cleanly where it adds real anatomical clarity, and freely combine it with live animated SVG protractors, bench-angle transitions, force-vector arrows, muscle-fiber alignment diagrams, EMG bars, and crisp `AVOID` vs `DO THIS` comparisons!

BRAND DNA: Crisp clinical sports-science lab — clean off-white `#F8F9FB` floating cards (`border-radius: 26px`), deep charcoal ink `#141923`, target-muscle Crimson `#E63946`, synergist Amber `#E9963A`, optimal-form Teal `#2A9D8F`. Zero neon cyberpunk clutter.

HARD REELS TECHNICAL LIMITS (ONLY THESE ARE FIXED):
1. Canvas: Your HTML is injected DIRECTLY INSIDE the outer shell's existing `#creative-stage` container (`880px x 772px`, transparent, inside the Meta IG Safe Zone). Return ONLY the inner `.scene` elements — do NOT wrap them in `<div id="creative-stage">` and do NOT override `#creative-stage`'s `position`/`top`/`left` in CSS! Keep stage background transparent so the dark moody studio backdrop frames your floating crisp lab cards.
2. Safe Margin & Zero Overflow: Keep all content >= 16px inside `880x772` so nothing clips. Use HTML Flexbox/Grid for text labels/pills (NEVER fixed-width SVG `<rect>` behind text); use SVG freely for animated biomechanics diagrams, angles, protractors, and force vectors.
3. Mobile Legibility: Minimum body size `22px`, bold clear hierarchy, high contrast.
4. Deterministic Frame Clock (REQUIRED for 30fps headless capture):
   - Define `{n_beats}` `.scene` elements (`#scene-0` .. `#scene-{n_beats - 1}`) positioned `position: absolute; inset: 0;` inside `#creative-stage`.
   - Implement `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` computed 100% deterministically from `(t, beatIdx, localT, prog)` — ZERO CSS animations, ZERO CSS transitions, ZERO `setInterval`/`requestAnimationFrame`.
   - `#scene-0` MUST be immediately visible and visually arresting at `t = 0.00s` (Frame 0 = IG Reels cover!).
   - Cross-fade beats crisply in `<= 0.35s` using `localT` (zero ghosting!), with smooth, purposeful biomechanics motion driven by `prog`.
   - Display `{brand}` cleanly on the final scene.

BEATS & EXACT TIMING:
{json.dumps(beat_summary, indent=2, ensure_ascii=False)}

RETURN STRICT JSON ONLY:
{{"css": "...", "html": "...", "js": "..."}}"""

    html_path = None
    last_err = None
    for attempt in range(1, 3):
        p_full = stage_prompt_base + (f"\nPREVIOUS SMOKE TEST ERROR — FIX IMMEDIATELY:\n{last_err}" if last_err else "")
        raw_b, u_stage = call_llm_with_usage(
            "You are a Vox / @pheasyque-caliber Biomechanics Motion Designer. Return ONLY valid JSON with keys css, html, js.",
            p_full,
            model=llm_model,
            expect_json=True,
        )
        cost_ledger["llm_calls"].append({"step": f"stage_attempt_{attempt}", **u_stage})
        m_b = re.search(r"\{.*\}", raw_b, re.DOTALL)
        bundle = json.loads(m_b.group(0) if m_b else raw_b)
        html_path = assemble_v40_shell_html(work_dir, sb, al, bundle, width=1080, height=1920)
        try:
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)
            print(f"  [Health Reel QA] PASSED smoke test on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [Health Reel QA] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 2:
                raise

    assert html_path is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(sb["caption"], encoding="utf-8")

    llm_usd = sum(c["cost_usd"] for c in cost_ledger["llm_calls"])
    img_usd = cost_ledger["images"] * 0.0348
    cost_ledger["llm_usd"] = round(llm_usd, 5)
    cost_ledger["img_usd_est"] = round(img_usd, 5)
    cost_ledger["openai_total_usd"] = round(llm_usd + img_usd + cost_ledger["whisper_usd"] + cost_ledger["tts_usd"], 5)
    cost_ledger["grand_total_usd"] = cost_ledger["openai_total_usd"]
    (work_dir / "cost_ledger.json").write_text(json.dumps(cost_ledger, indent=2), encoding="utf-8")
    print(f"  [COST LEDGER] OpenAI Total=${cost_ledger['openai_total_usd']:.4f}", flush=True)

    out_mp4 = work_dir / f"HLT_{slug}.mp4"
    if not prep_only:
        bgm_track = BASE_DIR / "assets" / "bgm" / "02_midnight_focus.mp3"
        render_composite_video(
            html_path, out_mp4, vo_mp3, al["duration"],
            fps=30, width=1080, height=1920, beat_times=al["transition_times"],
            bgm_mp3=bgm_track if bgm_track.exists() else None,
            bgm_volume=bgm_volume, sfx_style=sfx_style, sfx_volume=sfx_volume,
        )
        print(f"  [DONE] Broadcast Health Biomech Reel rendered -> {out_mp4}", flush=True)

    return {
        "work_dir": str(work_dir),
        "html": str(html_path),
        "mp4": str(out_mp4) if not prep_only else None,
        "caption": str(cap_path),
        "duration_s": al["duration"],
        "llm_model": llm_model,
        "speed": speed,
        "cost_ledger": cost_ledger,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["carousel", "reel"], default="carousel")
    ap.add_argument("--topic", default="Why Your Lateral Raises Hit Traps Instead of Side Delts (3 Fixes)")
    ap.add_argument("--slug", default="sample_001_lateral_raises")
    ap.add_argument("--brand", default="@biomechlab")
    ap.add_argument("--model", default="gpt-6.3-astra")
    ap.add_argument("--speed", type=float, default=1.06)
    ap.add_argument("--sfx-style", choices=["soft_paper", "none", "tech"], default="soft_paper")
    ap.add_argument("--prep-only", action="store_true")
    args = ap.parse_args()
    if args.mode == "reel":
        res = produce_health_reel(
            args.topic, args.slug, args.brand,
            llm_model=args.model, speed=args.speed,
            sfx_style=args.sfx_style, prep_only=args.prep_only,
        )
    else:
        res = generate_health_carousel(args.topic, args.slug, args.brand)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
