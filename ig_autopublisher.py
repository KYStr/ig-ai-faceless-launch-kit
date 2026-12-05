#!/usr/bin/env python3
"""
PromptStack — Self-Hosted Instagram Auto-Publisher (Zero-SaaS Later Replacement)
Uses the official Meta Instagram Graph API (no unofficial scraping, 100% compliant).

Features:
- Reads `04_later_schedule_week1.csv`
- Publishes due Multi-Slide Carousels (`CAROUSEL`) and Reels (`REELS`)
- Automatically posts niche hashtags as the first comment (keeps Reel captions short!)
- Idempotent state tracking via `published_state.json` (safe for cron / GitHub Actions)
- Built-in `--dry-run` mode to verify schedule & media paths before going live

Usage:
  python3 ig_autopublisher.py --dry-run
  python3 ig_autopublisher.py --post-id P01 --dry-run
  python3 ig_autopublisher.py --reserve --post-id P01
  python3 ig_autopublisher.py --reserved --post-id P01
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
SCHEDULE_CSV = BASE_DIR / "04_later_schedule_week1.csv"
STATE_FILE = BASE_DIR / "published_state.json"
VISUALS_DIR = BASE_DIR / "visuals"

EST = ZoneInfo("America/New_York")


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_state(state_path: Path = STATE_FILE) -> dict:
    if state_path.exists():
        return json.loads(state_path.read_text(encoding="utf-8"))
    return {"published": {}}


def save_state(state: dict, state_path: Path = STATE_FILE) -> None:
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def graph_request(method: str, url: str, params: dict | None = None) -> dict:
    params = params or {}
    if method.upper() == "GET":
        qs = urllib.parse.urlencode(params)
        full_url = f"{url}?{qs}" if qs else url
        req = urllib.request.Request(full_url, method="GET")
    else:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Instagram Graph API HTTP {e.code} on {url}: {err_body}") from e


def wait_for_container(api_base: str, creation_id: str, token: str, timeout_sec: int = 180) -> None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        res = graph_request(
            "GET",
            f"{api_base}/{creation_id}",
            {"fields": "status_code,status", "access_token": token},
        )
        code = res.get("status_code", "")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {creation_id} failed with status={res}")
        time.sleep(5)
    raise TimeoutError(f"Container {creation_id} did not finish within {timeout_sec}s")


def build_public_url(base_url: str, rel_media_path: str) -> str:
    clean_base = base_url.rstrip("/")
    clean_rel = rel_media_path.lstrip("/")
    return f"{clean_base}/{clean_rel}"


def publish_carousel(api_base: str, ig_user_id: str, token: str, media_urls: list[str], caption: str) -> str:
    child_ids: list[str] = []
    for url in media_urls:
        child = graph_request(
            "POST",
            f"{api_base}/{ig_user_id}/media",
            {
                "image_url": url,
                "is_carousel_item": "true",
                "access_token": token,
            },
        )
        child_ids.append(child["id"])

    parent = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media",
        {
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": token,
        },
    )
    creation_id = parent["id"]
    wait_for_container(api_base, creation_id, token)

    pub = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media_publish",
        {"creation_id": creation_id, "access_token": token},
    )
    return pub["id"]


def publish_reel(api_base: str, ig_user_id: str, token: str, video_url: str, caption: str) -> str:
    container = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        },
    )
    creation_id = container["id"]
    wait_for_container(api_base, creation_id, token, timeout_sec=240)

    pub = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media_publish",
        {"creation_id": creation_id, "access_token": token},
    )
    return pub["id"]


def post_first_comment(api_base: str, media_id: str, token: str, comment_text: str) -> None:
    if not comment_text.strip():
        return
    graph_request(
        "POST",
        f"{api_base}/{media_id}/comments",
        {"message": comment_text.strip(), "access_token": token},
    )


def main() -> None:
    load_dotenv(BASE_DIR / ".env")

    parser = argparse.ArgumentParser(description="Self-hosted Instagram Graph API Auto-Publisher")
    parser.add_argument("--schedule", default=str(SCHEDULE_CSV), help="Path to schedule CSV")
    parser.add_argument("--state-file", default=str(STATE_FILE), help="Path to published state JSON")
    parser.add_argument("--post-id", default=None, help="Publish a specific post_id (e.g. P01) regardless of clock")
    parser.add_argument("--dry-run", action="store_true", help="Validate files and print API payloads without publishing")
    parser.add_argument("--max-per-run", type=int, default=1, help="Max due posts to publish in one cron invocation")
    parser.add_argument("--reserve", action="store_true", help="Reserve one due post without publishing")
    parser.add_argument("--reserved", action="store_true", help="Publish the reserved post specified by --post-id")
    args = parser.parse_args()
    state_path = Path(args.state_file)

    if args.reserve and (args.dry_run or args.reserved):
        parser.error("--reserve cannot be combined with --dry-run or --reserved")
    if not (args.reserve or args.reserved or args.dry_run):
        parser.error("Reserve the post before publishing with --reserved")

    api_base = os.environ.get("IG_GRAPH_API_BASE", "https://graph.facebook.com/v21.0").rstrip("/")
    ig_user_id = os.environ.get("IG_USER_ID", "")
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    media_base_url = os.environ.get("PUBLIC_MEDIA_BASE_URL", "https://YOUR_PUBLIC_HOST/visuals")

    if not args.dry_run and not args.reserve and (not ig_user_id or not token or "YOUR_PUBLIC_HOST" in media_base_url):
        print("ERROR: Missing IG_USER_ID, IG_ACCESS_TOKEN, or PUBLIC_MEDIA_BASE_URL in .env / environment.", file=sys.stderr)
        print("Copy .env.example -> .env and fill your official Meta Graph API credentials first.", file=sys.stderr)
        sys.exit(1)

    state = load_state(state_path)
    state.setdefault("pending", {})
    if args.reserved and not args.post_id:
        parser.error("--reserved requires --post-id")
    if args.reserved and args.post_id not in state["pending"]:
        parser.error("The requested post has no pending reservation")
    if state["pending"] and not args.reserved and not args.dry_run:
        raise RuntimeError(f"A previous publication is pending; check Instagram and reconcile {state_path.name} before retrying.")
    now_est = datetime.now(EST)
    published_count = 0

    with open(args.schedule, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        pid = row["post_id"].strip()
        if pid in state["published"]:
            continue
        if args.reserved and pid not in state["pending"]:
            continue

        sched_dt = datetime.strptime(
            f"{row['publish_date_est'].strip()} {row['publish_time_est'].strip()}",
            "%Y-%m-%d %H:%M",
        ).replace(tzinfo=EST)

        if args.post_id:
            if pid != args.post_id:
                continue
        else:
            if sched_dt > now_est or now_est - sched_dt > timedelta(hours=2):
                continue

        fmt = row["format"].strip().lower()
        rel_files = [p.strip() for p in row["media_files"].split(";") if p.strip()]
        local_paths = [VISUALS_DIR / rel for rel in rel_files]
        missing = [str(p) for p in local_paths if not p.exists()]
        if missing:
            print(f"[{pid}] SKIP — missing local media files: {missing}", file=sys.stderr)
            continue

        public_urls = [build_public_url(media_base_url, rel) for rel in rel_files]
        caption = row["caption"].strip()
        hashtags = row.get("first_comment_hashtags", "").strip()

        if args.reserve:
            state["pending"][pid] = {"reserved_at": now_est.isoformat()}
            save_state(state, state_path)
            print(f"RESERVED_POST_ID={pid}")
            return

        if args.dry_run:
            print(f"[DRY-RUN] Ready to publish {pid} ({fmt.upper()}) scheduled {sched_dt.isoformat()}")
            print(f"  Media URLs ({len(public_urls)}): {public_urls[0]}" + (" ..." if len(public_urls) > 1 else ""))
            print(f"  Caption: {caption}")
            print(f"  First-comment hashtags: {hashtags}\n")
            published_count += 1
        else:
            print(f"[{pid}] Publishing {fmt.upper()} to Instagram Graph API...")
            if fmt == "carousel":
                media_id = publish_carousel(api_base, ig_user_id, token, public_urls, caption)
            elif fmt == "reel":
                media_id = publish_reel(api_base, ig_user_id, token, public_urls[0], caption)
            else:
                raise ValueError(f"Unsupported format: {fmt}")

            state["published"][pid] = {
                "ig_media_id": media_id,
                "published_at_est": now_est.isoformat(),
                "format": fmt,
            }
            state["pending"].pop(pid, None)
            save_state(state, state_path)
            if hashtags:
                try:
                    post_first_comment(api_base, media_id, token, hashtags)
                except Exception as exc:
                    print(f"[{pid}] Published, but first comment failed: {exc}", file=sys.stderr)
            print(f"[{pid}] Published successfully! IG Media ID: {media_id}")
            published_count += 1

        if not args.post_id and published_count >= args.max_per_run:
            break

    if published_count == 0:
        print(f"No unpublished posts due at {now_est.strftime('%Y-%m-%d %H:%M EST')}.")


if __name__ == "__main__":
    main()
