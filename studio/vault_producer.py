#!/usr/bin/env python3
"""
AgentKystr Studio — Resumable 100-Reel Stockpile Vault Producer (Line 1: 50 GlossQuote + Line 2: 50 AI Tools)
Produces 100 bespoke V4.0 broadcast Reels ("Iron Shell + Bespoke Soul" + Playwright self-check),
uploads each MP4 + caption .txt directly into organized Google Drive folders:
  - stockpile_vault/01_glossquote_50/  (ID: 1s34g8rC8gTTx2Jv6ptrgSFycf67LEHcS)
  - stockpile_vault/02_ai_tools_50/    (ID: 1HYe1OpupL3oRAdqFZFXYJexQWCJfEpWK)
Updates a master `vault_manifest.csv` on Google Drive after every video and cleans up local MP4s
after verified upload so VM disk stays lean. 100% resumable via `studio/vault_state.json`.
"""

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from media_fetcher import capture_clean_page_asset, generate_l2_openai_image
from voice_engine import align_beats_and_captions, extract_word_timestamps, synthesize_voiceover
from shell_v40 import assemble_v40_shell_html
from compositor import render_composite_video
from autopilot_factory import (
    generate_v40_creative_bundle,
    generate_v40_storyboard,
    smoke_test_v40_stage,
)

DRIVE_VAULT_ROOT = "1JjdTqvvrF1Gp6CSMfB4z751OknGvxLjl"
DRIVE_LINE1_GQ = "1s34g8rC8gTTx2Jv6ptrgSFycf67LEHcS"
DRIVE_LINE2_AI = "1HYe1OpupL3oRAdqFZFXYJexQWCJfEpWK"

STATE_FILE = BASE_DIR / "studio" / "vault_state.json"
MANIFEST_CSV = BASE_DIR / "studio" / "vault_manifest.csv"

# === LINE 1: 50 GLOSSQUOTE LOCAL BROWSER TOOLS (100% Real Subdomain Apps!) ===
LINE1_GLOSSQUOTE_50 = [
    ("GQ_001", "quote", "Quick Quote Builder — Clean Client Quotes in 60 Seconds", "https://quote.glossquote.com/en/index.html"),
    ("GQ_002", "agenda", "Meeting Agenda Builder — Structured Agendas in Your Browser", "https://agenda.glossquote.com/en/index.html"),
    ("GQ_003", "bookmarks", "Local Bookmark Manager — Clean & Organize Saved Links Privately", "https://bookmarks.glossquote.com/en/index.html"),
    ("GQ_004", "boxfit", "Box Fit Calculator — Pack Shipping Boxes Without Wasted Space", "https://boxfit.glossquote.com/en/index.html"),
    ("GQ_005", "cart", "Shopping Cart Price Tracker — Compare Multi-Store Totals Locally", "https://cart.glossquote.com/en/index.html"),
    ("GQ_006", "checksum", "Local File Checksum Verifier — SHA-256 Hash Without Uploading", "https://checksum.glossquote.com/en/index.html"),
    ("GQ_007", "chunks", "Text Chunk Splitter — Split Long Docs for LLM Prompts Locally", "https://chunks.glossquote.com/en/index.html"),
    ("GQ_008", "colors", "Color Palette & Contrast Checker — Instant Accessible Hex Combos", "https://colors.glossquote.com/en/index.html"),
    ("GQ_009", "csv", "Local CSV Cleaner & Viewer — Inspect Huge CSVs in Browser RAM", "https://csv.glossquote.com/en/index.html"),
    ("GQ_010", "cuts", "Material Cut-List Optimizer — Minimize Wood & Sheet Waste", "https://cuts.glossquote.com/en/index.html"),
    ("GQ_011", "date", "Date & Business-Day Calculator — Exact Deadlines in Seconds", "https://date.glossquote.com/en/index.html"),
    ("GQ_012", "decide", "Weighted Decision Matrix — Rank Tough Choices Objectively", "https://decide.glossquote.com/en/index.html"),
    ("GQ_013", "diff", "Private Text Diff Checker — Compare Two Drafts Without Cloud Leaks", "https://diff.glossquote.com/en/index.html"),
    ("GQ_014", "duplicates", "Instant Duplicate Line Remover — Clean Lists Locally in 1 Click", "https://duplicates.glossquote.com/en/index.html"),
    ("GQ_015", "file-bundles", "File Bundle Checklist — Package Client Deliverables Zero-Miss", "https://file-bundles.glossquote.com/en/index.html"),
    ("GQ_016", "focus", "Zero-Distraction Focus Timer — Browser Pomodoro With No Account", "https://focus.glossquote.com/en/index.html"),
    ("GQ_017", "grades", "Weighted Grade Calculator — Know Exact Final Exam Score Needed", "https://grades.glossquote.com/en/index.html"),
    ("GQ_018", "groups", "Fair Random Group Generator — Split Teams & Workshops Instantly", "https://groups.glossquote.com/en/index.html"),
    ("GQ_019", "hours", "Work Hours & Timesheet Calculator — Total Billable Time Locally", "https://hours.glossquote.com/en/index.html"),
    ("GQ_020", "images", "Local Batch Image Resizer & Converter — Zero Server Uploads", "https://images.glossquote.com/en/index.html"),
    ("GQ_021", "json", "Local JSON Formatter & Validator — Debug Private Payloads Safely", "https://json.glossquote.com/en/index.html"),
    ("GQ_022", "labels", "Printable Label Sheet Generator — Custom Address & Box Labels", "https://labels.glossquote.com/en/index.html"),
    ("GQ_023", "lists", "List Compare & Set Operations — Intersect & Subtract Lists Fast", "https://lists.glossquote.com/en/index.html"),
    ("GQ_024", "locale-check", "i18n Locale Key Checker — Catch Missing Translation Keys Locally", "https://locale-check.glossquote.com/en/index.html"),
    ("GQ_025", "media", "Local Media Metadata Inspector — Check Video & Image Specs Privately", "https://media.glossquote.com/en/index.html"),
    ("GQ_026", "meet", "Multi-Timezone Meeting Planner — Find Fair Global Call Slots", "https://meet.glossquote.com/en/index.html"),
    ("GQ_027", "packing", "Smart Travel Packing List — Reusable Checklists Stored Locally", "https://packing.glossquote.com/en/index.html"),
    ("GQ_028", "picklist", "Warehouse Picklist Generator — Batch Order Picking in Browser", "https://picklist.glossquote.com/en/index.html"),
    ("GQ_029", "price", "Unit Price & Margin Calculator — Spot Real Bulk Deals Instantly", "https://price.glossquote.com/en/index.html"),
    ("GQ_030", "printsize", "DPI & Print Size Calculator — Never Print Blurry Posters Again", "https://printsize.glossquote.com/en/index.html"),
    ("GQ_031", "reading", "Reading Time & Word Count Estimator — Pace Scripts Accurately", "https://reading.glossquote.com/en/index.html"),
    ("GQ_032", "recipe", "Recipe Scaler & Unit Converter — Scale Servings Without Math Errors", "https://recipe.glossquote.com/en/index.html"),
    ("GQ_033", "restock", "Inventory Restock Calculator — Reorder Points Before Stockouts", "https://restock.glossquote.com/en/index.html"),
    ("GQ_034", "review", "Structured Code & Doc Review Checklist — Catch Bugs Before Shipping", "https://review.glossquote.com/en/index.html"),
    ("GQ_035", "rota", "Fair Shift & On-Call Rota Builder — Balance Team Schedules Locally", "https://rota.glossquote.com/en/index.html"),
    ("GQ_036", "shopping-list", "Categorized Grocery List Builder — Fast Offline-Ready Shopping", "https://shopping-list.glossquote.com/en/index.html"),
    ("GQ_037", "split", "Group Expense Splitter — Settle Trip Bills With Minimum Transfers", "https://split.glossquote.com/en/index.html"),
    ("GQ_038", "subscriptions", "Subscription Audit Tracker — Spot Hidden Recurring Costs Privately", "https://subscriptions.glossquote.com/en/index.html"),
    ("GQ_039", "subtitles", "Local SRT Subtitle Cleaner & Shifter — Fix Out-of-Sync Captions", "https://subtitles.glossquote.com/en/index.html"),
    ("GQ_040", "templates", "Reusable Email & Prompt Templates — Fill Variables Locally Fast", "https://templates.glossquote.com/en/index.html"),
    ("GQ_041", "text", "All-in-One Local Text Transformer — Case, Trim, Regex in Browser", "https://text.glossquote.com/en/index.html"),
    ("GQ_042", "tiles", "Room Tile & Flooring Area Calculator — Exact Box Count + Waste", "https://tiles.glossquote.com/en/index.html"),
    ("GQ_043", "units", "Instant Engineering & Everyday Unit Converter — Zero Ads Local", "https://units.glossquote.com/en/index.html"),
    ("GQ_044", "urls", "Bulk URL Cleaner & UTM Stripper — Sanitize Links Privately", "https://urls.glossquote.com/en/index.html"),
    ("GQ_045", "image-pdf-receipts", "Tax Season Receipt Bundler — Merge 20 Receipts Into 1 Local PDF", "https://image-pdf.glossquote.com/en/index.html"),
    ("GQ_046", "reconcile-invoices", "Invoice vs Bank CSV Audit — Catch Missing Payments Locally", "https://reconcile.glossquote.com/en/index.html"),
    ("GQ_047", "redact-ids", "Blur Passport & Bank Details Before Emailing — 100% Browser RAM", "https://redact.glossquote.com/en/index.html"),
    ("GQ_048", "bilingual-subs-study", "Language Learning Dual Subtitles — Merge Two SRTs in 10 Seconds", "https://bilingual-subs.glossquote.com/en/index.html"),
    ("GQ_049", "glossquote-privacy-suite", "Why Free Online File Converters Are a Privacy Trap — GlossQuote Suite", "https://glossquote.com/en/index.html"),
    ("GQ_050", "glossquote-45-tools", "45+ Free Zero-Upload Browser Tools Replacing Paid Subscriptions", "https://glossquote.com/en/index.html"),
]

# === LINE 2: 50 CURATED EVERGREEN AI & DEVELOPER TOOLS (100% Real Official Repos/Docs!) ===
LINE2_AI_TOOLS_50 = [
    ("AI_001", "n8n", "n8n: Open-Source AI Workflow Automation You Can Self-Host", "https://github.com/n8n-io/n8n"),
    ("AI_002", "dify", "Dify: Build Visual AI Agent Apps & RAG Pipelines Open-Source", "https://github.com/langgenius/dify"),
    ("AI_003", "open-webui", "Open WebUI: A Private ChatGPT Interface for Local LLMs", "https://github.com/open-webui/open-webui"),
    ("AI_004", "vllm", "vLLM: Serve Open-Weight LLMs at 10x Higher Throughput", "https://github.com/vllm-project/vllm"),
    ("AI_005", "llama-cpp", "llama.cpp: Run Quantized Frontier LLMs on Plain Laptop CPUs", "https://github.com/ggml-org/llama.cpp"),
    ("AI_006", "whisper", "OpenAI Whisper: Build Your Own $0 Local Speech-to-Text Engine", "https://github.com/openai/whisper"),
    ("AI_007", "faster-whisper", "Faster-Whisper: 4x Faster Local Transcription With Less VRAM", "https://github.com/SYSTRAN/faster-whisper"),
    ("AI_008", "crawl4ai", "Crawl4AI: Turn Any Live Website Into Clean LLM-Ready Markdown", "https://github.com/unclecode/crawl4ai"),
    ("AI_009", "firecrawl", "Firecrawl: Scrape Entire Docs Sites Into Structured AI Data", "https://github.com/mendableai/firecrawl"),
    ("AI_010", "playwright", "Playwright: Automate Any Browser Workflow With 20 Lines of Code", "https://playwright.dev/python/docs/intro"),
    ("AI_011", "langgraph", "LangGraph: Build Stateful Multi-Agent Loops That Don't Drift", "https://github.com/langchain-ai/langgraph"),
    ("AI_012", "crewai", "CrewAI: Orchestrate Role-Based AI Agent Teams in Python", "https://github.com/crewAIInc/crewAI"),
    ("AI_013", "autogen", "Microsoft AutoGen: Event-Driven Multi-Agent AI Framework", "https://github.com/microsoft/autogen"),
    ("AI_014", "pydantic-ai", "PydanticAI: Type-Safe Production AI Agents With Guaranteed Schemas", "https://github.com/pydantic/pydantic-ai"),
    ("AI_015", "smolagents", "Hugging Face smolagents: Lightweight Code-Writing AI Agents", "https://github.com/huggingface/smolagents"),
    ("AI_016", "agno", "Agno: High-Speed Multimodal AI Agents With Built-In Memory", "https://github.com/agno-agi/agno"),
    ("AI_017", "cline", "Cline: Autonomous Open-Source Coding Agent Inside VS Code", "https://github.com/cline/cline"),
    ("AI_018", "aider", "Aider: Pair-Program Directly in Your Terminal With Git Commits", "https://github.com/Aider-AI/aider"),
    ("AI_019", "continue-dev", "Continue: Open-Source AI Autocomplete & Chat for Any IDE", "https://github.com/continuedev/continue"),
    ("AI_020", "roo-code", "Roo Code: Custom Multi-Mode AI Coding Team Inside VS Code", "https://github.com/RooCodeInc/Roo-Code"),
    ("AI_021", "docling", "IBM Docling: Parse Complex PDFs & Tables Cleanly for AI RAG", "https://github.com/docling-project/docling"),
    ("AI_022", "unstructured", "Unstructured: Ingest PDFs, Slides & Emails Into Vector Databases", "https://github.com/Unstructured-IO/unstructured"),
    ("AI_023", "litellm", "LiteLLM: Call 100+ LLMs Through One Unified OpenAI-Style API", "https://github.com/BerriAI/litellm"),
    ("AI_024", "promptfoo", "Promptfoo: Unit-Test Your Prompts & Catch LLM Regressions Early", "https://github.com/promptfoo/promptfoo"),
    ("AI_025", "langfuse", "Langfuse: Open-Source LLM Observability, Tracing & Cost Analytics", "https://github.com/langfuse/langfuse"),
    ("AI_026", "deepeval", "DeepEval: Pytest-Style Evaluation Suite for Hallucination Checks", "https://github.com/confident-ai/deepeval"),
    ("AI_027", "mem0", "Mem0: Give Any AI Assistant Persistent Long-Term User Memory", "https://github.com/mem0ai/mem0"),
    ("AI_028", "letta", "Letta (MemGPT): Agents That Manage Their Own Long-Term Memory", "https://github.com/letta-ai/letta"),
    ("AI_029", "fastmcp", "FastMCP: Build Custom MCP Tool Servers in 15 Lines of Python", "https://github.com/jlowin/fastmcp"),
    ("AI_030", "mcp-servers", "Official MCP Servers: Plug GitHub, Postgres & Files Into Agents", "https://github.com/modelcontextprotocol/servers"),
    ("AI_031", "instructor", "Instructor: Force Every LLM Call to Return Validated JSON", "https://github.com/567-labs/instructor"),
    ("AI_032", "dspy", "DSPy: Optimize Prompts Programmatically Instead of Guesswork", "https://github.com/stanfordnlp/dspy"),
    ("AI_033", "qdrant", "Qdrant: High-Speed Rust Vector Search Engine for Production RAG", "https://github.com/qdrant/qdrant"),
    ("AI_034", "chroma", "Chroma: The Easiest Local Vector Database to Prototype AI Memory", "https://github.com/chroma-core/chroma"),
    ("AI_035", "supabase-pgvector", "Supabase pgvector: Store App Data & AI Embeddings in One Postgres", "https://github.com/supabase/supabase"),
    ("AI_036", "comfyui", "ComfyUI: Node-Based Visual Workflows for Local AI Image & Video", "https://github.com/comfyanonymous/ComfyUI"),
    ("AI_037", "transformers", "Hugging Face Transformers: One Library for 1M+ Open AI Models", "https://github.com/huggingface/transformers"),
    ("AI_038", "uv-python", "uv: 100x Faster Python Package Manager Built in Rust by Astral", "https://github.com/astral-sh/uv"),
    ("AI_039", "marimo", "Marimo: Reactive Python Notebooks That Never Get Out of Sync", "https://github.com/marimo-team/marimo"),
    ("AI_040", "ffmpeg-automation", "FFmpeg: Automate Video Editing, Loudness & Subtitles at $0 Cost", "https://github.com/FFmpeg/FFmpeg"),
    ("AI_041", "yt-dlp", "yt-dlp: Open-Source Media & Subtitle Extractor for Research Pipelines", "https://github.com/yt-dlp/yt-dlp"),
    ("AI_042", "whisperx", "WhisperX: Word-Level Timestamps & Speaker Diarization Locally", "https://github.com/m-bain/whisperX"),
    ("AI_043", "kokoro-tts", "Kokoro-82M: Ultra-Fast Natural Open-Weight Text-to-Speech Locally", "https://github.com/hexgrad/kokoro"),
    ("AI_044", "lmstudio-mlx", "MLX-LM: Run Fast Quantized LLMs Natively on Apple Silicon Macs", "https://github.com/ml-explore/mlx-lm"),
    ("AI_045", "flowise", "Flowise: Drag-and-Drop Visual Builder for Custom AI Chatflows", "https://github.com/FlowiseAI/Flowise"),
    ("AI_046", "activepieces", "Activepieces: Open-Source Zapier Alternative With AI-First Steps", "https://github.com/activepieces/activepieces"),
    ("AI_047", "stagehand", "Stagehand: Reliable AI Browser Automation Combining Code + Agents", "https://github.com/browserbase/stagehand"),
    ("AI_048", "e2b-sandbox", "E2B: Secure Cloud Sandboxes for AI Agents Running Untrusted Code", "https://github.com/e2b-dev/E2B"),
    ("AI_049", "context-engineering", "Context Engineering: Why System Architecture Beats Prompt Hacks", "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents"),
    ("AI_050", "structured-outputs", "Structured Outputs: Stop Parsing Broken LLM JSON Forever", "https://platform.openai.com/docs/guides/structured-outputs"),
]


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"completed": {}, "failed": {}, "manifest_drive_id": None}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def gdrive_upload(local_path: Path, parent_id: str) -> str:
    out = subprocess.check_output(
        ["gdrive", "mutate", "upload", str(local_path), "--parent", parent_id],
        text=True,
    )
    m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m:
        raise RuntimeError(f"Could not parse Drive file ID from: {out}")
    return m.group(1)


def sync_manifest_to_drive(state: dict) -> None:
    fields = [
        "item_id", "line", "slug", "title", "source_url",
        "mp4_filename", "drive_mp4_id", "drive_caption_id",
        "duration_s", "completed_at", "caption",
    ]
    rows = [state["completed"][k] for k in sorted(state["completed"].keys())]
    with open(MANIFEST_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    if state.get("manifest_drive_id"):
        subprocess.run(
            ["gdrive", "mutate", "update", state["manifest_drive_id"], str(MANIFEST_CSV)],
            check=True, stdout=subprocess.DEVNULL,
        )
    else:
        fid = gdrive_upload(MANIFEST_CSV, DRIVE_VAULT_ROOT)
        state["manifest_drive_id"] = fid
        save_state(state)


DRIVE_RENDER_QUEUE = "19I2gaokPzBD8DtfJjWI8idz4KFoMIHPi"


import threading
_STATE_LOCK = threading.Lock()


def produce_vault_item(item_id: str, line: str, slug: str, title: str, url: str, state: dict, prep_only: bool = False, github_release: bool = False) -> None:
    mode = "glossquote-bonus" if line == "glossquote" else "evergreen-reel"
    drive_folder = DRIVE_LINE1_GQ if line == "glossquote" else DRIVE_LINE2_AI
    target_subfolder = "01_glossquote_50" if line == "glossquote" else "02_ai_tools_50"
    domain = urllib.parse.urlparse(url).netloc.replace("www.", "")

    work_dir = BASE_DIR / "studio" / "vault_work" / item_id.lower()
    work_dir.mkdir(parents=True, exist_ok=True)
    mp4_name = f"{item_id}_{slug}.mp4"
    cap_name = f"{item_id}_{slug}_caption.txt"
    zip_name = f"{item_id}_{slug}.zip"
    out_mp4 = work_dir / mp4_name
    out_cap = work_dir / cap_name

    print(f"\n========== [VAULT {item_id}] ({line}, prep_only={prep_only}) {title} ==========", flush=True)
    extra_ctx = (
        f"Free 100% local browser utility at {url} — zero file uploads, runs privately in browser RAM."
        if line == "glossquote"
        else ""
    )

    # 1. L1 Clean Page Capture
    try:
        l1 = capture_clean_page_asset(url, work_dir)
        extracted_text = l1["extracted_text"]
    except Exception as e:
        print(f"  [L1 Warn {item_id}] Page capture fallback ({e}); using title/domain context", flush=True)
        extracted_text = f"{title} ({url}). {extra_ctx}"

    # 2. Creative Director (`gpt-6.2-sol` with Complementary Non-Repeating IG Captions)
    sb = generate_v40_storyboard(title, url, domain, mode, extracted_text, extra_context=extra_ctx)
    (work_dir / "storyboard_v40.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. L2 Photorealistic Backdrops (`gpt-image-2.6-flare`)
    img_model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    generate_l2_openai_image(sb["image_prompt_1"], work_dir / "l2_scene_1.jpg", model=img_model, orientation="portrait")
    generate_l2_openai_image(sb["image_prompt_2"], work_dir / "l2_scene_2.jpg", model=img_model, orientation="portrait")

    # 4. Voiceover (Fish Drama 3 @ 1.25x, 0.00s trim) + Beat-Locked Whisper Alignment
    full_script = " ".join(b["spoken"].strip() for b in sb["beats"])
    vo_mp3 = work_dir / "voiceover_v40.mp3"
    synthesize_voiceover(full_script, vo_mp3)
    whisper_json = work_dir / "whisper_v40.json"
    extract_word_timestamps(vo_mp3, whisper_json)
    al = align_beats_and_captions(sb["beats"], whisper_json, keywords=sb.get("highlight_keywords", []))
    (work_dir / "alignment_v40.json").write_text(json.dumps(al, indent=2, ensure_ascii=False), encoding="utf-8")

    # 5. Bespoke Motion Artist + Playwright Zero-Overlap Self-Check (up to 2 attempts)
    html_path = None
    last_err = None
    for attempt in range(1, 3):
        bundle = generate_v40_creative_bundle(
            work_dir, sb, al, source_domain=domain, mode=mode,
            width=1080, height=1920, prev_error=last_err,
        )
        html_path = assemble_v40_shell_html(work_dir, sb, al, bundle, width=1080, height=1920)
        try:
            smoke_test_v40_stage(html_path, al["beat_starts"], al["duration"], 1080, 1920)
            print(f"  [Self-Check {item_id}] PASSED on attempt {attempt}!", flush=True)
            break
        except Exception as exc:
            last_err = str(exc)
            print(f"  [Self-Check {item_id}] Attempt {attempt} caught: {last_err}", flush=True)
            if attempt == 2:
                raise

    assert html_path is not None
    out_cap.write_text(sb["caption"], encoding="utf-8")

    if prep_only:
        import zipfile
        meta = {
            "item_id": item_id,
            "line": line,
            "slug": slug,
            "title": title,
            "source_url": url,
            "target_subfolder": target_subfolder,
            "mp4_filename": mp4_name,
            "cap_filename": cap_name,
            "duration": al["duration"],
            "transition_times": al["transition_times"],
            "fps": 30,
            "width": 1080,
            "height": 1920,
        }
        (work_dir / "render_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        zip_path = work_dir / zip_name
        bundle_files = [
            "l4_stage_v40.html", "l2_scene_1.jpg", "l2_scene_2.jpg", "l1_app_ui.jpg",
            "voiceover_v40.mp3", "render_meta.json", cap_name,
        ]
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fn in bundle_files:
                fp = work_dir / fn
                if fp.exists():
                    zf.write(fp, arcname=fn)
        if github_release:
            subprocess.run(
                ["gh", "release", "upload", "vault-render-queue", str(zip_path), "--clobber"],
                check=True,
                capture_output=True,
                text=True,
            )
            zip_id = f"gh-release:vault-render-queue/{zip_name}"
            cap_id = ""
        else:
            zip_id = gdrive_upload(zip_path, DRIVE_RENDER_QUEUE)
            cap_id = gdrive_upload(out_cap, drive_folder)
        with _STATE_LOCK:
            state.setdefault("prepped", {})[item_id] = {
                "item_id": item_id,
                "line": line,
                "slug": slug,
                "title": title,
                "source_url": url,
                "mp4_filename": mp4_name,
                "drive_zip_id": zip_id,
                "drive_caption_id": cap_id,
                "duration_s": al["duration"],
                "prepped_at": datetime.utcnow().isoformat() + "Z",
                "caption": sb["caption"],
            }
            state["failed"].pop(item_id, None)
            save_state(state)
            total_ready = len(state["completed"]) + len(state["prepped"])
        shutil.rmtree(work_dir, ignore_errors=True)
        dest = "GitHub Release vault-render-queue" if github_release else "Drive render_queue_zips/"
        print(f"  [PREPPED {item_id}] {zip_name} ({zip_id}) -> {dest} ({total_ready}/100 total)", flush=True)
        return

    # 6. Full Local Broadcast 30fps Mastering + Automated QA Gate
    render_composite_video(
        html_path, out_mp4, vo_mp3, al["duration"],
        fps=30, width=1080, height=1920, beat_times=al["transition_times"],
    )

    mp4_id = gdrive_upload(out_mp4, drive_folder)
    cap_id = gdrive_upload(out_cap, drive_folder)
    with _STATE_LOCK:
        state["completed"][item_id] = {
            "item_id": item_id,
            "line": line,
            "slug": slug,
            "title": title,
            "source_url": url,
            "mp4_filename": mp4_name,
            "drive_mp4_id": mp4_id,
            "drive_caption_id": cap_id,
            "duration_s": al["duration"],
            "completed_at": datetime.utcnow().isoformat() + "Z",
            "caption": sb["caption"],
        }
        state["failed"].pop(item_id, None)
        save_state(state)
        sync_manifest_to_drive(state)
        total_done = len(state["completed"])
    shutil.rmtree(work_dir, ignore_errors=True)
    print(f"  [DONE {item_id}] archived to Drive & local temp cleaned! ({total_done}/100 total)", flush=True)


def main() -> None:
    import concurrent.futures
    ap = argparse.ArgumentParser()
    ap.add_argument("--line", choices=["glossquote", "ai-tools", "all"], default="all")
    ap.add_argument("--limit", type=int, default=100, help="Max items to produce in this run")
    ap.add_argument("--prep-only", action="store_true", help="Fast packager mode: generate all assets & upload .zip to Drive render_queue_zips/")
    ap.add_argument("--github-release", action="store_true", help="Upload prepped .zip bundles to GitHub Release vault-render-queue instead of Google Drive (for GitHub Actions)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel worker threads in --prep-only mode (default 4)")
    args = ap.parse_args()

    state = load_state()
    prepped = state.setdefault("prepped", {})
    queue: list[tuple[str, str, str, str, str]] = []
    if args.line in ("glossquote", "all"):
        for item_id, slug, title, url in LINE1_GLOSSQUOTE_50:
            queue.append((item_id, "glossquote", slug, title, url))
    if args.line in ("ai-tools", "all"):
        for item_id, slug, title, url in LINE2_AI_TOOLS_50:
            queue.append((item_id, "ai-tools", slug, title, url))

    if args.line == "all":
        interleaved = []
        for a, b in zip(LINE1_GLOSSQUOTE_50, LINE2_AI_TOOLS_50):
            interleaved.append((a[0], "glossquote", a[1], a[2], a[3]))
            interleaved.append((b[0], "ai-tools", b[1], b[2], b[3]))
        queue = interleaved

    pending = [
        item for item in queue
        if item[0] not in state["completed"] and not (args.prep_only and item[0] in prepped)
    ][: args.limit]

    workers = max(1, args.workers) if args.prep_only else 1
    print(f"=== VAULT PRODUCER STARTING: {len(pending)} pending items | prep_only={args.prep_only} | github_release={args.github_release} | workers={workers} ===", flush=True)

    def _run_one(item: tuple[str, str, str, str, str]) -> None:
        item_id, line, slug, title, url = item
        try:
            produce_vault_item(item_id, line, slug, title, url, state, prep_only=args.prep_only, github_release=args.github_release)
        except Exception as e:
            print(f"  [ERROR {item_id}] failed: {e}", flush=True)
            with _STATE_LOCK:
                state["failed"][item_id] = {"error": str(e), "at": datetime.utcnow().isoformat() + "Z"}
                save_state(state)

    if workers > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_run_one, pending))
    else:
        for item in pending:
            _run_one(item)

    print(
        f"\n=== VAULT PRODUCER FINISHED: {len(state['completed'])} rendered | {len(state.get('prepped', {}))} prepped for Colab | {len(state['failed'])} failed ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
