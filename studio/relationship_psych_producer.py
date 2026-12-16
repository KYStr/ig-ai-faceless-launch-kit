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
from voice_engine import (
    RELATIONSHIP_FISH_VOICE_ID,
    RELATIONSHIP_MALE_FISH_VOICE_ID,
    synthesize_voiceover,
)

RELATIONSHIP_VOICE_ID = RELATIONSHIP_FISH_VOICE_ID  # Fish Official Naomi: cbc3add1f54546e6a4a1964bacb8b122
RELATIONSHIP_MALE_VOICE_ID = RELATIONSHIP_MALE_FISH_VOICE_ID  # Fish Official Deep Warm Male: b1b4f30bc0f04d1ea366f0c209a0ed5f
RELATIONSHIP_VOICE_SPEED = 1.00  # Unhurried, warm storytelling cadence for relationship Reels
WARM_BGM_DIR = BASE_DIR / "assets" / "bgm_warm"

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


TONE_STYLE_GUIDES = {
    "mentor_blend": (
        "Actively use Fish Audio S3 Pro [bracket] vocal direction shifts across every emotional turn (blending grounded life-mentor clarity with occasional soft, quiet, breathy intimacy):\n"
        "- Opening late-night scene: `[Quiet, low, softly voiced, a little breathy, intimate storytelling]` + `[brief pause, gentle falling ending]`.\n"
        "- Raw partner lines (when acting out conflict): `[soft, hurt, anxious]` for the anxious partner vs `[low, tired, slightly defensive]` for the avoidant partner.\n"
        "- Turning point & nervous-system explanation: `[brief pause, warm, steady, grounded life-mentor tone, calm authority, unhurried]`.\n"
        "- Vulnerable emotional truth beat: dip briefly back into `[Quiet, low, softly voiced, a little breathy, not whispering]` so the empathy lands right in the chest.\n"
        "- Secure repair rewrite: `[warm, gentle, vulnerable and calm]` & `[warm, soft, relieved and reassuring]`.\n"
        "- Final takeaway close: `[brief pause, quiet, low, deeply grounded with a gentle falling ending]`."
    ),
    "quiet_breathy": (
        "Use Fish Audio S3 Pro [bracket] delivery cues throughout for a continuous soft late-night storytelling vibe:\n"
        "- Lead key sections with `[Quiet, low, softly voiced, a little breathy, not whispering]` and end reflective beats with `[brief pause, then same quiet tone with a gentle falling ending]`."
    ),
    "natural": (
        "Do NOT insert any [bracket] tags. Rely purely on clean punctuation, natural short sentences, and rhythmic storytelling pauses."
    ),
}


def produce_relationship_reel(
    topic: str,
    slug: str,
    brand: str = "@securepatterns",
    voice_id: str = RELATIONSHIP_VOICE_ID,
    male_voice_id: str = RELATIONSHIP_MALE_VOICE_ID,
    speed: float = RELATIONSHIP_VOICE_SPEED,
    tone_style: str = "mentor_blend",
    reel_format: str = "duet",
    fish_model: str = "s3-pro",
    sfx_style: str = "soft_paper",
    sfx_volume: float = 0.11,
    bgm_volume: float = 0.11,
) -> dict:
    """Produce a full 30fps broadcast Relationship Storytelling Voiceover Reel MP4 (solo Naomi or native s3-pro Naomi+Male duet) with warm felt-piano BGM and ultra-subtle soft_paper page transitions."""
    import shutil
    from autopilot_factory import smoke_test_v40_stage
    from compositor import render_composite_video
    from shell_v40 import assemble_v40_shell_html
    from voice_engine import align_beats_and_captions, extract_word_timestamps

    work_dir = OUT_ROOT / f"reel_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    tone_guide = TONE_STYLE_GUIDES.get(tone_style, TONE_STYLE_GUIDES["mentor_blend"])
    is_duet = reel_format == "duet"

    print(f"\n========== [ACCOUNT #4 RELATIONSHIP STORY REEL ({reel_format.upper()})] {topic} ==========", flush=True)
    print(
        f"  Voice: Fish Audio {fish_model} | Female={voice_id}"
        + (f" + Male={male_voice_id}" if is_duet else "")
        + f" | Speed={speed}x | Tone={tone_style} | SFX={sfx_style} ({sfx_volume})",
        flush=True,
    )

    duet_instructions = (
        f"""MULTI-SPEAKER DIALOGUE FORMAT (NATIVE FISH AUDIO S3 PRO):
- `<|speaker:0|>` = Naomi (warm female narrator, wise life mentor, and female partner).
- `<|speaker:1|>` = Deep, grounded male partner voice.
- Start EVERY beat's `spoken` text with `<|speaker:0|>` or `<|speaker:1|>` (and switch tags whenever the speaker changes inside a beat!).
- Beat 1 (Scene Hook, `<|speaker:0|>`): Set the quiet late-night scene (e.g., `"It is eleven fourteen at night. Left on read, two hours ago. And when you finally pick up the phone, it goes like this."`).
- Beat 2 (The Conflict Exchange, `<|speaker:0|>` THEN `<|speaker:1|>`): Realistic 2-line couple tension — anxious protest vs tired avoidant pullback!
- Beat 3 (Mentor Freeze-Frame & The Loop, `<|speaker:0|>`): Naomi pauses the scene (`"Pause right there."`) with warm, grounded life-mentor clarity explaining BOTH nervous systems without blaming either partner.
- Beat 4 (Vulnerable Emotional Truth, `<|speaker:0|>`): Naomi dips softly into a quiet, slightly breathy intimate tone (`"Neither of them is the villain. They are just protecting old wounds."`) then invites us to replay the exact same night.
- Beat 5 (The Secure Repair Dialogue, `<|speaker:0|>` THEN `<|speaker:1|>`): Replay the couple exchange with calm vulnerability + warm male reassurance!
- Beat 6 (Timeless Takeaway & Quiet Close, `<|speaker:0|>`): Grounded mentor truth + gentle save/send-to-your-partner close."""
        if is_duet
        else """SOLO STORYTELLING FORMAT (NAOMI):
- Beat 1 (The Specific Moment, 0s): Vivid late-night scene hook (`"It is eleven fourteen at night. Left on read, two hours ago."`).
- Beat 2 (The Inner Spiral & Impulse): Internal thought spiral + the protest text you almost send.
- Beat 3 (The Mentor Pivot & Hidden Loop): Calmly pause the story and reveal the anxious-avoidant nervous-system loop WITHOUT blaming either partner.
- Beat 4 (Inside Both People): Contrast what both partners are silently protecting underneath (dip briefly into soft breathy intimacy on the empathy line).
- Beat 5 (The Exact Rewrite): Give the concrete, word-for-word secure text rewrite.
- Beat 6 (Life-Mentor Takeaway & Quiet Close): One unforgettable emotional truth + gentle save/send-to-your-partner close."""
    )

    # 1. Longer Storytelling Script (~65-85s, 140-175 spoken words, 6 emotional beats)
    sb_prompt = f"""You are the Lead Writer & Director for {brand}, a high-trust English relationship & attachment psychology Instagram Reel channel (blending @the.holistic.psychologist's clarity with cinematic late-night storytelling and grounded life-mentor warmth).
Write a rich, immersive 65-85 second storytelling voiceover Reel storyboard (6 beats, ~140-175 spoken words total excluding speaker/bracket tags).

TOPIC: {topic}
BRAND HANDLE: {brand}

{duet_instructions}

WRITING & PRONUNCIATION RULES:
- PRONUNCIATION SAFETY: Never write standalone ambiguous homographs like `"Read, two hours ago"` (TTS reads `"reed"`). Always give clear context like `"Left on read, two hours ago"` or `"Marked as read"`.
- Warm, unhurried, deeply human US English. NO robotic therapy jargon, NO hype, NO exclamation marks.
- DYNAMIC VOCAL DIRECTION (`{tone_style}`):
{tone_guide}

RETURN STRICT JSON ONLY:
{{
  "theme": {{
    "accent_hex": "#E8B88A",
    "accent2_hex": "#7AB394",
    "mood": "Warm candlelit evening linen shifting to serene morning sage"
  }},
  "image_prompt_1": "Minimalist warm editorial gouache illustration of two people sitting near a quiet evening apartment window holding phones in soft amber lamplight, deep espresso shadows, clean negative space, ZERO text",
  "image_prompt_2": "Minimalist warm editorial gouache illustration of morning sunlight streaming across a quiet wooden table with two ceramic tea cups and soft sage leaves, calm peaceful atmosphere, ZERO text",
  "highlight_keywords": ["read", "silence", "abandonment", "breathe", "villain", "wounds", "spiraling", "care", "safe", "love"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_6", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Warm, resonant storytelling IG Reel caption (110-150 words) mirroring the anxious-avoidant late-night conversation & exact secure rewrite, ending with 'Save this for the night you need it, or send it to someone you are building a safer love with.' + educational psychology note + 5 hashtags (#attachmentstyles #relationshippsychology #healthycommunication #anxiousattachment #secureattachment)."
}}"""

    raw_sb = call_gpt62("You are an empathetic Relationship Storytelling Director. Return ONLY valid JSON.", sb_prompt, expect_json=True)
    m_sb = re.search(r"\{.*\}", raw_sb, re.DOTALL)
    sb = json.loads(m_sb.group(0) if m_sb else raw_sb)
    (work_dir / "storyboard_rel.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Generate 2 Warm Editorial Gouache Backdrops (reuse sample_001 warm art if present!)
    cached_bg1 = OUT_ROOT / "sample_001_anxious_avoidant" / "reel_bg_warm.jpg"
    if cached_bg1.exists() and not (work_dir / "l2_scene_1.jpg").exists():
        shutil.copy2(cached_bg1, work_dir / "l2_scene_1.jpg")
    elif not (work_dir / "l2_scene_1.jpg").exists():
        generate_l2_openai_image(sb["image_prompt_1"], work_dir / "l2_scene_1.jpg", model=img_model, orientation="portrait")
    if not (work_dir / "l2_scene_2.jpg").exists():
        generate_l2_openai_image(sb["image_prompt_2"], work_dir / "l2_scene_2.jpg", model=img_model, orientation="portrait")

    # 3. Synthesize Warm Storytelling Voiceover (Solo Naomi or Native s3-pro Naomi+Male Duet @ 1.00x)
    full_script = " ".join(b["spoken"].strip() for b in sb["beats"])
    vo_mp3 = work_dir / "voiceover_rel.mp3"
    vo_target = [voice_id, male_voice_id] if is_duet else voice_id
    vo_profile = "relationship_duet" if is_duet else "relationship"
    vo_info = synthesize_voiceover(
        full_script, vo_mp3, voice_id=vo_target, fish_model=fish_model, speed=speed, profile=vo_profile
    )
    print(f"  [Voice] Synthesized -> {vo_info}", flush=True)

    whisper_json = work_dir / "whisper_rel.json"
    extract_word_timestamps(vo_mp3, whisper_json, handle_fix=brand)
    al = align_beats_and_captions(sb["beats"], whisper_json, keywords=sb.get("highlight_keywords", []), handle_fix=brand)
    (work_dir / "alignment_rel.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [Whisper] Total duration = {al['duration']:.2f}s | Beats = {al['beat_starts']}", flush=True)

    # 4. Bespoke Warm Editorial Motion Graphics Stage inside V4.0 Iron Shell (#creative-stage 880x772)
    beat_summary = [
        {
            "i": i,
            "start": al["beat_starts"][i],
            "spoken": re.sub(r"\[[^\]]+\]", "", re.sub(r"<\|[^|]+\|>", "", b["spoken"])).strip(),
            "visual": b["visual_concept"],
        }
        for i, b in enumerate(sb["beats"])
    ]
    n_beats = len(sb["beats"])
    stage_prompt_base = f"""Build a deeply warm, serene, emotionally gripping animated stage inside `#creative-stage` (`width: 880px; height: 772px; position: relative; overflow: hidden;`) for a Relationship Storytelling Reel ({brand}).

AESTHETIC MANDATE (CRITICAL — STRICTLY NON-TECH!):
- Palette: Warm Linen floating cards (`rgba(247, 242, 234, 0.96)`, soft `border-radius: 26px` corners, soft cinematic drop-shadow!), Espresso ink (`#2B211C`), Terracotta accent (`#A65038`), Calm Sage (`#486B5A`), Warm Sand (`#E8B88A`).
- CRITICAL FLOATING STAGE RULE: Keep `#creative-stage` `background: transparent`! NEVER paint an opaque square box behind the rounded linen card — let the full-bleed evening/morning illustration glow cinematically behind the floating card!
- ZERO cyberpunk, ZERO neon cyan/purple, ZERO code/terminal UI! Think A24 Film Journal + Apple Notes + realistic iMessage dialogue cards!
- Typography: Use Georgia/serif for emotional headlines and clean sans-serif for crisp iMessage chat bubbles & speaker pills (`HER` / `HIM` / `THE PAUSE` / `SECURE SHIFT`) with minimum 22px body and 26-30px chat bubbles.
- LAYOUT SAFETY: Keep >= 16px margin inside `880x772`. Use HTML Flexbox for ALL cards, badges, chat bubbles, and buttons (NEVER fixed-width SVG `<rect>` pills!). Use SVG ONLY for delicate connecting arrows/loop arcs or strike-through lines.
- ANIMATION CONTRACT:
  - Define {n_beats} `.scene` containers (`#scene-0` .. `#scene-{n_beats - 1}`) inside `#creative-stage` with `position: absolute; inset: 16px; display: flex; flex-direction: column; justify-content: center; opacity: 0; pointer-events: none;`.
  - Implement `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` deterministically from `(t, beatIdx, localT, prog)` ONLY (NO CSS animations/transitions/setInterval!).
  - Cross-fade scenes crisply in `0.38s` using `localT` (NOT slow `prog` ramps that cause ghosting!) and make element reveals reach 100% opacity swiftly within `0.5-0.8s` right as each speaker enters:
    - Beat 0: Late-night lock-screen / iMessage header `"11:14 PM · Read 2 hours ago"` + quiet breathing pulse
    - Beat 1: Two-person conflict dialogue card — `HER` anxious terracotta bubble appears first (`prog` 0.05→0.45), then `HIM` guarded slate-espresso bubble appears (`prog` 0.48→0.85)
    - Beat 2: Equal-height 2-column nervous-system breakdown ("Anxious Nervous System · Silence = Abandonment" vs "Avoidant Nervous System · Urgency = Failure") fading in calmly left then right
    - Beat 3: Serene full-width warm linen empathy card ("Neither of them is the villain. Two nervous systems protecting old wounds.") with gentle spotlight glow
    - Beat 4: Secure repair dialogue card — `HER` calm sage vulnerable bubble slides in first (`prog` 0.05→0.45), followed by `HIM` warm reassuring reply bubble (`prog` 0.48→0.85)
    - Beat 5: Quiet warm linen takeaway card + gentle save/send cue for `{brand}`

BEATS & EXACT TIMING:
{json.dumps(beat_summary, indent=2, ensure_ascii=False)}

RETURN STRICT JSON ONLY:
{{"css": "...", "html": "...", "js": "..."}}"""

    html_path = None
    last_err = None
    for attempt in range(1, 3):
        p_full = stage_prompt_base + (f"\nPREVIOUS SMOKE TEST ERROR — FIX IMMEDIATELY:\n{last_err}" if last_err else "")
        raw_b = call_gpt62(
            "You are a warm editorial motion-graphics engineer crafting serene relationship storytelling Reels. Return ONLY valid JSON with keys css, html, js.",
            p_full,
            expect_json=True,
        )
        m_b = re.search(r"\{.*\}", raw_b, re.DOTALL)
        bundle = json.loads(m_b.group(0) if m_b else raw_b)
        html_path = assemble_v40_shell_html(work_dir, sb, al, bundle, width=1080, height=1920)
        try:
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)
            print(f"  [Relationship Reel QA] PASSED smoke test on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [Relationship Reel QA] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 2:
                raise

    assert html_path is not None
    cap_path = work_dir / "caption.txt"
    cap_path.write_text(sb["caption"], encoding="utf-8")

    # 5. Full Broadcast 30fps Render (Warm Felt-Piano BGM + Whisper-Soft Paper-Turn SFX)
    out_mp4 = work_dir / f"REL_001_{slug}.mp4"
    render_composite_video(
        html_path, out_mp4, vo_mp3, al["duration"],
        fps=30, width=1080, height=1920, beat_times=al["transition_times"],
        bgm_dir=WARM_BGM_DIR, bgm_volume=bgm_volume,
        sfx_style=sfx_style, sfx_volume=sfx_volume,
    )
    print(f"  [DONE] Broadcast Relationship Storytelling Reel rendered -> {out_mp4}", flush=True)
    return {
        "work_dir": str(work_dir),
        "mp4": str(out_mp4),
        "caption": str(cap_path),
        "duration_s": al["duration"],
        "reel_format": reel_format,
        "voice_id": vo_target,
        "fish_model": fish_model,
        "tone_style": tone_style,
        "sfx_style": sfx_style,
        "sfx_volume": sfx_volume,
        "bgm_volume": bgm_volume,
        "speed": speed,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["carousel", "reel"], default="carousel")
    ap.add_argument("--topic", default="The Anxious-Avoidant Texting Loop (And the Text That Breaks It)")
    ap.add_argument("--slug", default="sample_001_anxious_avoidant")
    ap.add_argument("--brand", default="@securepatterns")
    ap.add_argument("--voice-id", default=RELATIONSHIP_VOICE_ID)
    ap.add_argument("--male-voice-id", default=RELATIONSHIP_MALE_VOICE_ID)
    ap.add_argument("--speed", type=float, default=RELATIONSHIP_VOICE_SPEED)
    ap.add_argument("--tone-style", choices=["mentor_blend", "quiet_breathy", "natural"], default="mentor_blend")
    ap.add_argument("--reel-format", choices=["duet", "solo"], default="duet")
    ap.add_argument("--fish-model", default="s3-pro")
    ap.add_argument("--sfx-style", choices=["soft_paper", "none", "tech"], default="soft_paper")
    ap.add_argument("--sfx-volume", type=float, default=0.11)
    ap.add_argument("--bgm-volume", type=float, default=0.11)
    args = ap.parse_args()
    if args.mode == "reel":
        res = produce_relationship_reel(
            args.topic, args.slug, args.brand,
            voice_id=args.voice_id, male_voice_id=args.male_voice_id,
            speed=args.speed, tone_style=args.tone_style,
            reel_format=args.reel_format, fish_model=args.fish_model,
            sfx_style=args.sfx_style, sfx_volume=args.sfx_volume,
            bgm_volume=args.bgm_volume,
        )
    else:
        res = generate_relationship_sample(args.topic, args.slug, args.brand)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
