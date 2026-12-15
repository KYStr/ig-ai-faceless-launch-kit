#!/usr/bin/env python3
"""
Account #4 (Relationships & Attachment Psychology — @the.holistic.psychologist Style)
Dual-Format Sample Producer:
  1. 5-Slide Editorial Psychology Carousel (1080x1350):
     - Warm Sand/Linen paper (#F5EFE6), Deep Espresso Serif (#2B211C), Terracotta (#A65038), Sage (#486B5A)
     - Relatable attachment hook -> Visual Anxious/Avoidant Cycle Diagram -> Inside Both Nervous Systems ->
       iMessage-style Script Rewrite (`OLD PATTERN` vs `SECURE SHIFT`) -> 1 Grounding Practice + Save/Share CTA
  2. Faceless Voiceover Reel Visual Concept Frame (1080x1920):
     - Demonstrates how faceless relationship Reels stay gripping without talking heads:
       warm atmospheric editorial illustration backdrop + animated iMessage chat-bubble drama +
       nervous-system shift overlay inside Meta IG Safe Zone!
"""

import argparse
import html as html_lib
import json
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_gpt62
from media_fetcher import generate_l2_openai_image
from voice_engine import RELATIONSHIP_FISH_VOICE_ID, synthesize_voiceover

RELATIONSHIP_VOICE_ID = RELATIONSHIP_FISH_VOICE_ID  # e3cd384158934cc9a01029cd7d278634
RELATIONSHIP_VOICE_SPEED = 1.08  # Calm, empathetic pacing for relationship Reels

OUT_ROOT = BASE_DIR / "studio" / "relationship_psych_output"

SHELL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1080px;
  height: 1350px;
  overflow: hidden;
  background: linear-gradient(180deg, #F7F2EA 0%, #EFE6D8 100%);
  color: #2B211C;
  font-family: 'Plus Jakarta Sans', 'DejaVu Sans', system-ui, sans-serif;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 50px 60px 44px 60px;
  position: relative;
}
.inner-border {
  position: absolute;
  inset: 22px;
  border: 1px solid rgba(43, 33, 28, 0.14);
  pointer-events: none;
}
.psy-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 16px;
  border-bottom: 1.5px solid rgba(43, 33, 28, 0.22);
}
.psy-brand {
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 32px;
  font-weight: 700;
  color: #2B211C;
  letter-spacing: 0.01em;
}
.psy-series {
  font-family: 'JetBrains Mono', monospace;
  font-size: 18px;
  font-weight: 700;
  color: #7A675D;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.slide-stage {
  position: relative;
  width: 960px;
  height: 1080px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 30px;
  padding: 14px 0;
}
.psy-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 14px;
  border-top: 1px solid rgba(43, 33, 28, 0.18);
  font-family: 'JetBrains Mono', monospace;
  font-size: 18px;
  color: #7A675D;
}
h1.hero {
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 86px;
  line-height: 1.04;
  font-weight: 700;
  color: #2B211C;
}
h2.title {
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 68px;
  line-height: 1.06;
  font-weight: 700;
  color: #2B211C;
}
.italic-accent { font-style: italic; color: #9E4B33; }
p.lead { font-size: 31px; line-height: 1.4; color: #52423A; font-weight: 500; }
.split-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  align-items: stretch;
}
.card-old {
  background: #FBF4F0;
  border: 1.5px solid rgba(158, 75, 51, 0.28);
  border-top: 6px solid #9E4B33;
  border-radius: 18px;
  padding: 28px;
  font-size: 27px;
  line-height: 1.4;
}
.card-secure {
  background: #F2F6F3;
  border: 1.5px solid rgba(72, 107, 90, 0.28);
  border-top: 6px solid #486B5A;
  border-radius: 18px;
  padding: 28px;
  font-size: 27px;
  line-height: 1.4;
}
.card-warm {
  background: #FDFBF7;
  border: 1.5px solid rgba(43, 33, 28, 0.16);
  border-radius: 18px;
  padding: 28px 32px;
  font-size: 28px;
  line-height: 1.42;
  box-shadow: 0 8px 24px rgba(43, 33, 28, 0.04);
}
.kicker-old {
  font-family: 'JetBrains Mono', monospace;
  font-size: 19px;
  font-weight: 700;
  color: #9E4B33;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  margin-bottom: 12px;
}
.kicker-sec {
  font-family: 'JetBrains Mono', monospace;
  font-size: 19px;
  font-weight: 700;
  color: #486B5A;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  margin-bottom: 12px;
}
.bubble-them {
  background: #E9E2D8;
  color: #2B211C;
  padding: 18px 24px;
  border-radius: 22px 22px 22px 6px;
  font-size: 26px;
  line-height: 1.38;
  max-width: 84%;
  align-self: flex-start;
}
.bubble-old {
  background: #9E4B33;
  color: #FDFBF7;
  padding: 18px 24px;
  border-radius: 22px 22px 6px 22px;
  font-size: 26px;
  line-height: 1.38;
  max-width: 84%;
  align-self: flex-end;
}
.bubble-secure {
  background: #486B5A;
  color: #FDFBF7;
  padding: 18px 24px;
  border-radius: 22px 22px 6px 22px;
  font-size: 26px;
  line-height: 1.38;
  max-width: 84%;
  align-self: flex-end;
}
"""


def generate_relationship_sample(topic: str, slug: str, brand: str = "@securepatterns") -> dict:
    work_dir = OUT_ROOT / slug
    work_dir.mkdir(parents=True, exist_ok=True)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")

    print(f"\n========== [ACCOUNT #4 RELATIONSHIPS (@the.holistic.psychologist style)] {topic} ==========", flush=True)

    # 1. Generate warm atmospheric minimalist editorial art for the Faceless Reel Concept Frame
    reel_bg = work_dir / "reel_bg_warm.jpg"
    if not reel_bg.exists():
        generate_l2_openai_image(
            "Minimalist warm editorial gouache illustration of two people sitting near a quiet evening apartment window "
            "looking at their phones with soft warm amber lamplight and muted sage evening shadows, calm serene aesthetic, "
            "lots of clean negative space in the upper half for text overlay, warm sand and terracotta palette, "
            "ZERO text, ZERO letters, ZERO speech bubbles",
            reel_bg,
            model=img_model,
            orientation="portrait",
        )

    # 2. Generate 5-Slide Editorial Psychology Carousel
    prompt = f"""Design a 5-slide mobile-first Instagram Relationship & Attachment Psychology Carousel (inspired by @the.holistic.psychologist's calm, deeply relatable, non-judgmental tone) inside `.slide-stage` (`960px x 1080px`).

TOPIC: {topic}
BRAND: {brand}

STRICT DESIGN & TONE RULES:
1. Voice: Compassionate, crystal-clear, emotionally resonant US English. NEVER blame either partner — explain the nervous-system loop so BOTH partners feel seen and want to send the post to each other!
2. Typography: Big editorial serif headlines (`h1.hero` 86px, `h2.title` 68px with `.italic-accent` on 1-2 key words), clean body >= 26px, MAX 65-80 words per slide!
3. Do NOT duplicate `{brand}` inside Slides 1-4.
4. Use `.split-grid` (equal height) with `.card-old` & `.card-secure`, and `.bubble-them` / `.bubble-old` / `.bubble-secure` for crisp iMessage-style script rewrites!
5. EXACT 5-SLIDE ARC:
   - **Slide 1 (COVER)**: Centered serene editorial cover: subtle uppercase eyebrow `ATTACHMENT PATTERNS`, big `h1.hero` ("The Anxious–<span class='italic-accent'>Avoidant</span> Texting Trap."), `p.lead` ("Why one partner reaches closer the exact moment the other pulls away — and the text that breaks the loop.").
   - **Slide 2 (THE LOOP — VISUAL CYCLE)**: `h2.title` ("It isn't lack of love. It's a <span class='italic-accent'>loop</span>."), clean 4-step circular/vertical flow using `.card-warm` & clean SVG arrows: `1. Delayed reply triggers fear` → `2. Anxious partner double-texts for reassurance` → `3. Avoidant partner feels flooded & shuts down` → `4. Silence confirms the fear. Loop repeats.`
   - **Slide 3 (BOTH NERVOUS SYSTEMS)**: `h2.title` ("What both people are <span class='italic-accent'>actually</span> feeling."), `.split-grid` with `.card-old` (`ANXIOUS NERVOUS SYSTEM`: `"Silence feels like abandonment. Reaching out is an attempt to feel safe again."`) and `.card-secure` (`AVOIDANT NERVOUS SYSTEM`: `"Urgency feels like failure or suffocation. Pulling back is an attempt to regulate."`).
   - **Slide 4 (EXACT TEXT REWRITE — HIGHEST SHARE SLIDE)**: `h2.title` ("Say <span class='italic-accent'>this</span> instead."), clean stacked chat UI using `.bubble-old` (`OLD TEXT · PROTEST: "Why are you ignoring me? Clearly you don't care."`) vs `.bubble-secure` (`SECURE SHIFT · CLEAR NEED: "My mind is spiraling a bit with the quiet. Can you let me know when you're free to talk tonight?"`) + `.bubble-them` (`SECURE AVOIDANT REPLY: "I care about you — I'm overloaded at work right now. Let's talk at 8pm."`).
   - **Slide 5 (ONE SHIFT TODAY + CTA)**: `h2.title` ("Name the <span class='italic-accent'>feeling</span>, not the accusation."), `.card-warm` with 3 brief grounding steps before hitting send + `.card-secure` CTA (`Send this to someone you're building a safer relationship with. Follow {brand} for daily attachment tools.`) + tiny 1-line note (`Educational psychology content — not a substitute for licensed therapy.`).

RETURN STRICT JSON ONLY:
{{
  "custom_css": "Minimal helper layout CSS (do NOT override body/.slide-stage/.card-old/.card-secure/.card-warm/.split-grid/.bubble-*)",
  "slides": [
    {{"tag": "ATTACHMENT PATTERNS", "html": "..."}},
    {{"tag": "THE CYCLE", "html": "..."}},
    {{"tag": "UNDER THE SURFACE", "html": "..."}},
    {{"tag": "SCRIPT REWRITE", "html": "..."}},
    {{"tag": "TRY THIS TODAY", "html": "..."}}
  ],
  "caption": "Warm, resonant US relationship psychology IG caption (110-150 words) mirroring the anxious-avoidant texting loop & script rewrite, ending with a gentle 'Send this to your partner or save it for the next tough moment' CTA + educational note + 5 niche hashtags (#attachmentstyles #relationshippsychology #healthycommunication #anxiousattachment #secureattachment)."
}}"""

    last_err = None
    data = None
    out_paths: list[Path] = []
    for attempt in range(1, 3):
        full_prompt = prompt + (f"\nPREVIOUS OVERFLOW ERROR — FIX IMMEDIATELY:\n{last_err}" if last_err else "")
        raw = call_gpt62("You are an Editorial Relationship Psychology Designer (@the.holistic.psychologist style). Return ONLY valid JSON.", full_prompt, expect_json=True)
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
                  <div class="inner-border"></div>
                  <div class="psy-header">
                    <div class="psy-brand">{html_lib.escape(brand)}</div>
                    <div class="psy-series">NOTES ON CONNECTION · #001</div>
                  </div>
                  <div class="slide-stage" id="slide-stage">{sl['html']}</div>
                  <div class="psy-footer">
                    <span>{html_lib.escape(sl.get('tag','NOTE'))}</span>
                    <span>{"SWIPE → " if idx == 1 else ""}{idx} / 5</span>
                  </div>
                </body></html>"""
                hp = work_dir / f"rel_slide_{idx}.html"
                jp = work_dir / f"rel_slide_{idx}.jpg"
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
            print(f"  [Relationship QA] All 5 slides PASSED on attempt {attempt}!", flush=True)
            break
        last_err = "; ".join(overflow_errs)
        print(f"  [Relationship QA] Attempt {attempt} caught: {last_err}", flush=True)

    # 3. Render Faceless Voiceover Reel Visual Concept Frame (1080x1920 Safe-Zone!)
    reel_preview = work_dir / "rel_reel_concept_1080x1920.jpg"
    reel_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,700;1,600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');
      * {{ box-sizing: border-box; margin: 0; padding: 0; }}
      body {{
        width: 1080px; height: 1920px; overflow: hidden; position: relative;
        background: #1B1512; font-family: 'Plus Jakarta Sans', sans-serif; color: #FAF6F0;
      }}
      .bg {{
        position: absolute; inset: 0;
        background: url('reel_bg_warm.jpg') center/cover no-repeat;
        filter: brightness(0.46) saturate(0.92);
      }}
      .vignette {{
        position: absolute; inset: 0;
        background: linear-gradient(180deg, rgba(20,15,12,0.72) 0%, rgba(20,15,12,0.34) 45%, rgba(20,15,12,0.86) 100%);
      }}
      /* Meta IG Safe Zone Stage: y=296..1068, x=60..940 (right 140px clear for IG buttons) */
      .stage {{
        position: absolute; left: 60px; top: 300px; width: 880px; height: 760px;
        display: flex; flex-direction: column; justify-content: center; gap: 22px;
      }}
      .eyebrow {{
        font-size: 22px; font-weight: 700; letter-spacing: 0.12em; color: #E8C5A0; text-transform: uppercase;
      }}
      .phone-card {{
        background: rgba(247, 242, 234, 0.96); color: #2B211C;
        border-radius: 28px; padding: 30px 32px;
        box-shadow: 0 28px 70px rgba(0,0,0,0.55);
        display: flex; flex-direction: column; gap: 18px;
      }}
      .chat-head {{
        display: flex; justify-content: space-between; align-items: center;
        border-bottom: 1px solid rgba(43,33,28,0.14); padding-bottom: 14px;
        font-size: 22px; font-weight: 700; color: #6B5B52;
      }}
      .strike-bubble {{
        align-self: flex-end; max-width: 86%;
        background: #F3E4DE; color: #8C3D28; border: 1.5px solid #C97D67;
        padding: 18px 22px; border-radius: 22px 22px 6px 22px;
        font-size: 27px; font-weight: 600; text-decoration: line-through;
      }}
      .arrow-lbl {{
        align-self: center; font-size: 22px; font-weight: 800; color: #486B5A;
        letter-spacing: 0.06em; text-transform: uppercase;
      }}
      .secure-bubble {{
        align-self: flex-end; max-width: 90%;
        background: #486B5A; color: #FFFFFF;
        padding: 20px 24px; border-radius: 22px 22px 6px 22px;
        font-size: 28px; font-weight: 600; line-height: 1.35;
        box-shadow: 0 10px 26px rgba(72,107,90,0.32);
      }}
      .sub-pill {{
        position: absolute; left: 60px; top: 1120px; width: 880px;
        display: flex; justify-content: center;
      }}
      .sub-box {{
        background: rgba(20, 15, 12, 0.80); border: 1px solid rgba(255,255,255,0.18);
        padding: 16px 28px; border-radius: 18px;
        font-size: 40px; font-weight: 800; color: #FAF6F0; text-align: center;
      }}
      .sub-hi {{ color: #E8B88A; }}
    </style></head>
    <body>
      <div class="bg"></div>
      <div class="vignette"></div>
      <div class="stage">
        <div class="eyebrow">VOICEOVER REEL CONCEPT · I-MESSAGE REWRITE</div>
        <div class="phone-card">
          <div class="chat-head"><span>Instead of protesting silence…</span><span>9:42 PM</span></div>
          <div class="strike-bubble">Why are you ignoring me? Clearly you don't care.</div>
          <div class="arrow-lbl">↓ SECURE SHIFT ↓</div>
          <div class="secure-bubble">My mind is spiraling with the quiet. Can you tell me when you're free to talk tonight?</div>
        </div>
      </div>
      <div class="sub-pill">
        <div class="sub-box">Name the <span class="sub-hi">feeling</span>, not the accusation.</div>
      </div>
    </body></html>"""
    rhp = work_dir / "rel_reel_concept.html"
    rhp.write_text(reel_html, encoding="utf-8")
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        pg.goto(f"file://{rhp}", wait_until="networkidle")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(reel_preview), type="jpeg", quality=92)
        br.close()
    print(f"  [Relationship Reel Concept] Saved -> {reel_preview}", flush=True)

    assert data is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(data["caption"], encoding="utf-8")
    return {
        "work_dir": str(work_dir),
        "slides": [str(x) for x in out_paths],
        "reel_concept": str(reel_preview),
        "caption": str(cap_path),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="The Anxious-Avoidant Texting Loop (And the Text That Breaks It)")
    ap.add_argument("--slug", default="sample_001_anxious_avoidant")
    ap.add_argument("--brand", default="@securepatterns")
    args = ap.parse_args()
    res = generate_relationship_sample(args.topic, args.slug, args.brand)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
