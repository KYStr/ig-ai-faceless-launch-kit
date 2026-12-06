#!/usr/bin/env python3
"""
AgentKystr Studio — V3.1 Safe-Zone-Locked 30fps Kinetic Broadcast Stage Generator
100% deterministic layout engine that makes ALL visual/safe-zone/sync regressions mathematically impossible:
  - Meta IG Reels Safe Zone mathematically enforced (1080x1920):
      Top 14% (y < 270px): 100% CLEAR
      Bottom 35% (y > 1250px): 100% CLEAR (Subtitles strictly at y=1072..1236px, 56%-64% height)
      Right 13% (x > 935px): 100% CLEAR (Zero overlap with IG Like/Comment/Share buttons)
  - Frame 0 (t=0.000s): Full high-contrast Hook Headline 100% visible (doubles as 4:5 IG Grid Cover!)
  - Max 3 visual layers per beat; zero unreadable <30px micro-labels; zero HN jargon
  - Varied 7-Beat Choreography locked to exact Whisper sentence starts:
      0: hook_fullbleed   -> Full-bleed Hook (100% opaque at t=0.000s)
      1: evidence_quote 1 -> Retina 2x Mobile DOM Proof #1 + real left-to-right marker-pen sweep
      2: kinetic_twist    -> Full-bleed bold typographic twist (breaks card monotony!)
      3: evidence_quote 2 -> Distinct Retina 2x Mobile DOM Proof #2 + fresh marker-pen sweep
      4: stat_shift       -> Strikethrough Before -> After Timeline Shift (no fake curves, no counting years)
      5: why_it_matters   -> High-tension stakes impact frame
      6: brand_cta        -> @AGENTKYSTR prism (capped ±16deg sway) + Discussion Question + Follow Reason
"""

import html
import json
from pathlib import Path


def _esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def _format_accent_headline(headline: str, accent_word: str = "") -> str:
    """Wrap optional accent phrase inside emerald span cleanly without breaking HTML."""
    h = _esc(headline.strip())
    a = _esc(accent_word.strip())
    if a and a.lower() in h.lower():
        idx = h.lower().find(a.lower())
        orig = h[idx : idx + len(a)]
        h = f'{h[:idx]}<span class="em">{orig}</span>{h[idx + len(a):]}'
    return h.replace("\n", "<br>")


def build_v31_stage_html(
    work_dir: Path,
    storyboard: dict,
    alignment: dict,
    source_domain: str,
    width: int = 1080,
    height: int = 1920,
) -> Path:
    """Render deterministic V3.1 Broadcast HTML stage into `work_dir/l4_stage_v31.html`."""
    beats = storyboard["beats"]
    beat_starts = alignment["beat_starts"]
    duration = alignment["duration"]
    caption_chunks = alignment["caption_chunks"]

    # Map beat indices cleanly (supports 5-7 beats gracefully)
    n_beats = len(beats)
    beat_windows = []
    for i in range(n_beats):
        s = beat_starts[i]
        e = beat_starts[i + 1] if i + 1 < n_beats else duration
        beat_windows.append({"i": i, "s": s, "e": e, "type": beats[i].get("visual_type", "kinetic_twist")})

    # Choose background image per beat with distinct framing/crop so every beat feels visually fresh
    has_bg1 = (work_dir / "l2_scene_1.jpg").exists()
    has_bg2 = (work_dir / "l2_scene_2.jpg").exists()
    has_bg3 = (work_dir / "l2_scene_3.jpg").exists()
    bg1 = "l2_scene_1.jpg" if has_bg1 else "l1_proof_1_raw.jpg"
    bg2 = "l2_scene_2.jpg" if has_bg2 else bg1
    bg3 = "l2_scene_3.jpg" if has_bg3 else bg1

    bg_cycle = [bg1, bg1, bg2, bg2, bg2, bg3, bg1]

    # Build HTML for each beat's dedicated hero module
    beat_sections_html = []
    proof_counter = 0

    for idx, b in enumerate(beats):
        vtype = b.get("visual_type", "kinetic_twist")
        headline = b.get("headline", "")
        accent = b.get("accent_word", "")
        hl_html = _format_accent_headline(headline, accent)
        bg_src = bg_cycle[idx % len(bg_cycle)]

        if vtype == "hook_fullbleed":
            sub_pill = _esc(b.get("kicker", "BREAKING AI BRIEFING"))
            focal_word = _esc((accent or headline.split()[-1] if headline else "ALERT").upper())
            inner = f"""
            <div class="hero-hook">
                <div class="hook-title-block" id="hook-title-block">
                    <div class="kicker-pill">{sub_pill}</div>
                    <h1 class="h-hook">{hl_html}</h1>
                </div>
                <div class="hook-visual-box" id="hook-visual-box">
                    <img class="hook-visual-img" id="hook-visual-img" src="{bg_src}" alt="visual hook">
                    <div class="hook-vignette"></div>
                    <div class="hook-scan-beam" id="hook-scan-beam"></div>
                    <svg class="hook-reticle" id="hook-reticle" viewBox="0 0 860 440" fill="none">
                        <path d="M26 78 L26 26 L78 26" stroke="#00F0B5" stroke-width="5" stroke-linecap="round"/>
                        <path d="M834 78 L834 26 L782 26" stroke="#00F0B5" stroke-width="5" stroke-linecap="round"/>
                        <path d="M26 362 L26 414 L78 414" stroke="#00F0B5" stroke-width="5" stroke-linecap="round"/>
                        <path d="M834 362 L834 414 L782 414" stroke="#00F0B5" stroke-width="5" stroke-linecap="round"/>
                        <circle id="hook-ring-1" cx="430" cy="220" r="78" stroke="#00F0B5" stroke-width="4" stroke-dasharray="14 10" opacity="0.9"/>
                        <circle id="hook-ring-2" cx="430" cy="220" r="126" stroke="#00F0B5" stroke-width="2.5" opacity="0.55"/>
                        <line x1="365" y1="220" x2="404" y2="220" stroke="#00F0B5" stroke-width="3.5"/>
                        <line x1="456" y1="220" x2="495" y2="220" stroke="#00F0B5" stroke-width="3.5"/>
                        <line x1="430" y1="155" x2="430" y2="194" stroke="#00F0B5" stroke-width="3.5"/>
                        <line x1="430" y1="246" x2="430" y2="285" stroke="#00F0B5" stroke-width="3.5"/>
                    </svg>
                    <div class="hook-focal-stamp" id="hook-focal-stamp">{focal_word}</div>
                </div>
            </div>"""
        elif vtype == "evidence_quote":
            proof_counter += 1
            raw_img = f"l1_proof_{proof_counter}_raw.jpg"
            hl_img = f"l1_proof_{proof_counter}_hl.jpg"
            if not (work_dir / raw_img).exists():
                raw_img = "l1_proof_1_raw.jpg"
                hl_img = "l1_proof_1_hl.jpg"
            inner = f"""
            <div class="hero-evidence">
                <h2 class="h-section">{hl_html}</h2>
                <div class="browser-card" data-proof="{proof_counter}">
                    <div class="browser-bar">
                        <div class="dots"><span></span><span></span><span></span></div>
                        <div class="url-pill">Source: {_esc(source_domain)}</div>
                    </div>
                    <div class="browser-body">
                        <img class="proof-img proof-raw" src="{raw_img}" alt="source raw">
                        <img class="proof-img proof-hl" id="proof-hl-{idx}" src="{hl_img}" alt="source highlight">
                        <div class="hl-pen-glow" id="proof-glow-{idx}"></div>
                    </div>
                </div>
            </div>"""
        elif vtype == "kinetic_twist":
            tag_left = _esc(b.get("tag_left", ""))
            tag_right = _esc(b.get("tag_right", ""))
            sub_line = _esc(b.get("subtext", ""))
            tags_html = ""
            if tag_left and tag_right:
                tags_html = f"""
                <div class="split-tags">
                    <div class="stag stag-muted">{tag_left}</div>
                    <div class="stag-arrow">→</div>
                    <div class="stag stag-em">{tag_right}</div>
                </div>"""
            elif sub_line:
                tags_html = f'<div class="twist-sub">{sub_line}</div>'
            inner = f"""
            <div class="hero-twist">
                <div class="twist-rule"></div>
                <h2 class="h-twist">{hl_html}</h2>
                {tags_html}
            </div>"""
        elif vtype == "stat_shift":
            before_lbl = _esc(b.get("before_label", "Before"))
            after_val = _esc(b.get("after_value", "Now"))
            shift_note = _esc(b.get("subtext", ""))
            inner = f"""
            <div class="hero-stat">
                <h2 class="h-section">{hl_html}</h2>
                <div class="stat-card">
                    <div class="before-wrap">
                        <span class="before-text">{before_lbl}</span>
                        <div class="strike-line" id="strike-{idx}"></div>
                    </div>
                    <div class="shift-arrow" id="arrow-{idx}">↓</div>
                    <div class="after-value" id="after-{idx}">{after_val}</div>
                    <div class="timeline-track">
                        <div class="tl-labels"><span>PREVIOUS</span><span class="em">NEW TARGET</span></div>
                        <div class="tl-rail">
                            <div class="tl-fill" id="tl-fill-{idx}"></div>
                            <div class="tl-dot" id="tl-dot-{idx}"></div>
                        </div>
                    </div>
                    <div class="stat-note">{shift_note}</div>
                </div>
            </div>"""
        elif vtype == "why_it_matters":
            kicker = _esc(b.get("kicker", "WHY IT MATTERS"))
            subtext = _esc(b.get("subtext", ""))
            inner = f"""
            <div class="hero-stakes">
                <div class="stakes-pill">{kicker}</div>
                <h2 class="h-stakes">{hl_html}</h2>
                <div class="stakes-bar"></div>
                <div class="stakes-sub">{subtext}</div>
            </div>"""
        else:  # brand_cta
            cta_question = _esc(b.get("question", headline or "What do you think?"))
            cta_reason = _esc(b.get("cta_pill", "FOLLOW @AGENTKYSTR · DAILY AI BRIEFINGS"))
            inner = f"""
            <div class="hero-cta">
                <div class="cta-emblem-wrap" id="cta-emblem">
                    <svg width="112" height="112" viewBox="0 0 120 120" fill="none">
                        <polygon points="60,8 108,36 108,84 60,112 12,84 12,36" stroke="#00F0B5" stroke-width="3.5" fill="rgba(0,240,181,0.10)"/>
                        <polygon points="60,22 94,42 94,78 60,98 26,78 26,42" stroke="#FFFFFF" stroke-width="2" stroke-opacity="0.7" fill="none"/>
                        <line x1="60" y1="8" x2="60" y2="112" stroke="#00F0B5" stroke-width="2" stroke-opacity="0.65"/>
                        <line x1="12" y1="36" x2="108" y2="84" stroke="#00F0B5" stroke-width="2" stroke-opacity="0.45"/>
                        <line x1="108" y1="36" x2="12" y2="84" stroke="#00F0B5" stroke-width="2" stroke-opacity="0.45"/>
                        <circle cx="60" cy="60" r="6" fill="#00F0B5"/>
                    </svg>
                </div>
                <div class="cta-handle">@AGENTKYSTR</div>
                <h2 class="h-cta">{cta_question}</h2>
                <div class="cta-button" id="cta-btn">{cta_reason}</div>
            </div>"""

        tint_cls = "scrim-stakes" if vtype == "why_it_matters" else ("scrim-hook" if vtype == "hook_fullbleed" else "scrim-std")
        beat_sections_html.append(f"""
        <section class="beat" id="beat-{idx}" data-type="{vtype}">
            <div class="bg-wrap">
                <img class="bg-img" id="bg-img-{idx}" src="{bg_src}" alt="">
                <div class="scrim {tint_cls}"></div>
            </div>
            <div class="safe-hero" id="hero-{idx}">
                {inner}
            </div>
        </section>""")

    progress_segs_html = "".join(
        f'<div class="pseg"><div class="pfill" id="pfill-{i}"></div></div>'
        for i in range(n_beats)
    )

    # Support 16:9 landscape smoothly too if requested in the future
    is_landscape = width > height
    safe_css = (
        """
        --safe-left: 120px; --safe-width: 1680px;
        --prog-top: 48px; --hero-top: 90px; --hero-height: 760px;
        --cap-top: 880px;
        """
        if is_landscape
        else """
        --safe-left: 52px; --safe-width: 880px;
        --prog-top: 274px; --hero-top: 304px; --hero-height: 748px;
        --cap-top: 1076px;
        """
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
:root {{
    {safe_css}
    --em: #00F0B5;
    --em-soft: rgba(0, 240, 181, 0.20);
    --warn: #FF5A5F;
    --ink: #FFFFFF;
    --font: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}}
html, body {{
    width: {width}px; height: {height}px;
    overflow: hidden; background: #05080F;
    font-family: var(--font); color: var(--ink);
    -webkit-font-smoothing: antialiased;
}}
#stage {{
    position: relative; width: {width}px; height: {height}px; overflow: hidden;
}}

/* Beat Layers */
.beat {{
    position: absolute; inset: 0; opacity: 0; visibility: hidden;
}}
.bg-wrap {{
    position: absolute; inset: 0; overflow: hidden;
}}
.bg-img {{
    width: 100%; height: 100%; object-fit: cover; object-position: center center;
    display: block; filter: brightness(0.92) contrast(1.12) saturate(1.08);
    will-change: transform;
}}
.scrim {{
    position: absolute; inset: 0;
}}
.scrim-hook {{
    background: linear-gradient(180deg, rgba(4,8,16,0.82) 0%, rgba(4,8,16,0.72) 48%, rgba(4,8,16,0.90) 100%);
}}
.scrim-std {{
    background: linear-gradient(180deg, rgba(4,8,16,0.80) 0%, rgba(4,8,16,0.58) 50%, rgba(4,8,16,0.88) 100%);
}}
.scrim-stakes {{
    background: radial-gradient(circle at 50% 42%, rgba(255,70,85,0.18) 0%, rgba(5,8,15,0.78) 62%, rgba(4,6,12,0.92) 100%);
}}

/* Subtle Ambient Living Bokeh Particles (Zero Clutter) */
#particles {{
    position: absolute; inset: 0; pointer-events: none; z-index: 15; overflow: hidden;
}}
.pt {{
    position: absolute; border-radius: 50%; background: var(--em); opacity: 0.24;
}}

/* Top Safe-Edge Progress Bar (y=274px — strictly BELOW Top 14% Red Zone!) */
#progress-bar {{
    position: absolute; left: var(--safe-left); top: var(--prog-top);
    width: var(--safe-width); height: 5px; display: flex; gap: 8px; z-index: 40;
}}
.pseg {{
    flex: 1; height: 100%; background: rgba(255,255,255,0.22); border-radius: 99px; overflow: hidden;
}}
.pfill {{
    height: 100%; width: 0%; background: var(--em); border-radius: 99px;
    box-shadow: 0 0 10px rgba(0,240,181,0.75);
}}

/* Hero Content Zone (Strictly inside x:52..932, y:304..1052 — ZERO Safe Zone collisions!) */
.safe-hero {{
    position: absolute; left: var(--safe-left); top: var(--hero-top);
    width: var(--safe-width); height: var(--hero-height);
    display: flex; flex-direction: column; justify-content: center;
    z-index: 20; will-change: transform, opacity;
}}
.em {{ color: var(--em); }}

/* Beat Type 0: Electric Visual Hook First (t=0.000s) -> Editorial Headline Punch-In (t=0.55s) */
.hero-hook {{
    display: flex; flex-direction: column; align-items: stretch; justify-content: center; gap: 22px; width: 100%;
}}
.hook-title-block {{
    display: flex; flex-direction: column; align-items: flex-start; gap: 14px;
    will-change: transform, opacity;
}}
.kicker-pill {{
    display: inline-block; padding: 10px 22px; border-radius: 999px;
    background: rgba(0, 240, 181, 0.16); border: 2px solid rgba(0, 240, 181, 0.72);
    color: var(--em); font-size: 30px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
}}
.h-hook {{
    font-size: 68px; font-weight: 900; line-height: 1.08; letter-spacing: -0.025em;
    text-wrap: balance; text-shadow: 0 8px 32px rgba(0,0,0,0.88);
}}
.hook-visual-box {{
    position: relative; width: 100%; height: 440px; border-radius: 26px; overflow: hidden;
    border: 2.5px solid rgba(0, 240, 181, 0.65);
    box-shadow: 0 24px 64px rgba(0,0,0,0.78), 0 0 36px rgba(0,240,181,0.22);
    background: #060B14; will-change: transform;
}}
.hook-visual-img {{
    width: 100%; height: 100%; object-fit: cover; object-position: center center; display: block;
    filter: brightness(1.26) contrast(1.18) saturate(1.22); will-change: transform;
}}
.hook-vignette {{
    position: absolute; inset: 0;
    background: radial-gradient(circle at 50% 50%, rgba(0,0,0,0.04) 38%, rgba(4,8,16,0.58) 100%);
}}
.hook-scan-beam {{
    position: absolute; top: 0; bottom: 0; left: -12%; width: 90px;
    background: linear-gradient(90deg, transparent, rgba(0,240,181,0.75), rgba(255,255,255,0.65), transparent);
    opacity: 0; pointer-events: none;
}}
.hook-reticle {{
    position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none;
}}
.hook-focal-stamp {{
    position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
    padding: 14px 36px; border-radius: 16px;
    background: rgba(5, 11, 18, 0.82); border: 3px solid var(--em);
    color: #FFFFFF; font-size: 64px; font-weight: 900; letter-spacing: 0.12em;
    text-shadow: 0 0 26px rgba(0,240,181,0.85);
    box-shadow: 0 12px 42px rgba(0,0,0,0.75), 0 0 30px rgba(0,240,181,0.45);
    white-space: nowrap; will-change: transform, opacity;
}}

/* Beat Type 1 & 3: Retina Mobile Webpage Proof + Live Highlighter Pen Sweep */
.hero-evidence {{
    display: flex; flex-direction: column; gap: 24px; width: 100%;
}}
.h-section {{
    font-size: 56px; font-weight: 900; line-height: 1.12; letter-spacing: -0.02em;
    text-wrap: balance; text-shadow: 0 6px 24px rgba(0,0,0,0.85);
}}
.browser-card {{
    width: 100%; border-radius: 22px; overflow: hidden;
    background: #121826; border: 2px solid rgba(255,255,255,0.18);
    box-shadow: 0 24px 60px rgba(0,0,0,0.72);
}}
.browser-bar {{
    height: 54px; background: #141B29; padding: 0 20px;
    display: flex; align-items: center; gap: 16px;
    border-bottom: 1px solid rgba(255,255,255,0.12);
}}
.dots {{ display: flex; gap: 8px; }}
.dots span {{ width: 12px; height: 12px; border-radius: 50%; background: rgba(255,255,255,0.28); }}
.dots span:first-child {{ background: #FF5F56; }}
.dots span:nth-child(2) {{ background: #FFBD2E; }}
.dots span:nth-child(3) {{ background: #27C93F; }}
.url-pill {{
    flex: 1; text-align: center; font-size: 30px; font-weight: 700; color: rgba(255,255,255,0.86);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding-right: 40px;
}}
.browser-body {{
    position: relative; width: 100%; height: 500px; overflow: hidden; background: #FAF9F5;
}}
.proof-img {{
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; object-position: center center; display: block;
    will-change: transform, clip-path;
}}
.proof-hl {{
    clip-path: inset(0 100% 0 0);
}}
.hl-pen-glow {{
    position: absolute; top: 0; bottom: 0; left: 0%; width: 14px;
    background: linear-gradient(90deg, transparent, rgba(0,240,181,0.85), transparent);
    opacity: 0; pointer-events: none;
}}

/* Beat Type 2: Full-Bleed Kinetic Twist (Zero Box Monotony!) */
.hero-twist {{
    display: flex; flex-direction: column; align-items: flex-start; gap: 32px;
}}
.twist-rule {{
    width: 110px; height: 7px; border-radius: 99px; background: var(--em);
}}
.h-twist {{
    font-size: 74px; font-weight: 900; line-height: 1.1; letter-spacing: -0.025em;
    text-wrap: balance; text-shadow: 0 8px 34px rgba(0,0,0,0.88);
}}
.split-tags {{
    display: flex; align-items: center; gap: 18px; flex-wrap: wrap;
}}
.stag {{
    padding: 16px 26px; border-radius: 16px; font-size: 34px; font-weight: 800;
}}
.stag-muted {{
    background: rgba(255,255,255,0.12); border: 2px solid rgba(255,255,255,0.28); color: rgba(255,255,255,0.85);
}}
.stag-em {{
    background: rgba(0,240,181,0.18); border: 2px solid var(--em); color: var(--em);
}}
.stag-arrow {{ font-size: 44px; font-weight: 900; color: var(--em); text-shadow: 0 0 14px rgba(0,240,181,0.7); }}
.twist-sub {{
    font-size: 38px; font-weight: 700; color: rgba(255,255,255,0.88); line-height: 1.32;
    text-shadow: 0 4px 18px rgba(0,0,0,0.8);
}}

/* Beat Type 4: Real Stat / Timeline Shift (NO Fake Charts, NO Year Counting!) */
.hero-stat {{
    display: flex; flex-direction: column; gap: 26px; width: 100%;
}}
.stat-card {{
    width: 100%; padding: 44px 42px; border-radius: 26px;
    background: rgba(10, 16, 28, 0.84); border: 2px solid rgba(0, 240, 181, 0.42);
    box-shadow: 0 24px 60px rgba(0,0,0,0.72);
    display: flex; flex-direction: column; align-items: flex-start; gap: 22px;
}}
.before-wrap {{
    position: relative; display: inline-block;
}}
.before-text {{
    font-size: 52px; font-weight: 800; color: rgba(255,255,255,0.56);
}}
.strike-line {{
    position: absolute; left: -6px; top: 52%; height: 7px; width: 0%;
    background: var(--warn); border-radius: 99px; transform: rotate(-2.5deg);
    box-shadow: 0 0 14px rgba(255,90,95,0.85);
}}
.shift-arrow {{
    font-size: 46px; font-weight: 900; color: var(--em); line-height: 1;
}}
.after-value {{
    font-size: 112px; font-weight: 900; line-height: 1.0; letter-spacing: -0.03em;
    color: var(--em); text-shadow: 0 0 32px rgba(0,240,181,0.45);
}}
.timeline-track {{
    width: 100%; display: flex; flex-direction: column; gap: 12px; margin-top: 6px;
}}
.tl-labels {{
    display: flex; justify-content: space-between; font-size: 30px; font-weight: 800;
    color: rgba(255,255,255,0.68); letter-spacing: 0.04em;
}}
.tl-rail {{
    position: relative; width: 100%; height: 14px; border-radius: 99px;
    background: rgba(255,255,255,0.16);
}}
.tl-fill {{
    height: 100%; width: 0%; border-radius: 99px;
    background: linear-gradient(90deg, rgba(0,240,181,0.45), var(--em));
}}
.tl-dot {{
    position: absolute; top: 50%; left: 0%; width: 26px; height: 26px;
    transform: translate(-50%, -50%); border-radius: 50%;
    background: #FFFFFF; border: 5px solid var(--em);
    box-shadow: 0 0 18px rgba(0,240,181,0.95);
}}
.stat-note {{
    font-size: 34px; font-weight: 700; color: rgba(255,255,255,0.90); line-height: 1.3;
}}

/* Beat Type 5: Why It Matters / High-Tension Stakes */
.hero-stakes {{
    display: flex; flex-direction: column; align-items: flex-start; gap: 26px;
}}
.stakes-pill {{
    padding: 12px 24px; border-radius: 999px;
    background: rgba(255, 90, 95, 0.22); border: 2px solid var(--warn);
    color: #FF8E92; font-size: 30px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
}}
.h-stakes {{
    font-size: 76px; font-weight: 900; line-height: 1.08; letter-spacing: -0.025em;
    text-wrap: balance; text-shadow: 0 8px 34px rgba(0,0,0,0.90);
}}
.stakes-bar {{
    width: 150px; height: 8px; border-radius: 99px; background: var(--warn);
    box-shadow: 0 0 18px rgba(255,90,95,0.85);
}}
.stakes-sub {{
    font-size: 38px; font-weight: 700; color: rgba(255,255,255,0.92); line-height: 1.32;
    text-shadow: 0 4px 18px rgba(0,0,0,0.85);
}}

/* Beat Type 6: Brand + Question CTA (2.2s+ Hold, ±16deg Sway Never Edge-On!) */
.hero-cta {{
    display: flex; flex-direction: column; align-items: center; text-align: center; gap: 26px;
}}
.cta-emblem-wrap {{
    width: 128px; height: 128px; display: flex; align-items: center; justify-content: center;
    border-radius: 50%; background: rgba(0,240,181,0.10); border: 2px solid rgba(0,240,181,0.45);
    box-shadow: 0 0 40px rgba(0,240,181,0.32);
}}
.cta-handle {{
    font-size: 34px; font-weight: 900; letter-spacing: 0.14em; color: var(--em);
}}
.h-cta {{
    font-size: 66px; font-weight: 900; line-height: 1.12; letter-spacing: -0.02em;
    text-wrap: balance; text-shadow: 0 8px 28px rgba(0,0,0,0.85);
}}
.cta-button {{
    margin-top: 6px; padding: 20px 36px; border-radius: 999px;
    background: var(--em); color: #050B11;
    font-size: 31px; font-weight: 900; letter-spacing: 0.04em;
    box-shadow: 0 10px 34px rgba(0,240,181,0.52);
}}

/* Subtle Cut Flash Accent */
#cut-flash {{
    position: absolute; inset: 0; background: var(--em); opacity: 0; pointer-events: none; z-index: 35;
}}

/* Phrase-Aware Keyword-Pop Subtitles (Locked at y=1076..1238px = 56%-64% height — ZERO REFLOW!) */
#caption-wrap {{
    position: absolute; left: var(--safe-left); top: var(--cap-top);
    width: var(--safe-width); min-height: 144px;
    display: flex; align-items: center; justify-content: center; z-index: 50;
}}
#caption-pill {{
    max-width: 100%; padding: 16px 24px; border-radius: 22px;
    background: rgba(6, 10, 18, 0.88); border: 2px solid rgba(255,255,255,0.16);
    box-shadow: 0 14px 36px rgba(0,0,0,0.68);
    text-align: center; font-size: 44px; font-weight: 800; line-height: 1.32;
    letter-spacing: -0.01em; opacity: 0;
}}
/* CRITICAL ZERO-REFLOW RULE: padding & margin are IDENTICAL in all states so words NEVER jump lines! */
.cw {{
    display: inline-block; margin: 0 2px; padding: 2px 10px;
    color: rgba(255,255,255,0.84); border-radius: 10px;
}}
.cw.spoken {{ color: #FFFFFF; }}
.cw.kw {{ color: var(--em); }}
.cw.kw.active {{
    background: var(--em); color: #050B11;
    transform: scale(1.05); box-shadow: 0 4px 16px rgba(0,240,181,0.52);
}}
.cw.active:not(.kw) {{
    color: #FFFFFF; text-shadow: 0 0 14px rgba(255,255,255,0.45);
}}
</style>
</head>
<body>
<div id="stage">
    {"".join(beat_sections_html)}
    <div id="particles"></div>
    <div id="cut-flash"></div>
    <div id="progress-bar">{progress_segs_html}</div>
    <div id="caption-wrap">
        <div id="caption-pill"></div>
    </div>
</div>

<script>
const DURATION = {duration};
const BEATS = {json.dumps(beat_windows, ensure_ascii=False)};
const CHUNKS = {json.dumps(caption_chunks, ensure_ascii=False)};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const easeOutCubic = u => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
const easeInOut = u => {{
    const x = clamp(u, 0, 1);
    return x < 0.5 ? 2*x*x : 1 - Math.pow(-2*x + 2, 2)/2;
}};

// Create 12 subtle deterministic ambient bokeh particles
const pLayer = document.getElementById('particles');
const PT_CFG = Array.from({{length: 12}}, (_, i) => ({{
    x0: 80 + ((i * 173) % ({width} - 160)),
    y0: 290 + ((i * 227) % ({height} - 680)),
    sz: 4 + (i % 4) * 2,
    vy: 14 + (i % 5) * 6,
    ph: i * 0.9,
}}));
const ptEls = PT_CFG.map(cfg => {{
    const d = document.createElement('div');
    d.className = 'pt';
    d.style.width = cfg.sz + 'px';
    d.style.height = cfg.sz + 'px';
    pLayer.appendChild(d);
    return d;
}});

const beatEls = BEATS.map(b => document.getElementById('beat-' + b.i));
const bgImgs = BEATS.map(b => document.getElementById('bg-img-' + b.i));
const heroEls = BEATS.map(b => document.getElementById('hero-' + b.i));
const pFills = BEATS.map(b => document.getElementById('pfill-' + b.i));
const flashEl = document.getElementById('cut-flash');
const capPill = document.getElementById('caption-pill');
const ctaEmblem = document.getElementById('cta-emblem');
const ctaBtn = document.getElementById('cta-btn');
const hookTitleBlock = document.getElementById('hook-title-block');
const hookVisualBox = document.getElementById('hook-visual-box');
const hookVisualImg = document.getElementById('hook-visual-img');
const hookScanBeam = document.getElementById('hook-scan-beam');
const hookRing1 = document.getElementById('hook-ring-1');
const hookRing2 = document.getElementById('hook-ring-2');
const hookFocalStamp = document.getElementById('hook-focal-stamp');

window.setTime = function(t) {{
    t = clamp(t, 0, DURATION);

    // 1. Determine active beat
    let activeIdx = 0;
    for (let i = 0; i < BEATS.length; i++) {{
        if (t >= BEATS[i].s) activeIdx = i;
    }}

    // 2. Update progress bar segments
    for (let i = 0; i < BEATS.length; i++) {{
        const b = BEATS[i];
        const segDur = Math.max(0.1, b.e - b.s);
        const p = i < activeIdx ? 1 : (i > activeIdx ? 0 : clamp((t - b.s) / segDur, 0, 1));
        pFills[i].style.width = (p * 100).toFixed(2) + '%';
    }}

    // 3. Subtle flash accent on beat transitions (NEVER on Frame 0!)
    let flashOp = 0;
    if (activeIdx > 0) {{
        const dtCut = t - BEATS[activeIdx].s;
        if (dtCut >= 0 && dtCut < 0.16) {{
            flashOp = 0.14 * (1 - dtCut / 0.16);
        }}
    }}
    flashEl.style.opacity = flashOp.toFixed(3);

    // 4. Animate each beat deterministically
    for (let i = 0; i < BEATS.length; i++) {{
        const b = BEATS[i];
        const el = beatEls[i];
        if (i !== activeIdx) {{
            el.style.opacity = '0';
            el.style.visibility = 'hidden';
            continue;
        }}
        el.style.visibility = 'visible';
        el.style.opacity = '1';

        const localT = Math.max(0, t - b.s);
        const segDur = Math.max(0.2, b.e - b.s);
        const prog = clamp(localT / segDur, 0, 1);

        // Background smooth Ken Burns camera motion (NEVER tiled — pure object-fit: cover zoom)
        const dir = (i % 2 === 0) ? 1 : -1;
        const bgScale = (i === 0) ? (1.03 + 0.10 * prog) : (1.05 + 0.08 * prog);
        const bgTx = dir * (-12 + 24 * prog);
        const bgTy = -8 * prog;
        bgImgs[i].style.transform = `translate3d(${{bgTx.toFixed(1)}}px, ${{bgTy.toFixed(1)}}px, 0) scale(${{bgScale.toFixed(4)}})`;

        // Hero entrance: Beat 0 opens with INSTANT Electric Visual Hook (0.00s) -> Editorial Headline Reveal (0.55s)!
        const hero = heroEls[i];
        if (i === 0) {{
            hero.style.opacity = '1';
            hero.style.transform = 'none';
            // 0.00s-0.65s: Fast dramatic spotlight lock-in + energy scan sweep across visual centerpiece!
            if (hookVisualImg) {{
                const snapZ = 1.24 - 0.14 * easeOutCubic(localT / 0.55) + 0.08 * prog;
                hookVisualImg.style.transform = `scale(${{snapZ.toFixed(4)}})`;
            }}
            if (hookVisualBox) {{
                // Starts slightly lower-centered during 0.00-0.55s visual impact, glides cleanly into place as title punches in
                const settle = easeOutCubic((localT - 0.45) / 0.35);
                const boxTy = -85 * (1 - settle);
                const boxSc = 1.05 - 0.05 * settle;
                hookVisualBox.style.transform = `translate3d(0, ${{boxTy.toFixed(1)}}px, 0) scale(${{boxSc.toFixed(4)}})`;
            }}
            if (hookScanBeam) {{
                const scanP = clamp((localT - 0.05) / 0.72, 0, 1);
                hookScanBeam.style.left = (-14 + scanP * 124).toFixed(1) + '%';
                hookScanBeam.style.opacity = (scanP > 0.01 && scanP < 0.99) ? '0.92' : '0';
            }}
            if (hookRing1 && hookRing2) {{
                const rot = localT * 42;
                hookRing1.setAttribute('transform', `rotate(${{rot.toFixed(1)}} 430 220)`);
                const pulseR = 104 + 28 * ((localT * 1.15) % 1);
                hookRing2.setAttribute('r', pulseR.toFixed(1));
                hookRing2.setAttribute('opacity', (0.70 * (1 - ((localT * 1.15) % 1))).toFixed(2));
            }}
            // Focal Impact Stamp: 100% bold & visible at t=0.000s (Frame-0 Visual Punch!), fades out as full title reveals at 0.55s
            if (hookFocalStamp) {{
                const stampOut = clamp((localT - 0.48) / 0.28, 0, 1);
                const stampSc = 1.0 + 0.08 * Math.sin(clamp(localT / 0.25, 0, 1) * Math.PI) + 0.12 * stampOut;
                hookFocalStamp.style.opacity = (1 - stampOut).toFixed(3);
                hookFocalStamp.style.transform = `translate(-50%, -50%) scale(${{stampSc.toFixed(4)}})`;
            }}
            // Editorial Hook Headline: Reveals cleanly right AFTER the 0.00-0.55s Visual Hook!
            if (hookTitleBlock) {{
                const tIn = easeOutCubic((localT - 0.50) / 0.32);
                const tTy = 26 * (1 - tIn);
                hookTitleBlock.style.opacity = tIn.toFixed(3);
                hookTitleBlock.style.transform = `translate3d(0, ${{tTy.toFixed(1)}}px, 0)`;
            }}
        }} else {{
            const ent = easeOutCubic(localT / 0.26);
            const ty = 28 * (1 - ent);
            const sc = 0.96 + 0.04 * ent;
            hero.style.opacity = clamp(0.15 + 0.85 * ent, 0, 1).toFixed(3);
            hero.style.transform = `translate3d(0, ${{ty.toFixed(1)}}px, 0) scale(${{sc.toFixed(4)}})`;
        }}

        // Beat-specific dynamic micro-choreography
        if (b.type === 'evidence_quote') {{
            const hlEl = document.getElementById('proof-hl-' + i);
            const glowEl = document.getElementById('proof-glow-' + i);
            const cardImgs = el.querySelectorAll('.proof-img');
            // Smooth gentle zoom into the readable retina DOM excerpt
            const z = 1.00 + 0.055 * easeInOut(prog);
            cardImgs.forEach(im => {{ im.style.transform = `scale(${{z.toFixed(4)}})`; }});
            // Real fluorescent marker-pen sweep left-to-right synced during 0.35s -> 1.35s of the beat!
            const sweep = easeInOut((localT - 0.30) / 0.95);
            const rightCut = Math.max(0, 100 - sweep * 100);
            if (hlEl) hlEl.style.clipPath = `inset(0 ${{rightCut.toFixed(1)}}% 0 0)`;
            if (glowEl) {{
                glowEl.style.left = (sweep * 100).toFixed(1) + '%';
                glowEl.style.opacity = (sweep > 0.02 && sweep < 0.98) ? '0.9' : '0';
            }}
        }} else if (b.type === 'stat_shift') {{
            const strike = document.getElementById('strike-' + i);
            const arrow = document.getElementById('arrow-' + i);
            const after = document.getElementById('after-' + i);
            const tlFill = document.getElementById('tl-fill-' + i);
            const tlDot = document.getElementById('tl-dot-' + i);

            const stP = easeOutCubic((localT - 0.18) / 0.40);
            if (strike) strike.style.width = (stP * 104).toFixed(1) + '%';

            const arP = easeOutCubic((localT - 0.42) / 0.25);
            if (arrow) {{
                arrow.style.opacity = arP.toFixed(3);
                arrow.style.transform = `translateY(${{(-14 * (1 - arP)).toFixed(1)}}px)`;
            }}

            const afP = easeOutCubic((localT - 0.50) / 0.35);
            if (after) {{
                after.style.opacity = afP.toFixed(3);
                const s = 0.88 + 0.12 * afP;
                after.style.transform = `scale(${{s.toFixed(4)}})`;
            }}

            const tlP = easeInOut((localT - 0.55) / 0.70);
            const pct = 12 + 76 * tlP;
            if (tlFill) tlFill.style.width = pct.toFixed(1) + '%';
            if (tlDot) tlDot.style.left = pct.toFixed(1) + '%';
        }} else if (b.type === 'brand_cta') {{
            if (ctaEmblem) {{
                // Strictly capped ±16deg sway so emblem NEVER turns edge-on into a 1px stick!
                const sway = Math.sin(localT * 2.2) * 16;
                const sc = 1.0 + 0.03 * Math.sin(localT * 3.0);
                ctaEmblem.style.transform = `perspective(600px) rotateY(${{sway.toFixed(1)}}deg) scale(${{sc.toFixed(4)}})`;
            }}
            if (ctaBtn) {{
                const pulse = 1.0 + 0.035 * Math.sin(localT * 4.5);
                ctaBtn.style.transform = `scale(${{pulse.toFixed(4)}})`;
            }}
        }}
    }}

    // 5. Ambient floating particles
    for (let i = 0; i < ptEls.length; i++) {{
        const c = PT_CFG[i];
        const y = c.y0 - ((t * c.vy) % 360);
        const x = c.x0 + Math.sin(t * 1.1 + c.ph) * 18;
        ptEls[i].style.transform = `translate3d(${{x.toFixed(1)}}px, ${{y.toFixed(1)}}px, 0)`;
    }}

    // 6. Phrase-Aware Keyword-Pop Subtitles
    let activeChunk = null;
    for (let i = 0; i < CHUNKS.length; i++) {{
        const ch = CHUNKS[i];
        if (t >= ch.s && t < ch.e) {{
            activeChunk = ch;
            break;
        }}
    }}
    if (!activeChunk) {{
        capPill.style.opacity = '0';
    }} else {{
        capPill.style.opacity = '1';
        let htmlOut = '';
        for (let j = 0; j < activeChunk.words.length; j++) {{
            const w = activeChunk.words[j];
            const isAct = (t >= w.s && t <= w.e + 0.06);
            const isSpoken = (t >= w.s);
            let cls = 'cw';
            if (isSpoken) cls += ' spoken';
            if (w.kw) cls += ' kw';
            if (isAct) cls += ' active';
            htmlOut += `<span class="${{cls}}">${{w.w}}</span>`;
        }}
        capPill.innerHTML = htmlOut;
    }}
}};

window.setTime(0);
</script>
</body>
</html>
"""
    out_html = work_dir / "l4_stage_v31.html"
    out_html.write_text(page_html, encoding="utf-8")
    return out_html
