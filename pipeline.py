#!/usr/bin/env python3
"""
PromptStack — Single-Command Pipeline CLI
Replaces Canva Pro + CapCut Pro + Later with one unified command.

Usage:
  python3 pipeline.py render-all    # Render all 35 Carousel PNGs + all 7 Reel MP4s
  python3 pipeline.py verify        # Verify all 14 scheduled posts & media files exist
  python3 pipeline.py publish       # Publish due posts via official Instagram Graph API
  python3 pipeline.py publish P01   # Publish a specific post_id immediately
"""

import csv
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCHEDULE_CSV = BASE_DIR / "04_later_schedule_week1.csv"
VISUALS_DIR = BASE_DIR / "visuals"


def verify_all() -> None:
    missing_total = 0
    with open(SCHEDULE_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        pid = row["post_id"].strip()
        fmt = row["format"].strip()
        files = [p.strip() for p in row["media_files"].split(";") if p.strip()]
        missing = [p for p in files if not (VISUALS_DIR / p).exists()]
        if missing:
            print(f"[MISSING] {pid} ({fmt}): {missing}")
            missing_total += len(missing)
        else:
            print(f"[OK]      {pid} ({fmt:8s}) | {row['publish_date_est']} {row['publish_time_est']} EST | {len(files)} file(s)")
    if missing_total:
        print(f"\nFound {missing_total} missing media file(s). Run `python3 pipeline.py render-all`.")
        sys.exit(1)
    print(f"\nAll {len(rows)} scheduled posts verified and ready for auto-publishing!")


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    cmd = sys.argv[1].lower()
    if cmd == "render-all":
        subprocess.run([sys.executable, str(BASE_DIR / "render_carousels.py")], check=True)
        subprocess.run([sys.executable, str(BASE_DIR / "render_reels.py")], check=True)
        verify_all()
    elif cmd == "verify":
        verify_all()
    elif cmd == "publish":
        args = [sys.executable, str(BASE_DIR / "ig_autopublisher.py")]
        if len(sys.argv) >= 3:
            args += ["--post-id", sys.argv[2]]
        subprocess.run(args, check=True)
    else:
        print(f"Unknown command: {cmd}\n{__doc__}")
        sys.exit(1)


if __name__ == "__main__":
    main()
