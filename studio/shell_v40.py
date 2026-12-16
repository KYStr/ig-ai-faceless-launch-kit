#!/usr/bin/env python3
"""
AgentKystr Studio — V4.0 "Iron Shell + Bespoke Soul" Broadcast Container
Physically guarantees 100% Meta IG Reels Safe-Zone compliance, zero-reflow keyword-pop subtitles,
exact Whisper sentence sync, and smooth full-bleed backdrops — while handing `gpt-6.2-sol`
100% creative freedom inside `#creative-stage` (880 x 772 px) to craft bespoke animated SVG
diagrams, interactive UI mockups, and topic-native visual hooks!
"""

import json
import re
from pathlib import Path


def assemble_v40_shell_html(
    work_dir: Path,
    storyboard: dict,
    alignment: dict,
    creative_bundle: dict,
    width: int = 1080,
    height: int = 1920,
) -> Path:
    """
    Combine the deterministic Iron Shell with `gpt-6.2-sol`'s bespoke `creative_bundle`
    (`{"css": "...", "html": "...", "js": "..."}`) into `work_dir/l4_stage_v40.html`.
    """
    beats = storyboard["beats"]
    beat_starts = alignment["beat_starts"]
    duration = alignment["duration"]
    caption_chunks = alignment["caption_chunks"]

    theme = storyboard.get("theme") or {}
    accent1 = theme.get("accent_hex", "#00F0B5")
    accent2 = theme.get("accent2_hex", "#38BDF8")

    # Build exact Beat metadata exposed to `window.renderCreative(t, beatIdx, localT, prog, BEATS)`
    beat_meta = []
    for i, b in enumerate(beats):
        s = beat_starts[i]
        e = beat_starts[i + 1] if i + 1 < len(beats) else duration
        beat_meta.append({
            "i": i,
            "id": b.get("id", f"beat_{i+1}"),
            "s": s,
            "e": e,
            "dur": round(max(0.2, e - s), 2),
            "bg_slot": int(b.get("bg_slot", 1 if i % 2 == 0 else 2)),
            "spoken": b.get("spoken", ""),
        })

    # Available full-bleed backdrop images (smooth Ken Burns controlled by Shell)
    bg1 = "l2_scene_1.jpg" if (work_dir / "l2_scene_1.jpg").exists() else ""
    bg2 = "l2_scene_2.jpg" if (work_dir / "l2_scene_2.jpg").exists() else bg1

    # Sanitize creative CSS (cap heavy blurs for fast 30fps CPU rendering)
    creative_css = re.sub(r"blur\(\s*(\d+)px\s*\)", lambda m: f"blur({min(int(m.group(1)), 6)}px)", creative_bundle.get("css", ""))
    creative_html = (creative_bundle.get("html", "") or "").strip()
    # Guard against LLMs wrapping their output in a duplicate <div id="creative-stage">...</div>
    m_wrap = re.match(r'^<div\b[^>]*\bid\s*=\s*["\']creative-stage["\'][^>]*>(.*)</div>\s*$', creative_html, flags=re.DOTALL | re.IGNORECASE)
    if m_wrap:
        creative_html = m_wrap.group(1).strip()
    creative_js = creative_bundle.get("js", "")

    progress_segs_html = "".join(
        f'<div class="sh-pseg"><div class="sh-pfill" id="sh-pfill-{i}"></div></div>'
        for i in range(len(beats))
    )

    is_landscape = width > height
    safe_vars = (
        """
        --safe-left: 120px; --safe-width: 1680px;
        --prog-top: 44px; --stage-top: 66px; --stage-height: 790px;
        --cap-top: 880px;
        """
        if is_landscape
        else """
        --safe-left: 52px; --safe-width: 880px;
        --prog-top: 272px; --stage-top: 288px; --stage-height: 772px;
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
    {safe_vars}
    --accent: {accent1};
    --accent2: {accent2};
    --ink: #FFFFFF;
    --font: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}}
html, body {{
    width: {width}px; height: {height}px;
    overflow: hidden; background: #05080F;
    font-family: var(--font); color: var(--ink);
    -webkit-font-smoothing: antialiased;
}}
#shell-root {{
    position: relative; width: {width}px; height: {height}px; overflow: hidden;
}}

/* Full-Bleed Ambient Backdrop Layer (Shell-managed, object-fit: cover, ZERO tiling!) */
#sh-bg-layer {{
    position: absolute; inset: 0; z-index: 1; overflow: hidden;
}}
.sh-bg-img {{
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; object-position: center center; display: block;
    opacity: 0;
}}
#sh-bg-scrim {{
    position: absolute; inset: 0; z-index: 2;
    background: linear-gradient(180deg, rgba(4,8,16,0.82) 0%, rgba(4,8,16,0.62) 46%, rgba(4,8,16,0.90) 100%);
}}

/* Subtle Ambient Bokeh Particles */
#sh-particles {{
    position: absolute; inset: 0; pointer-events: none; z-index: 5; overflow: hidden;
}}
.sh-pt {{
    position: absolute; border-radius: 50%; background: var(--accent); opacity: 0.22;
}}

/* Top Safe-Edge Progress Bar (y=272px — strictly BELOW Top 14% Red Zone!) */
#sh-progress {{
    position: absolute; left: var(--safe-left); top: var(--prog-top);
    width: var(--safe-width); height: 5px; display: flex; gap: 8px; z-index: 40;
}}
.sh-pseg {{
    flex: 1; height: 100%; background: rgba(255,255,255,0.20); border-radius: 99px; overflow: hidden;
}}
.sh-pfill {{
    height: 100%; width: 0%; background: var(--accent); border-radius: 99px;
    box-shadow: 0 0 10px var(--accent);
}}

/* IRON SHELL CREATIVE SANDBOX (Strictly x:52..932, y:288..1060 — 880 x 772 px, PHYSICALLY SAFE!) */
#creative-stage {{
    position: absolute; left: var(--safe-left); top: var(--stage-top);
    width: var(--safe-width); height: var(--stage-height);
    overflow: hidden; z-index: 20;
}}

/* Subtle Cut Flash Accent */
#sh-cut-flash {{
    position: absolute; inset: 0; background: var(--accent); opacity: 0; pointer-events: none; z-index: 35;
}}

/* ZERO-REFLOW KEYWORD-POP SUBTITLES (Strictly y=1076..1236px = 56%-64% height — 100% IG Safe!) */
#sh-caption-wrap {{
    position: absolute; left: var(--safe-left); top: var(--cap-top);
    width: var(--safe-width); min-height: 144px;
    display: flex; align-items: center; justify-content: center; z-index: 50;
}}
#sh-caption-pill {{
    max-width: 100%; padding: 15px 22px; border-radius: 22px;
    background: rgba(6, 10, 18, 0.88); border: 2px solid rgba(255,255,255,0.16);
    box-shadow: 0 14px 36px rgba(0,0,0,0.68);
    text-align: center; font-size: 43px; font-weight: 800; line-height: 1.32;
    letter-spacing: -0.01em; opacity: 0;
}}
/* Constant padding & margin in ALL states -> 0.000px width delta -> ZERO LINE JUMP EVER! */
.sh-cw {{
    display: inline-block; margin: 0 2px; padding: 2px 9px;
    color: rgba(255,255,255,0.84); border-radius: 10px;
}}
.sh-cw.spoken {{ color: #FFFFFF; }}
.sh-cw.kw {{ color: var(--accent); }}
.sh-cw.kw.active {{
    background: var(--accent); color: #050B11;
    transform: scale(1.05); box-shadow: 0 4px 16px rgba(0,0,0,0.45);
}}
.sh-cw.active:not(.kw) {{
    color: #FFFFFF; text-shadow: 0 0 14px rgba(255,255,255,0.42);
}}

/* === BESPOKE CREATIVE CSS === */
{creative_css}

/* Hard Shell Geometry Lock: LLM CSS may never shift or collapse #creative-stage */
#shell-root > #creative-stage {{
    position: absolute !important;
    left: var(--safe-left) !important;
    top: var(--stage-top) !important;
    width: var(--safe-width) !important;
    height: var(--stage-height) !important;
    overflow: hidden !important;
    z-index: 20 !important;
}}
</style>
</head>
<body>
<div id="shell-root">
    <div id="sh-bg-layer">
        {f'<img class="sh-bg-img" id="sh-bg-1" src="{bg1}" alt="">' if bg1 else ''}
        {f'<img class="sh-bg-img" id="sh-bg-2" src="{bg2}" alt="">' if bg2 else ''}
        <div id="sh-bg-scrim"></div>
    </div>
    <div id="sh-particles"></div>
    <div id="sh-cut-flash"></div>
    <div id="sh-progress">{progress_segs_html}</div>

    <!-- BESPOKE CREATIVE STAGE (880 x 772 px safe sandbox) -->
    <div id="creative-stage">
        {creative_html}
    </div>

    <div id="sh-caption-wrap">
        <div id="sh-caption-pill"></div>
    </div>
</div>

<script>
const DURATION = {duration};
const BEATS = {json.dumps(beat_meta, ensure_ascii=False)};
const CHUNKS = {json.dumps(caption_chunks, ensure_ascii=False)};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const easeOutCubic = u => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
const easeOutBack = u => {{
    const x = clamp(u, 0, 1);
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}};
const easeInOut = u => {{
    const x = clamp(u, 0, 1);
    return x < 0.5 ? 2*x*x : 1 - Math.pow(-2*x + 2, 2)/2;
}};

// Ambient particles
const shPLayer = document.getElementById('sh-particles');
const SH_PT_CFG = Array.from({{length: 10}}, (_, i) => ({{
    x0: 80 + ((i * 191) % ({width} - 160)),
    y0: 300 + ((i * 239) % ({height} - 700)),
    sz: 4 + (i % 4) * 2,
    vy: 14 + (i % 5) * 6,
    ph: i * 0.9,
}}));
const shPtEls = SH_PT_CFG.map(cfg => {{
    const d = document.createElement('div');
    d.className = 'sh-pt';
    d.style.width = cfg.sz + 'px';
    d.style.height = cfg.sz + 'px';
    shPLayer.appendChild(d);
    return d;
}});

const shBg1 = document.getElementById('sh-bg-1');
const shBg2 = document.getElementById('sh-bg-2');
const shScrim = document.getElementById('sh-bg-scrim');
const shPFills = BEATS.map((_, i) => document.getElementById('sh-pfill-' + i));
const shFlash = document.getElementById('sh-cut-flash');
const shCapPill = document.getElementById('sh-caption-pill');

// Helper allowing creative JS to optionally tune backdrop darkness per beat
window.setShellBackdrop = function(scrimAlpha) {{
    const a = clamp(scrimAlpha, 0.25, 0.92);
    shScrim.style.background = `linear-gradient(180deg, rgba(4,8,16,${{(a+0.08).toFixed(2)}}) 0%, rgba(4,8,16,${{a.toFixed(2)}}) 48%, rgba(4,8,16,${{Math.min(0.94, a+0.14).toFixed(2)}}) 100%)`;
}};

// === BESPOKE CREATIVE JS BY GPT-6.2-SOL ===
{creative_js}

// === IRON SHELL MASTER CLOCK ===
window.setTime = function(t) {{
    t = clamp(t, 0, DURATION);

    let activeIdx = 0;
    for (let i = 0; i < BEATS.length; i++) {{
        if (t >= BEATS[i].s) activeIdx = i;
    }}
    const curBeat = BEATS[activeIdx];
    const localT = Math.max(0, t - curBeat.s);
    const prog = clamp(localT / Math.max(0.2, curBeat.dur), 0, 1);

    // 1. Shell Progress Bar
    for (let i = 0; i < BEATS.length; i++) {{
        const b = BEATS[i];
        const p = i < activeIdx ? 1 : (i > activeIdx ? 0 : clamp((t - b.s) / Math.max(0.1, b.dur), 0, 1));
        shPFills[i].style.width = (p * 100).toFixed(2) + '%';
    }}

    // 2. Shell Smooth Ken Burns Backdrops
    const useSlot2 = (curBeat.bg_slot === 2 && shBg2);
    const dir = (activeIdx % 2 === 0) ? 1 : -1;
    const sc = 1.04 + 0.08 * prog;
    const tx = dir * (-12 + 24 * prog);
    const ty = -8 * prog;
    if (shBg1) {{
        shBg1.style.opacity = useSlot2 ? '0' : '1';
        if (!useSlot2) shBg1.style.transform = `translate3d(${{tx.toFixed(1)}}px, ${{ty.toFixed(1)}}px, 0) scale(${{sc.toFixed(4)}})`;
    }}
    if (shBg2) {{
        shBg2.style.opacity = useSlot2 ? '1' : '0';
        if (useSlot2) shBg2.style.transform = `translate3d(${{tx.toFixed(1)}}px, ${{ty.toFixed(1)}}px, 0) scale(${{sc.toFixed(4)}})`;
    }}

    // 3. Subtle Beat Cut Flash (never on Frame 0)
    let flashOp = 0;
    if (activeIdx > 0 && localT < 0.14) {{
        flashOp = 0.12 * (1 - localT / 0.14);
    }}
    shFlash.style.opacity = flashOp.toFixed(3);

    // 4. Ambient Particles
    for (let i = 0; i < shPtEls.length; i++) {{
        const c = SH_PT_CFG[i];
        const y = c.y0 - ((t * c.vy) % 360);
        const x = c.x0 + Math.sin(t * 1.1 + c.ph) * 18;
        shPtEls[i].style.transform = `translate3d(${{x.toFixed(1)}}px, ${{y.toFixed(1)}}px, 0)`;
    }}

    // 5. Invoke Bespoke Creative Motion Renderer
    if (typeof window.renderCreative === 'function') {{
        window.renderCreative(t, activeIdx, localT, prog, BEATS);
    }}

    // 6. Zero-Reflow Keyword-Pop Subtitles
    let activeChunk = null;
    for (let i = 0; i < CHUNKS.length; i++) {{
        const ch = CHUNKS[i];
        if (t >= ch.s && t < ch.e) {{
            activeChunk = ch;
            break;
        }}
    }}
    if (!activeChunk) {{
        shCapPill.style.opacity = '0';
    }} else {{
        shCapPill.style.opacity = '1';
        let out = '';
        for (let j = 0; j < activeChunk.words.length; j++) {{
            const w = activeChunk.words[j];
            const isAct = (t >= w.s && t <= w.e + 0.06);
            const isSpoken = (t >= w.s);
            let cls = 'sh-cw';
            if (isSpoken) cls += ' spoken';
            if (w.kw) cls += ' kw';
            if (isAct) cls += ' active';
            out += `<span class="${{cls}}">${{w.w}}</span>`;
        }}
        shCapPill.innerHTML = out;
    }}
}};

window.setTime(0);
</script>
</body>
</html>
"""
    out_html = work_dir / "l4_stage_v40.html"
    out_html.write_text(page_html, encoding="utf-8")
    return out_html
