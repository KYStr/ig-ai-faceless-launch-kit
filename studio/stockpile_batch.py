#!/usr/bin/env python3
"""
AgentKystr Studio — Long-Term Evergreen Stockpile Batch Factory
Mass-produces weeks of evergreen content ahead of schedule once API quota is ready:
  1. `--track glossquote`: Tue/Fri 12:30 EST V3.0 High-Motion GlossQuote Tool Demo Reels
  2. `--track evergreen-reels`: 09:00 EST V3.0 High-Motion Evergreen AI Playbook Reels
  3. `--track all`: Runs both tracks cleanly, skipping any date slot already filled!

Usage:
  python3 studio/stockpile_batch.py --track glossquote --count 6 --start-date 2026-12-08
  python3 studio/stockpile_batch.py --track evergreen-reels --count 7 --start-date 2026-12-10
"""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from autopilot_factory import GLOSSQUOTE_FEATURED_TOOLS, produce_reel

# Curated high-retention evergreen AI topics paired with real official docs/repos for live L1 browser capture
EVERGREEN_AI_PLAYBOOKS = [
    {
        "title": "Model Context Protocol (MCP): Connect Any AI Agent to Your Tools",
        "url": "https://modelcontextprotocol.io/introduction",
        "badge": "AI PLAYBOOK",
    },
    {
        "title": "Prompt Engineering Guide: 5 Patterns That Cut AI Hallucinations",
        "url": "https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview",
        "badge": "PROMPT SYSTEM",
    },
    {
        "title": "Run Frontier Open-Weight LLMs 100% Locally with Ollama",
        "url": "https://github.com/ollama/ollama",
        "badge": "LOCAL AI",
    },
    {
        "title": "Structured Outputs: Stop Parsing Broken JSON from LLMs Forever",
        "url": "https://platform.openai.com/docs/guides/structured-outputs",
        "badge": "DEV WORKFLOW",
    },
    {
        "title": "Browser Use: Let AI Agents Control Real Chrome Automatically",
        "url": "https://github.com/browser-use/browser-use",
        "badge": "AI AGENTS",
    },
    {
        "title": "n8n Open-Source AI Automation: Zero-SaaS Workflows That Run 24/7",
        "url": "https://github.com/n8n-io/n8n",
        "badge": "AUTOMATION",
    },
    {
        "title": "MarkItDown: Turn Any PDF, Word, or Excel File into Clean LLM Markdown",
        "url": "https://github.com/microsoft/markitdown",
        "badge": "FREE AI TOOL",
    },
    {
        "title": "Context Engineering: Why System Prompts Beat 100-Word Hacks",
        "url": "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents",
        "badge": "AI PLAYBOOK",
    },
    {
        "title": "Whisper + FFmpeg: Build Your Own $0 Local Subtitle Engine",
        "url": "https://github.com/openai/whisper",
        "badge": "LOCAL AI",
    },
    {
        "title": "Playwright Automation: Turn Any Website into an API in 20 Lines",
        "url": "https://playwright.dev/python/docs/intro",
        "badge": "DEV WORKFLOW",
    },
]


def next_tue_fri_dates(start: date, count: int) -> list[str]:
    """Return `count` upcoming Tuesday (1) and Friday (4) dates starting on/after `start`."""
    out: list[str] = []
    d = start
    while len(out) < count:
        if d.weekday() in (1, 4):  # Tue or Fri
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def consecutive_dates(start: date, count: int, step_days: int = 1) -> list[str]:
    return [(start + timedelta(days=i * step_days)).isoformat() for i in range(count)]


def main() -> None:
    ap = argparse.ArgumentParser(description="Batch-produce long-term evergreen IG Reels stockpile.")
    ap.add_argument("--track", choices=["glossquote", "evergreen-reels", "all"], required=True)
    ap.add_argument("--count", type=int, default=4, help="Number of Reels to produce per selected track")
    ap.add_argument("--start-date", default="2026-12-08", help="Start YYYY-MM-DD (EST)")
    ap.add_argument("--step-days", type=int, default=1, help="Days between evergreen-reels (1=daily, 2=every other day)")
    ap.add_argument("--dry-run", action="store_true", help="Print planned schedule & estimated cost without API calls")
    args = ap.parse_args()

    start_d = date.fromisoformat(args.start_date)
    jobs: list[dict] = []

    if args.track in ("glossquote", "all"):
        dates = next_tue_fri_dates(start_d, args.count)
        for i, d_str in enumerate(dates):
            tool = GLOSSQUOTE_FEATURED_TOOLS[i % len(GLOSSQUOTE_FEATURED_TOOLS)]
            jobs.append({
                "mode": "glossquote-bonus",
                "date": d_str,
                "url": tool["url"],
                "title": tool["title"],
                "badge": "FREE BROWSER TOOL",
            })

    if args.track in ("evergreen-reels", "all"):
        eg_start = max(start_d, date(2026, 12, 10))
        dates = consecutive_dates(eg_start, args.count, step_days=args.step_days)
        for i, d_str in enumerate(dates):
            item = EVERGREEN_AI_PLAYBOOKS[i % len(EVERGREEN_AI_PLAYBOOKS)]
            jobs.append({
                "mode": "evergreen-reel",
                "date": d_str,
                "url": item["url"],
                "title": item["title"],
                "badge": item["badge"],
            })

    est_low = len(jobs) * 0.21
    est_high = len(jobs) * 0.24
    print(f"=== Evergreen Stockpile Plan: {len(jobs)} V3.0 High-Motion Reels (Est. ${est_low:.2f}-${est_high:.2f} USD) ===")
    for idx, j in enumerate(jobs, 1):
        slot = "12:30 EST" if j["mode"] == "glossquote-bonus" else "09:00 EST"
        print(f"  {idx:02d}. [{j['date']} {slot}] ({j['mode']}) {j['title']} -> {j['url']}")

    if args.dry_run:
        print("\n[Dry Run] No API calls made. Remove --dry-run to execute batch production.")
        return

    produced = 0
    for idx, j in enumerate(jobs, 1):
        print(f"\n>>> Running job {idx}/{len(jobs)}: {j['date']} | {j['title']}", flush=True)
        try:
            res = produce_reel(
                mode=j["mode"],
                schedule_date=j["date"],
                aspect="9:16",
                force=False,
                override_url=j["url"],
                override_title=j["title"],
                override_badge=j["badge"],
            )
            if res:
                produced += 1
        except Exception as e:
            print(f"[ERROR] Job {idx} failed ({j['title']}): {e}", flush=True)

    print(f"\n=== Stockpile Batch Finished: {produced}/{len(jobs)} Reels produced & scheduled! ===")


if __name__ == "__main__":
    main()
