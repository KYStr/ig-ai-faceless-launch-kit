#!/usr/bin/env python3
"""
AgentKystr Studio — PPT-Style 5-Slide Editorial Carousel Stockpile Producer
Generates crisp 1080x1350 (4:5) Meta-ready `.jpg` PPT-style carousels (like P01!) with:
  - Topic-native dark editorial accent palette
  - Clean 5-slide structure (Cover Hook -> 3 High-Signal Visual/Code/Checklist Slides -> Save/Follow CTA)
  - COMPLEMENTARY non-repeating IG caption (extra commands/checklists NOT already printed on the slides!)
  - Uploads each carousel as a neat subfolder `CAR_001_<slug>/` (slide_1.jpg..slide_5.jpg + caption.txt)
    directly inside Google Drive `stockpile_vault/03_carousels_50/`!
  - Fast (~20s/carousel) & ultra-cheap (~$0.025/carousel)!
"""

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import call_gpt62

DRIVE_CAROUSELS_50 = "1he6tr12zCGLIaFWdqxxFifHAYUGQjZbZ"
STATE_FILE = BASE_DIR / "studio" / "carousel_vault_state.json"

CAROUSEL_TOPICS_50 = [
    ("CAR_001", "mcp-explained", "Model Context Protocol (MCP) in 5 Slides", "ai-tools"),
    ("CAR_002", "local-llm-stack", "The $0 Local AI Stack That Replaces $100/mo Subscriptions", "ai-tools"),
    ("CAR_003", "prompt-patterns", "5 Prompt Architecture Patterns That Cut Hallucinations", "ai-tools"),
    ("CAR_004", "context-engineering", "Context Engineering vs Prompt Hacking: What Actually Scales", "ai-tools"),
    ("CAR_005", "rag-vs-long-context", "RAG vs 1M-Token Context Windows: When to Use Which", "ai-tools"),
    ("CAR_006", "glossquote-pdf-privacy", "Why Free Online PDF Converters Are a Privacy Trap (Use Browser RAM)", "glossquote"),
    ("CAR_007", "agent-memory-design", "How Production AI Agents Remember Across Sessions (Mem0 / Letta)", "ai-tools"),
    ("CAR_008", "structured-json-llms", "Stop Parsing Broken LLM JSON: Structured Outputs Playbook", "ai-tools"),
    ("CAR_009", "n8n-vs-zapier", "Self-Hosted n8n vs Paid Zapier: Zero-SaaS AI Automation", "ai-tools"),
    ("CAR_010", "glossquote-csv-audit", "Audit 10,000 Spreadsheet Rows in 5 Seconds Without Excel Formulas", "glossquote"),
    ("CAR_011", "browser-agents-101", "How AI Browser Agents Click, Scrape & Fill Forms (Browser Use)", "ai-tools"),
    ("CAR_012", "ollama-cheat-sheet", "Ollama Cheat Sheet: 5 Terminal Commands Every Builder Uses", "ai-tools"),
    ("CAR_013", "evals-before-shipping", "Stop Vibes-Testing Prompts: 5-Slide LLM Evals Starter Guide", "ai-tools"),
    ("CAR_014", "glossquote-redact-guide", "3 Things You Should Always Redact Before Uploading Docs to AI", "glossquote"),
    ("CAR_015", "llm-routing-save-80pct", "Cut Your OpenAI API Bill 80% With Smart Model Routing (LiteLLM)", "ai-tools"),
    ("CAR_016", "whisper-ffmpeg-subtitles", "Build a $0 Automated Subtitle Pipeline With Whisper + FFmpeg", "ai-tools"),
    ("CAR_017", "pdf-to-markdown-rag", "Why Your RAG Fails on PDFs (Fix It With MarkItDown & Docling)", "ai-tools"),
    ("CAR_018", "glossquote-bilingual-srt", "Create Dual-Language Video Subtitles in 10 Seconds Locally", "glossquote"),
    ("CAR_019", "coding-agents-compared", "Cline vs Aider vs Roo Code: Picking Your Open-Source Coding Agent", "ai-tools"),
    ("CAR_020", "vector-db-guide", "Qdrant vs Chroma vs pgvector: Choosing a Vector DB in 60 Seconds", "ai-tools"),
    ("CAR_021", "multi-agent-patterns", "3 Multi-Agent Patterns That Work (And 2 That Loop Forever)", "ai-tools"),
    ("CAR_022", "glossquote-quick-quotes", "Stop Sending Messy Spreadsheets: Clean Client Quotes in 60 Seconds", "glossquote"),
    ("CAR_023", "crawl4ai-scraping", "Scrape Any Docs Site Into Clean AI Markdown With Crawl4AI", "ai-tools"),
    ("CAR_024", "sandbox-ai-code", "Never Run AI-Generated Code Directly: E2B Sandboxes Explained", "ai-tools"),
    ("CAR_025", "dspy-programmatic-prompts", "Stop Hand-Tuning Prompts: How DSPy Optimizes Pipelines Automatically", "ai-tools"),
    ("CAR_026", "glossquote-checksum-safety", "Verify Downloaded AI Models & Files Locally With SHA-256 Checksums", "glossquote"),
    ("CAR_027", "quantization-explained", "FP16 vs Q4_K_M vs Q8: LLM Quantization Explained Simply", "ai-tools"),
    ("CAR_028", "vllm-production-serving", "Why Ollama Is for Dev and vLLM Is for Production Traffic", "ai-tools"),
    ("CAR_029", "fastmcp-15-lines", "Build Your First Custom MCP Server in 15 Lines of Python", "ai-tools"),
    ("CAR_030", "glossquote-json-privacy", "Why You Shouldn't Paste API Keys Into Random Online JSON Formatters", "glossquote"),
    ("CAR_031", "langfuse-cost-tracking", "Track Every Token, Latency & Hallucination With Open-Source Langfuse", "ai-tools"),
    ("CAR_032", "local-tts-kokoro", "Kokoro-82M: Natural Local Voice Synthesis Running on a Laptop CPU", "ai-tools"),
    ("CAR_033", "apple-silicon-mlx", "Run Blazing-Fast Local AI Models on Mac With Apple MLX", "ai-tools"),
    ("CAR_034", "glossquote-chunk-prompts", "Split 100-Page Docs Into Clean LLM Prompt Chunks Locally", "glossquote"),
    ("CAR_035", "uv-python-speed", "Why Every AI Engineer Switched From pip to uv in 2026", "ai-tools"),
    ("CAR_036", "marimo-reactive-notebooks", "Why Reactive Marimo Notebooks Beat Classic Jupyter for AI Experiments", "ai-tools"),
    ("CAR_037", "post-quantum-basics", "Post-Quantum Cryptography in 5 Slides: Why 2027 Matters Now", "ai-tools"),
    ("CAR_038", "glossquote-diff-drafts", "Compare Contracts & Prompt Versions Privately Without Cloud Leaks", "glossquote"),
    ("CAR_039", "ai-workflow-debugging", "5 Silent Bugs That Break Autonomous AI Workflows Overnight", "ai-tools"),
    ("CAR_040", "open-webui-team-setup", "Host a Private Team ChatGPT in 10 Minutes With Open WebUI", "ai-tools"),
    ("CAR_041", "pydantic-ai-schemas", "Why Type-Safe Agents (PydanticAI) Beat Raw Prompt Chains", "ai-tools"),
    ("CAR_042", "glossquote-subtitles-sync", "Fix Out-of-Sync SRT Subtitles Locally Without Installing Editors", "glossquote"),
    ("CAR_043", "comfyui-node-workflows", "ComfyUI Explained: Reusable Node Graphs for Local Visual Generation", "ai-tools"),
    ("CAR_044", "prompt-injection-defense", "4 Defenses Every AI Agent Needs Against Indirect Prompt Injection", "ai-tools"),
    ("CAR_045", "whisperx-diarization", "Transcribe Meetings With Exact Speaker Labels Locally (WhisperX)", "ai-tools"),
    ("CAR_046", "glossquote-utm-cleaner", "Strip Tracking Parameters & Clean Bulk URLs Locally in 1 Click", "glossquote"),
    ("CAR_047", "ai-cost-audit-checklist", "The 5-Point Monthly AI API Cost Audit (Save 50%+ Instantly)", "ai-tools"),
    ("CAR_048", "playwright-zero-api", "Turn Any Website Without an API Into a Reliable Data Source", "ai-tools"),
    ("CAR_049", "glossquote-45-utilities", "5 Everyday Browser Utilities on GlossQuote That Replace Paid Apps", "glossquote"),
    ("CAR_050", "solo-ai-creator-stack", "The Zero-SaaS Solo AI Content Stack (GitHub Actions + Python + Drive)", "ai-tools"),
]


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"completed": {}, "failed": {}}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def gdrive_mkdir(name: str, parent_id: str) -> str:
    out = subprocess.check_output(
        ["gdrive", "mutate", "mkdir", name, "--parent", parent_id], text=True
    )
    m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m:
        raise RuntimeError(f"Could not parse mkdir ID: {out}")
    return m.group(1)


def gdrive_upload(local_path: Path, parent_id: str) -> str:
    out = subprocess.check_output(
        ["gdrive", "mutate", "upload", str(local_path), "--parent", parent_id], text=True
    )
    m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m:
        raise RuntimeError(f"Could not parse upload ID: {out}")
    return m.group(1)


def render_5_slides_html_to_jpg(deck: dict, out_dir: Path) -> list[Path]:
    """Render 5 crisp 1080x1350 (4:5) dark-editorial PPT slides to Meta-ready .jpg via Playwright."""
    accent = deck.get("accent_hex", "#00F0B5")
    accent2 = deck.get("accent2_hex", "#38BDF8")
    slides = deck["slides"]
    out_paths: list[Path] = []

    launch_kw = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if Path("/usr/bin/google-chrome").exists():
        launch_kw["executable_path"] = "/usr/bin/google-chrome"

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kw)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)

        for idx, s in enumerate(slides[:5], 1):
            kicker = html.escape(s.get("kicker", f"SLIDE 0{idx}"))
            title = html.escape(s.get("title", ""))
            bullets = s.get("bullets") or []
            code_box = html.escape(s.get("code_or_formula", ""))
            footer_tip = html.escape(s.get("takeaway", ""))

            bullets_html = "".join(
                f'<div class="b-item"><span class="b-num">0{bi}</span><span class="b-txt">{html.escape(str(b))}</span></div>'
                for bi, b in enumerate(bullets[:4], 1)
            )
            code_html = f'<pre class="code-box">{code_box}</pre>' if code_box else ""
            foot_html = f'<div class="foot-box">{footer_tip}</div>' if footer_tip else ""
            is_cover = (idx == 1)
            is_cta = (idx == 5)

            slide_html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
    width: 1080px; height: 1350px; overflow: hidden;
    background: radial-gradient(circle at 82% 16%, {accent}24 0%, transparent 46%),
                radial-gradient(circle at 18% 84%, {accent2}1E 0%, transparent 48%),
                linear-gradient(160deg, #070B14 0%, #0C1322 55%, #070A12 100%);
    font-family: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #FFFFFF; padding: 72px 74px; display: flex; flex-direction: column; justify-content: space-between;
}}
.top-bar {{ display: flex; justify-content: space-between; align-items: center; }}
.brand {{ font-size: 26px; font-weight: 800; letter-spacing: 0.14em; color: {accent}; }}
.counter {{
    font-size: 24px; font-weight: 800; color: rgba(255,255,255,0.72);
    padding: 8px 18px; border-radius: 999px; border: 1.5px solid rgba(255,255,255,0.20);
}}
.main {{ flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 32px; }}
.kicker {{
    display: inline-block; align-self: flex-start; padding: 10px 22px; border-radius: 999px;
    background: {accent}22; border: 2px solid {accent}88; color: {accent};
    font-size: 26px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
}}
h1 {{
    font-size: {"82px" if is_cover else "64px"}; font-weight: 900; line-height: 1.08;
    letter-spacing: -0.025em; text-wrap: balance;
}}
.accent-rule {{ width: 140px; height: 8px; border-radius: 99px; background: linear-gradient(90deg, {accent}, {accent2}); }}
.bullets {{ display: flex; flex-direction: column; gap: 22px; }}
.b-item {{
    display: flex; align-items: flex-start; gap: 20px; padding: 24px 28px; border-radius: 20px;
    background: rgba(255,255,255,0.055); border: 1.5px solid rgba(255,255,255,0.13);
}}
.b-num {{ font-size: 30px; font-weight: 900; color: {accent}; min-width: 48px; }}
.b-txt {{ font-size: 32px; font-weight: 600; line-height: 1.32; color: rgba(255,255,255,0.94); }}
.code-box {{
    padding: 26px 30px; border-radius: 18px; background: #04070E;
    border: 2px solid {accent2}66; color: {accent};
    font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 27px; line-height: 1.45;
    white-space: pre-wrap; word-break: break-word;
}}
.foot-box {{
    padding: 22px 28px; border-radius: 18px; background: {accent}18; border-left: 6px solid {accent};
    font-size: 30px; font-weight: 700; line-height: 1.35; color: #FFFFFF;
}}
.cta-pill {{
    display: inline-flex; align-items: center; align-self: flex-start;
    padding: 20px 36px; border-radius: 999px; background: {accent}; color: #050B11;
    font-size: 30px; font-weight: 900; letter-spacing: 0.04em;
}}
.bottom-bar {{
    display: flex; justify-content: space-between; align-items: center;
    padding-top: 24px; border-top: 1px solid rgba(255,255,255,0.14);
    font-size: 24px; font-weight: 700; color: rgba(255,255,255,0.58);
}}
</style></head><body>
<div class="top-bar">
    <div class="brand">@AGENTKYSTR</div>
    <div class="counter">0{idx} / 05</div>
</div>
<div class="main">
    <div class="kicker">{kicker}</div>
    <h1>{title}</h1>
    <div class="accent-rule"></div>
    {f'<div class="bullets">{bullets_html}</div>' if bullets_html else ''}
    {code_html}
    {foot_html}
    {f'<div class="cta-pill">SAVE THIS DECK · FOLLOW @AGENTKYSTR</div>' if is_cta else ''}
</div>
<div class="bottom-bar">
    <span>{"SWIPE FOR THE PLAYBOOK →" if idx < 5 else "BOOKMARK FOR LATER"}</span>
    <span>agentkystr · AI & Local Tools</span>
</div>
</body></html>"""

            page.set_content(slide_html, wait_until="load")
            out_jpg = out_dir / f"slide_{idx}.jpg"
            page.screenshot(path=str(out_jpg), type="jpeg", quality=93)
            out_paths.append(out_jpg)

        browser.close()
    return out_paths


def generate_carousel_deck(title: str, line: str) -> dict:
    prompt = f"""Design a crisp, high-save 5-Slide English Instagram PPT-Style Carousel for @agentkystr.
TOPIC: {title}
LINE: {line}

RULES:
- Slide 1: Scroll-stopping cover title (6-10 punchy words) + 1 short takeaway teaser (NO bullets on cover!).
- Slides 2-4: High-signal visual playbook slides (each has 2-3 crisp bullets <= 14 words each, and optional short 2-3 line `code_or_formula` snippet where genuinely helpful).
- Slide 5: Sharp summary takeaway + discussion question title for comments.
- CAPTION MUST BE COMPLEMENTARY & DIFFERENT FROM THE SLIDES! Do NOT repeat the slide bullets — give bonus real-world setup commands, pro pitfalls to avoid, or a quick checklist NOT printed on the slides!

Return ONLY valid raw JSON:
{{
  "accent_hex": "#00F0B5 or topic-native bright hex",
  "accent2_hex": "#38BDF8 or complementary hex",
  "slides": [
    {{"kicker": "2-3 WORDS", "title": "...", "bullets": [], "code_or_formula": "", "takeaway": "..."}},
    {{"kicker": "STEP 01", "title": "...", "bullets": ["...", "..."], "code_or_formula": "...", "takeaway": ""}},
    {{"kicker": "STEP 02", "title": "...", "bullets": ["...", "..."], "code_or_formula": "", "takeaway": "..."}},
    {{"kicker": "STEP 03", "title": "...", "bullets": ["...", "..."], "code_or_formula": "", "takeaway": "..."}},
    {{"kicker": "YOUR TURN", "title": "Short discussion question?", "bullets": ["Key action 1", "Key action 2"], "code_or_formula": "", "takeaway": ""}}
  ],
  "caption": "COMPLEMENTARY IG caption NOT repeating the slides: hook line + 3 bonus tips/commands + comment question + 4-5 hashtags"
}}"""
    raw = call_gpt62("Return ONLY valid raw JSON.", prompt, model="gpt-6.2-sol", expect_json=True)
    return json.loads(raw)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args()

    state = load_state()
    done_run = 0
    for item_id, slug, title, line in CAROUSEL_TOPICS_50:
        if item_id in state["completed"]:
            continue
        if done_run >= args.limit:
            break
        work_dir = BASE_DIR / "studio" / "carousel_work" / item_id.lower()
        work_dir.mkdir(parents=True, exist_ok=True)
        try:
            print(f"\n=== [CAROUSEL {item_id}] {title} ===", flush=True)
            deck = generate_carousel_deck(title, line)
            slides = render_5_slides_html_to_jpg(deck, work_dir)
            cap_path = work_dir / "caption.txt"
            cap_path.write_text(deck["caption"], encoding="utf-8")

            sub_id = gdrive_mkdir(f"{item_id}_{slug}", DRIVE_CAROUSELS_50)
            slide_ids = [gdrive_upload(sp, sub_id) for sp in slides]
            cap_id = gdrive_upload(cap_path, sub_id)

            state["completed"][item_id] = {
                "item_id": item_id, "slug": slug, "title": title, "line": line,
                "drive_folder_id": sub_id, "slide_ids": slide_ids, "caption_id": cap_id,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
            state["failed"].pop(item_id, None)
            save_state(state)
            shutil.rmtree(work_dir, ignore_errors=True)
            done_run += 1
            print(f"  [DONE] {item_id} (5 JPG slides + complementary caption -> Drive folder {sub_id}) [{len(state['completed'])}/50]", flush=True)
        except Exception as e:
            print(f"  [ERROR] {item_id}: {e}", flush=True)
            state["failed"][item_id] = str(e)
            save_state(state)
            time.sleep(2)

    print(f"\n=== CAROUSEL VAULT DONE: {len(state['completed'])}/50 completed ===", flush=True)


if __name__ == "__main__":
    main()
