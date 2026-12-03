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
    invalid_fmt = 0
    with open(SCHEDULE_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        pid = row["post_id"].strip()
        fmt = row["format"].strip()
        files = [p.strip() for p in row["media_files"].split(";") if p.strip()]
        missing = [p for p in files if not (VISUALS_DIR / p).exists()]
        bad_ext = [p for p in files if fmt.lower() == "carousel" and not p.lower().endswith((".jpg", ".jpeg"))]
        if missing:
            print(f"[MISSING] {pid} ({fmt}): {missing}")
            missing_total += len(missing)
        elif bad_ext:
            print(f"[BAD_EXT] {pid} ({fmt}): Meta Graph API requires JPEG (.jpg), found {bad_ext}")
            invalid_fmt += len(bad_ext)
        else:
            print(f"[OK]      {pid} ({fmt:8s}) | {row['publish_date_est']} {row['publish_time_est']} EST | {len(files)} file(s)")
    if missing_total or invalid_fmt:
        print(f"\nFound {missing_total} missing file(s) and {invalid_fmt} invalid format(s). Run `python3 pipeline.py render-all`.")
        sys.exit(1)
    print(f"\nAll {len(rows)} scheduled posts verified (JPEG carousels + MP4 reels) and ready for auto-publishing!")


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
        reserve_cmd = [sys.executable, str(BASE_DIR / "ig_autopublisher.py"), "--reserve"]
        if len(sys.argv) >= 3:
            reserve_cmd += ["--post-id", sys.argv[2]]
        res = subprocess.run(reserve_cmd, capture_output=True, text=True, check=True)
        print(res.stdout, end="")
        reserved_id = ""
        for line in res.stdout.splitlines():
            if line.startswith("RESERVED_POST_ID="):
                reserved_id = line.split("=", 1)[1].strip()
        if reserved_id:
            subprocess.run(
                [sys.executable, str(BASE_DIR / "ig_autopublisher.py"), "--reserved", "--post-id", reserved_id],
                check=True,
            )
    else:
        print(f"Unknown command: {cmd}\n{__doc__}")
        sys.exit(1)


if __name__ == "__main__":
    main()
