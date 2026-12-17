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
    RELATIONSHIP_STORY_FISH_VOICE_ID,
    synthesize_voiceover,
)

RELATIONSHIP_VOICE_ID = RELATIONSHIP_FISH_VOICE_ID  # Fish Official Naomi: cbc3add1f54546e6a4a1964bacb8b122 (Line 2 Duet/Advice)
RELATIONSHIP_MALE_VOICE_ID = RELATIONSHIP_MALE_FISH_VOICE_ID  # Fish Official Deep Warm Male: b1b4f30bc0f04d1ea366f0c209a0ed5f (Line 2 Duet)
RELATIONSHIP_STORY_VOICE_ID = RELATIONSHIP_STORY_FISH_VOICE_ID  # Fish Voice: a66157c89b19428d98fe4db9bba3431a (Line 3 Storytelling)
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
    llm_model: str = "gpt-6.3-astra",
    sfx_style: str = "soft_paper",
    sfx_volume: float = 0.11,
    bgm_volume: float = 0.11,
    prep_only: bool = False,
) -> dict:
    """
    Produce a full 30fps broadcast Relationship Reel MP4:
      - `duet`: Line 2 — Couple Dialogue Conflict -> Mentor Insight -> Secure Repair Replay
      - `story`: Line 3 — Cinematic Late-Night Micro-Storytelling (unhurried narrative arc, vivid sensory details, quiet emotional punch — zero preachy checklist!)
      - `solo`: Solo Naomi Storytelling + Advice
    Uses `gpt-6.3-astra` (or `gpt-6.2-sol`) with ONLY hard Reels technical limits so the model has full visual & narrative freedom!
    """
    import shutil
    from autopilot_factory import call_llm_with_usage, smoke_test_v40_stage
    from compositor import render_composite_video
    from shell_v40 import assemble_v40_shell_html
    from voice_engine import align_beats_and_captions, extract_word_timestamps

    work_dir = OUT_ROOT / f"reel_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    tone_guide = TONE_STYLE_GUIDES.get(tone_style, TONE_STYLE_GUIDES["mentor_blend"])
    use_multi_speaker = reel_format in ("duet", "story")
    effective_voice_id = voice_id
    cost_ledger: dict = {"llm_calls": [], "images": 0, "tts_usd": 0.0, "whisper_usd": 0.0}

    print(f"\n========== [ACCOUNT #4 RELATIONSHIP REEL ({reel_format.upper()} | {llm_model})] {topic} ==========", flush=True)
    print(
        f"  Voice: Fish Audio {fish_model} | Female={effective_voice_id}"
        + (f" + Male={male_voice_id}" if use_multi_speaker else "")
        + f" | Speed={speed}x | Tone={tone_style} | SFX={sfx_style} ({sfx_volume})",
        flush=True,
    )

    if reel_format == "story":
        format_instructions = """PURE CINEMATIC STORYTELLING FORMAT (LINE 3 — NOT AN ADVICE LISTICLE!):
- Tell ONE unforgettable, specific, quiet real-life relationship micro-story from start to finish (~55–70 seconds, ~140–170 spoken words across 5–6 beats).
- Think A24 short film / Modern Love column / late-night fireside storytelling. NO therapy buzzwords ("anxious-avoidant", "attachment style"), NO bullet-point checklist, NO preachy advice!
- Let the emotional truth emerge organically from small, concrete human details (a cold cup of coffee, a jacket left on a chair, a quiet car ride home, the exact night someone stopped asking to be heard).
- `<|speaker:0|>` = Naomi (primary intimate storyteller — dynamically shifting between `[Quiet, low, softly voiced, a little breathy, not whispering]` during tender sensory memories and `[warm, steady, grounded, resonant]` during moments of quiet realization).
- `<|speaker:1|>` = Optional brief raw spoken line (1 short realistic line from the male partner at the emotional pivot, e.g. `"I think we're getting better at this."`, so the story feels startlingly alive!).
- End with ONE hauntingly memorable, warm final line that makes viewers sit in silence for 2 seconds and hit Save."""
    elif reel_format == "duet":
        format_instructions = """MULTI-SPEAKER DIALOGUE & REPAIR FORMAT (LINE 2 — ADVICE + REPLAY):
- `<|speaker:0|>` = Naomi (warm female narrator, wise life mentor, and female partner).
- `<|speaker:1|>` = Deep, grounded male partner voice.
- Start EVERY beat's `spoken` text with `<|speaker:0|>` or `<|speaker:1|>` (switch tags whenever the speaker changes).
- Arc (6 beats, ~140–170 words): Late-night scene hook -> 2-line raw couple conflict exchange -> Naomi mentor freeze-frame explaining both nervous systems -> soft breathy empathy beat -> secure repair dialogue replay -> grounded takeaway."""
    else:
        format_instructions = """SOLO STORYTELLING & ADVICE FORMAT (NAOMI):
- 6 beats (~135–165 words): Vivid late-night scene -> internal spiral -> mentor pause & hidden pattern -> soft breathy empathy -> concrete words to say instead -> grounded life-mentor closing truth."""

    # 1. Storyboard & Script (Creative Freedom + Exact Technical Output Schema)
    sb_prompt = f"""You are an acclaimed Creative Director & Storyteller for {brand}, a high-trust English relationship & human connection Instagram Reel channel.
Craft an extraordinary 55–70 second vertical Reel storyboard (5–6 beats, ~140–170 spoken words total excluding speaker/bracket tags).

TOPIC / SEED: {topic}
BRAND HANDLE: {brand}

{format_instructions}

ESSENTIAL TECHNICAL & CRAFT CONSTRAINTS ONLY (everything else is yours to invent freely):
- PACING, PAUSES & INFLECTION (CRITICAL): Never rush sentence after sentence! Give the story real room to breathe — vary emotional vocal tags across EVERY beat (e.g. `[Warm, calm, intimate, unhurried]` -> `[reflective, slower pace]` -> `[Quiet, low, softly voiced, a little breathy, not whispering]` -> `[soft, tender, slight pause]` -> `[brief pause, quiet, deeply grounded with a gentle falling ending]`), insert `[short pause]` or ellipses `...` before emotional turns, and NEVER repeat the exact same `[bracket]` tag on consecutive beats!
- PRONUNCIATION SAFETY: Never write standalone ambiguous homographs like `"Read, two hours ago"` or `"a little tear"` (use `"Left on read, two hours ago"` / `"a little rip"`).
- Keep English deeply natural, literary yet conversational, zero clichés, zero exclamation marks.
- `image_prompt_1` and `image_prompt_2` must describe rich, atmospheric, painterly/cinematic vertical scenes with clean negative space and ZERO text, ZERO letters, ZERO watermarks.

RETURN STRICT JSON ONLY:
{{
  "theme": {{
    "accent_hex": "#E8B88A",
    "accent2_hex": "#7AB394",
    "mood": "Short poetic mood description"
  }},
  "image_prompt_1": "Atmospheric painterly vertical scene 1 (warm evening light, deep shadows, generous negative space, ZERO text)",
  "image_prompt_2": "Atmospheric painterly vertical scene 2 (quiet dawn/late-night shift, emotional resonance, ZERO text)",
  "highlight_keywords": ["8-10 emotionally resonant single words from the script"],
  "beats": [
    {{"id": "beat_1", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_2", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_3", "bg_slot": 1, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_4", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_5", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}},
    {{"id": "beat_6", "bg_slot": 2, "spoken": "...", "visual_concept": "..."}}
  ],
  "caption": "Resonant US English IG Reel caption (90–140 words) deepening the story without summarizing it clinically, ending with a gentle save/share line + 5 niche hashtags."
}}"""

    raw_sb, u_sb = call_llm_with_usage(
        "You are an A24-caliber Relationship Storyteller & Creative Director. Return ONLY valid JSON.",
        sb_prompt,
        model=llm_model,
        expect_json=True,
    )
    cost_ledger["llm_calls"].append({"step": "storyboard", **u_sb})
    m_sb = re.search(r"\{.*\}", raw_sb, re.DOTALL)
    sb = json.loads(m_sb.group(0) if m_sb else raw_sb)
    (work_dir / "storyboard_rel.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Generate 2 Pure Atmospheric Backdrops (raw_prompt=True so zero tech lighting is injected!)
    if not (work_dir / "l2_scene_1.jpg").exists():
        generate_l2_openai_image(sb["image_prompt_1"], work_dir / "l2_scene_1.jpg", model=img_model, orientation="portrait", raw_prompt=True)
        cost_ledger["images"] += 1
    if not (work_dir / "l2_scene_2.jpg").exists():
        generate_l2_openai_image(sb["image_prompt_2"], work_dir / "l2_scene_2.jpg", model=img_model, orientation="portrait", raw_prompt=True)
        cost_ledger["images"] += 1

    # 3. Synthesize Warm Storytelling Voiceover with natural pauses & rising-falling cadence
    from voice_engine import enhance_storytelling_pacing
    full_script = enhance_storytelling_pacing(sb["beats"], preserve_speakers=use_multi_speaker)
    vo_mp3 = work_dir / "voiceover_rel.mp3"
    vo_target = [effective_voice_id, male_voice_id] if use_multi_speaker else effective_voice_id
    vo_profile = "relationship_duet" if use_multi_speaker else "relationship"
    vo_info = synthesize_voiceover(
        full_script, vo_mp3, voice_id=vo_target, fish_model=fish_model, speed=speed, profile=vo_profile
    )
    print(f"  [Voice] Synthesized -> {vo_info}", flush=True)
    if vo_info.get("provider") == "fish_audio":
        cost_ledger["tts_usd"] = round((vo_info.get("utf8_bytes", 0) / 1e6) * 15.0, 5)
    else:
        cost_ledger["tts_usd"] = 0.006

    whisper_json = work_dir / "whisper_rel.json"
    extract_word_timestamps(vo_mp3, whisper_json, handle_fix=brand)
    al = align_beats_and_captions(sb["beats"], whisper_json, keywords=sb.get("highlight_keywords", []), handle_fix=brand)
    cost_ledger["whisper_usd"] = round((al["duration"] / 60.0) * 0.006, 5)
    (work_dir / "alignment_rel.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [Whisper] Total duration = {al['duration']:.2f}s | Beats = {al['beat_starts']}", flush=True)

    # 4. High-Freedom Creative Stage Design by GPT-6.3 Astra (ONLY Essential Reels Constraints!)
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
    stage_prompt_base = f"""You are a world-class Motion Designer & Visual Storyteller creating the animated centerpiece for an Instagram Reel ({brand}) inside `#creative-stage`.

GIVE THIS REEL A GENUINE SOUL — YOU HAVE FULL CREATIVE FREEDOM on layout, visual metaphors, typography, SVG craft, pacing, and mood!
Surprise the viewer with bespoke, poetic, cinema-grade visual storytelling (editorial typography, delicate hand-crafted SVG scenes/motifs, intimate journal notes, subtle chat fragments, memory timelines, warm light choreography — whatever best serves THIS exact story!). Avoid generic cookie-cutter boxes or tech/cyberpunk tropes.

HARD REELS TECHNICAL LIMITS (ONLY THESE ARE FIXED):
1. Canvas: Your HTML is injected DIRECTLY INSIDE the outer shell's existing `#creative-stage` container (`880px x 772px`, transparent, sitting inside the Meta IG Safe Zone above a full-bleed animated background illustration + below a progress bar + above keyword-pop subtitles). Return ONLY the inner `.scene` elements — do NOT wrap them in `<div id="creative-stage">` and do NOT override `#creative-stage`'s `position`/`top`/`left` in CSS! Keep stage background transparent so the full-bleed artwork glows behind your floating visual elements.
2. Safe Margin & Zero Overflow: Keep all text/elements >= 16px inside `880x772` so nothing clips. Use HTML Flexbox/Grid for text cards/pills (NEVER fixed-width SVG `<rect>` behind variable text); use SVG freely for bespoke illustrations, organic curves, line art, or motion metaphors.
3. Mobile Legibility: Minimum body font size `22px`, strong contrast against warm linen or translucent dark-espresso glass surfaces.
4. Deterministic Frame Clock (REQUIRED for 30fps headless capture):
   - Define `{n_beats}` `.scene` elements (`#scene-0` .. `#scene-{n_beats - 1}`) positioned `position: absolute; inset: 0;` inside `#creative-stage`.
   - Implement `window.renderCreative = function(t, beatIdx, localT, prog, BEATS) {{ ... }}` computed 100% deterministically from `(t, beatIdx, localT, prog)` — ZERO CSS animations, ZERO CSS transitions, ZERO `setInterval`/`requestAnimationFrame`.
   - `#scene-0` MUST be clearly visible and gripping right at `t = 0.00s` (Frame 0 = IG Reels cover!).
   - Cross-fade beats crisply in `<= 0.4s` using `localT` (NOT slow `prog` ramps that cause ghosting!), and make key elements arrive swiftly (`0.4–0.8s`) in sync with the narration.
   - Include `{brand}` tastefully on the final scene only.

STORY BEATS & EXACT TIMING:
{json.dumps(beat_summary, indent=2, ensure_ascii=False)}

RETURN STRICT JSON ONLY:
{{"css": "...", "html": "...", "js": "..."}}"""

    html_path = None
    last_err = None
    for attempt in range(1, 3):
        p_full = stage_prompt_base + (f"\nPREVIOUS SMOKE TEST ERROR — FIX IMMEDIATELY:\n{last_err}" if last_err else "")
        raw_b, u_stage = call_llm_with_usage(
            "You are an A24 / NYT-caliber Motion Graphics Director. Return ONLY valid JSON with keys css, html, js.",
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

    # Compute exact cost ledger
    llm_usd = sum(c["cost_usd"] for c in cost_ledger["llm_calls"])
    img_usd = cost_ledger["images"] * 0.0348
    cost_ledger["llm_usd"] = round(llm_usd, 5)
    cost_ledger["img_usd_est"] = round(img_usd, 5)
    cost_ledger["openai_total_usd"] = round(llm_usd + img_usd + cost_ledger["whisper_usd"] + (cost_ledger["tts_usd"] if vo_info.get("provider") == "openai" else 0.0), 5)
    cost_ledger["grand_total_usd"] = round(llm_usd + img_usd + cost_ledger["whisper_usd"] + cost_ledger["tts_usd"], 5)
    (work_dir / "cost_ledger.json").write_text(json.dumps(cost_ledger, indent=2), encoding="utf-8")
    print(f"  [COST LEDGER] OpenAI=${cost_ledger['openai_total_usd']:.4f} | Fish=${cost_ledger['tts_usd']:.4f} | Total=${cost_ledger['grand_total_usd']:.4f}", flush=True)

    out_mp4 = work_dir / f"REL_{slug}.mp4"
    if not prep_only:
        render_composite_video(
            html_path, out_mp4, vo_mp3, al["duration"],
            fps=30, width=1080, height=1920, beat_times=al["transition_times"],
            bgm_dir=WARM_BGM_DIR, bgm_volume=bgm_volume,
            sfx_style=sfx_style, sfx_volume=sfx_volume,
        )
        print(f"  [DONE] Broadcast Relationship Reel rendered -> {out_mp4}", flush=True)

    return {
        "work_dir": str(work_dir),
        "html": str(html_path),
        "mp4": str(out_mp4) if not prep_only else None,
        "caption": str(cap_path),
        "duration_s": al["duration"],
        "reel_format": reel_format,
        "llm_model": llm_model,
        "voice_id": vo_target,
        "fish_model": fish_model,
        "tone_style": tone_style,
        "sfx_style": sfx_style,
        "cost_ledger": cost_ledger,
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
    ap.add_argument("--reel-format", choices=["duet", "story", "solo"], default="duet")
    ap.add_argument("--fish-model", default="s3-pro")
    ap.add_argument("--model", default="gpt-6.3-astra")
    ap.add_argument("--sfx-style", choices=["soft_paper", "none", "tech"], default="soft_paper")
    ap.add_argument("--sfx-volume", type=float, default=0.11)
    ap.add_argument("--bgm-volume", type=float, default=0.11)
    ap.add_argument("--prep-only", action="store_true")
    args = ap.parse_args()
    if args.mode == "reel":
        res = produce_relationship_reel(
            args.topic, args.slug, args.brand,
            voice_id=args.voice_id, male_voice_id=args.male_voice_id,
            speed=args.speed, tone_style=args.tone_style,
            reel_format=args.reel_format, fish_model=args.fish_model,
            llm_model=args.model, sfx_style=args.sfx_style,
            sfx_volume=args.sfx_volume, bgm_volume=args.bgm_volume,
            prep_only=args.prep_only,
        )
    else:
        res = generate_relationship_sample(args.topic, args.slug, args.brand)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
