#!/usr/bin/env python3
"""
AgentKystr — 3+2 Daily Auto-Publisher (5 Posts/Day Zero-Touch Engine)
Publishes directly via Official Meta Instagram Graph API:
  - Slot `gq-reel`                (09:00 EST): Next unpublished Line 1 GlossQuote Reel from `vault-rendered-mp4s`
  - Slot `ppt-carousel`           (12:00 EST): Next unpublished 5-slide PPT Carousel from `carousels-vault-50`
  - Slot `ai-reel`                (15:00 EST): Next unpublished Line 2 AI Tool Reel from `vault-rendered-mp4s`
  - Slot `news-prep-and-carousel` (17:45 EST): Auto-fetches today's #1 fresh AI news story with REAL press photo +
                                               publisher screenshot + mandatory `Source:` badge, builds BOTH
                                               News Carousel + Broadcast News Reel, uploads to `daily-news-media`,
                                               publishes the 5-slide News Carousel immediately, and queues the
                                               News Reel for the 20:00 EST slot!
  - Slot `news-reel`              (20:00 EST): Publishes today's pre-rendered Real-Source AI News Reel ON THE DOT!
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "studio"))

from ig_autopublisher import graph_request, wait_for_container

EST = ZoneInfo("America/New_York")
REPO = os.environ.get("GITHUB_REPOSITORY", "KYStr/ig-ai-faceless-launch-kit")
STATE_FILE = BASE_DIR / "studio" / "vault_publish_state.json"
NEWS_HISTORY_FILE = BASE_DIR / "studio" / "news_history.json"
NEWS_RELEASE = "daily-news-media"


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {
        "published_gq": [],
        "published_ai": [],
        "published_carousels": [],
        "published_news": [],
        "pending_news_reel": None,
        "history": [],
    }


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def ig_creds() -> tuple[str, str, str]:
    api_ver = os.environ.get("IG_GRAPH_API_VERSION", "v22.0")
    ig_user_id = os.environ["IG_USER_ID"].strip()
    token = os.environ["IG_ACCESS_TOKEN"].strip()
    return f"https://graph.facebook.com/{api_ver}", ig_user_id, token


def sanitize_ig_caption(caption: str) -> str:
    """
    Pre-publish Meta Cybersecurity / Anti-Malware safety filter.
    Instagram captions do not render clickable links, while raw `http(s)://` and `github.com/...`
    URLs frequently trigger Meta's automated Cybersecurity/Malware false-positive removals.
    Rewrites all raw URLs and bare repo/tool domains into clean plain-text source attributions.
    """
    from urllib.parse import urlparse

    if not caption:
        return ""

    text = caption

    # 1. Handle explicit `Source: github.com (https://github.com/owner/repo)` or `Source: github.com (owner/repo)`
    def _gh_source_repl(m: re.Match) -> str:
        owner = m.group(1)
        repo = m.group(2).rstrip(").,;:")
        return f"Source: GitHub — {owner}/{repo} (open-source)"

    text = re.sub(
        r"Source:\s*(?:https?://)?(?:www\.)?github\.com\s*\(\s*(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^\)]*\)",
        _gh_source_repl,
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"Source:\s*(?:https?://)?(?:www\.)?github\.com\s*\(\s*([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)\s*\)",
        _gh_source_repl,
        text,
        flags=re.IGNORECASE,
    )

    # 2. Handle any remaining raw `https://github.com/owner/repo...` (inside parens or standalone)
    def _gh_url_repl(m: re.Match) -> str:
        owner = m.group(1)
        repo = m.group(2).rstrip(").,;:")
        return f"GitHub ({owner}/{repo})"

    text = re.sub(
        r"\(\s*https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^\s\)]*\s*\)",
        lambda m: f"(GitHub: {m.group(1)}/{m.group(2).rstrip(').,;:')})",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^\s\)]*",
        _gh_url_repl,
        text,
        flags=re.IGNORECASE,
    )

    # 3. Handle GlossQuote tool URLs or bare subdomains (e.g. cart.glossquote.com)
    text = re.sub(
        r"(?:https?://)?[a-z0-9-]+\.glossquote\.com[^\s\)]*",
        "GlossQuote (link in bio)",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(?:https?://)?(?:www\.)?glossquote\.com[^\s\)]*",
        "GlossQuote (link in bio)",
        text,
        flags=re.IGNORECASE,
    )

    # 4. Handle any other `http(s)://...` URL -> clean plain-text publisher name (zero protocol/TLD path)
    KNOWN_PUBLISHERS = {
        "simonwillison.net": "Simon Willison's Weblog",
        "openintelligence.foundation": "Open Intelligence Foundation",
        "openai.com": "OpenAI",
        "anthropic.com": "Anthropic",
        "huggingface.co": "Hugging Face",
        "arxiv.org": "arXiv",
        "techcrunch.com": "TechCrunch",
        "theverge.com": "The Verge",
        "wired.com": "WIRED",
        "ollama.com": "Ollama",
        "github.com": "GitHub",
    }

    def _generic_url_repl(m: re.Match) -> str:
        raw_url = m.group(0).rstrip(".,;:)")
        try:
            host = (urlparse(raw_url).netloc or "").lower().removeprefix("www.")
        except Exception:
            host = ""
        if host in KNOWN_PUBLISHERS:
            return KNOWN_PUBLISHERS[host]
        if host:
            stem = host.rsplit(".", 1)[0] if "." in host else host
            return stem.replace("-", " ").replace(".", " ").title()
        return ""

    text = re.sub(r"https?://[^\s\)\]>]+", _generic_url_repl, text, flags=re.IGNORECASE)

    # 5. Clean any bare `github.com/owner/repo` or `github.com` leftovers
    text = re.sub(
        r"\b(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^\s\)]*",
        _gh_url_repl,
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\b(?:www\.)?github\.com\b", "GitHub", text, flags=re.IGNORECASE)

    # 6. Clean redundant artifacts (e.g., `GitHub (GitHub: ...)` or empty parens)
    text = re.sub(r"GitHub\s*\(GitHub:\s*([^\)]+)\)", r"GitHub — \1", text)
    text = re.sub(r"\(\s*\)", "", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def publish_reel_url(video_url: str, caption: str, dry_run: bool = False) -> str:
    safe_caption = sanitize_ig_caption(caption)
    if safe_caption != (caption or "").strip():
        print("  [CAPTION GUARD] Sanitized raw URL(s) from Reel caption before publish.", flush=True)
    print(f"  [IG REEL] video_url={video_url}", flush=True)
    if dry_run:
        print(f"  [DRY-RUN] Caption preview: {safe_caption[:160]}...", flush=True)
        return "DRY_RUN_REEL_ID"
    api_base, ig_user_id, token = ig_creds()
    created = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": safe_caption,
            "share_to_feed": "true",
            "access_token": token,
        },
    )
    cid = created["id"]
    print(f"  [IG REEL] Container {cid} created; waiting for Meta processing...", flush=True)
    wait_for_container(api_base, cid, token, timeout_sec=300)
    pub = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media_publish",
        {"creation_id": cid, "access_token": token},
    )
    mid = pub["id"]
    print(f"  [IG REEL] PUBLISHED LIVE -> media_id={mid}", flush=True)
    return mid


def publish_carousel_urls(image_urls: list[str], caption: str, dry_run: bool = False) -> str:
    safe_caption = sanitize_ig_caption(caption)
    if safe_caption != (caption or "").strip():
        print("  [CAPTION GUARD] Sanitized raw URL(s) from Carousel caption before publish.", flush=True)
    print(f"  [IG CAROUSEL] {len(image_urls)} slides: {image_urls[0]} ...", flush=True)
    if dry_run:
        print(f"  [DRY-RUN] Caption preview: {safe_caption[:160]}...", flush=True)
        return "DRY_RUN_CAROUSEL_ID"
    api_base, ig_user_id, token = ig_creds()
    child_ids: list[str] = []
    for url in image_urls:
        c = graph_request(
            "POST",
            f"{api_base}/{ig_user_id}/media",
            {
                "image_url": url,
                "is_carousel_item": "true",
                "access_token": token,
            },
        )
        wait_for_container(api_base, c["id"], token, timeout_sec=120)
        child_ids.append(c["id"])

    parent = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media",
        {
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": safe_caption,
            "access_token": token,
        },
    )
    wait_for_container(api_base, parent["id"], token, timeout_sec=180)
    pub = graph_request(
        "POST",
        f"{api_base}/{ig_user_id}/media_publish",
        {"creation_id": parent["id"], "access_token": token},
    )
    mid = pub["id"]
    print(f"  [IG CAROUSEL] PUBLISHED LIVE -> media_id={mid}", flush=True)
    return mid


def list_release_assets(tag: str) -> list[dict]:
    out = subprocess.check_output(
        ["gh", "release", "view", tag, "--repo", REPO, "--json", "assets"],
        text=True,
    )
    return json.loads(out).get("assets", [])


def ensure_release(tag: str, title: str, notes: str = "") -> None:
    """Create the GitHub Release `tag` if it does not already exist."""
    chk = subprocess.run(
        ["gh", "release", "view", tag, "--repo", REPO],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if chk.returncode != 0:
        subprocess.run(
            [
                "gh", "release", "create", tag, "--repo", REPO,
                "--title", title,
                "--notes", notes or f"Auto-managed release assets for {tag}.",
            ],
            check=True,
        )


def upload_release_files(tag: str, files: list[Path | str]) -> None:
    """Upload one or more files to GitHub Release `tag` with `--clobber`."""
    paths = [str(f) for f in files if f and Path(f).exists()]
    if not paths:
        return
    subprocess.run(
        ["gh", "release", "upload", tag, "--repo", REPO, "--clobber"] + paths,
        check=True,
    )


def run_vault_reel_slot(prefix: str, state_key: str, state: dict, dry_run: bool) -> None:
    assets = list_release_assets("vault-rendered-mp4s")
    asset_map = {a["name"]: a["url"] for a in assets}
    mp4s = sorted([name for name in asset_map if name.startswith(prefix) and name.endswith(".mp4")])
    published = set(state.get(state_key, []))

    pick = next((m for m in mp4s if m not in published), None)
    if not pick:
        print(f"No unpublished {prefix}* MP4s remaining in vault-rendered-mp4s.", flush=True)
        return

    stem = pick[:-4]
    cap_name = f"{stem}_caption.txt"
    video_url = f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{pick}"
    caption = f"Daily AI & browser leverage — save this tool and follow @agentkystr.\n\n#AITools #Productivity #Automation"
    if cap_name in asset_map:
        cap_url = f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{cap_name}"
        caption = urllib.request.urlopen(cap_url, timeout=20).read().decode("utf-8").strip()

    print(f"\n=== [SLOT {prefix} REEL] Publishing {pick} ===", flush=True)
    mid = publish_reel_url(video_url, caption, dry_run=dry_run)
    if not dry_run:
        state.setdefault(state_key, []).append(pick)
        state.setdefault("history", []).append({
            "slot": state_key,
            "item": pick,
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        save_state(state)


def run_ppt_carousel_slot(state: dict, dry_run: bool) -> None:
    raw_base = f"https://raw.githubusercontent.com/{REPO}/carousels-vault-50"
    manifest = json.loads(urllib.request.urlopen(f"{raw_base}/manifest.json", timeout=20).read().decode("utf-8"))
    published = set(state.get("published_carousels", []))

    pick = next((item for item in manifest if item["id"] not in published), None)
    if not pick:
        print("No unpublished PPT carousels remaining in carousels-vault-50.", flush=True)
        return

    folder = pick["folder"]
    image_urls = [f"{raw_base}/{folder}/{s}" for s in pick["slides"]]
    caption = urllib.request.urlopen(f"{raw_base}/{folder}/{pick['caption_file']}", timeout=20).read().decode("utf-8").strip()

    print(f"\n=== [SLOT PPT CAROUSEL] Publishing {folder} ===", flush=True)
    mid = publish_carousel_urls(image_urls, caption, dry_run=dry_run)
    if not dry_run:
        state.setdefault("published_carousels", []).append(pick["id"])
        state.setdefault("history", []).append({
            "slot": "ppt-carousel",
            "item": folder,
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        save_state(state)


def run_news_prep_and_carousel(state: dict, dry_run: bool) -> None:
    from media_fetcher import fetch_trending_ai_topics
    from news_producer import produce_news_pair

    topics = fetch_trending_ai_topics(NEWS_HISTORY_FILE, limit=5)
    if not topics:
        raise RuntimeError("No fresh trending AI news stories found today.")
    pick = topics[0]
    url = pick["url"]
    title = pick["title"]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:28] or "ai-news"
    ts_tag = datetime.now(EST).strftime("%Y%m%d")
    prefix = f"news_{ts_tag}_{slug}"

    print(f"\n=== [SLOT NEWS PREP + CAROUSEL] Story: {title} ({url}) ===", flush=True)
    res = produce_news_pair(title, url, slug, render_video=not dry_run)
    work_dir = Path(res["work_dir"])

    ensure_release(
        NEWS_RELEASE,
        "Daily Real-Source AI News Media",
        "Auto-generated daily AI news Carousels & broadcast Reels with real source photos.",
    )

    # Rename slides, mp4 & captions with unique date prefix before uploading to release
    slide_urls: list[str] = []
    upload_paths: list[Path] = []
    for idx, sp in enumerate(res["slides"], 1):
        dst = work_dir / f"{prefix}_slide_{idx}.jpg"
        Path(sp).rename(dst)
        upload_paths.append(dst)
        slide_urls.append(f"https://github.com/{REPO}/releases/download/{NEWS_RELEASE}/{dst.name}")

    car_caption = (work_dir / "carousel_caption.txt").read_text(encoding="utf-8").strip()
    reel_caption = (work_dir / "reel_caption.txt").read_text(encoding="utf-8").strip()

    car_cap_dst = work_dir / f"{prefix}_carousel_caption.txt"
    car_cap_dst.write_text(car_caption, encoding="utf-8")
    upload_paths.append(car_cap_dst)

    mp4_url = ""
    if res.get("mp4") and Path(res["mp4"]).exists():
        dst_mp4 = work_dir / f"{prefix}.mp4"
        Path(res["mp4"]).rename(dst_mp4)
        upload_paths.append(dst_mp4)
        mp4_url = f"https://github.com/{REPO}/releases/download/{NEWS_RELEASE}/{dst_mp4.name}"
        reel_cap_dst = work_dir / f"{prefix}_reel_caption.txt"
        reel_cap_dst.write_text(reel_caption, encoding="utf-8")
        upload_paths.append(reel_cap_dst)

    if not dry_run:
        upload_release_files(NEWS_RELEASE, upload_paths)

    # Publish 5-Slide News PPT Carousel NOW!
    mid = publish_carousel_urls(slide_urls, car_caption, dry_run=dry_run)

    # Save ready News Reel for the 20:00 EST slot + record URL in news_history.json
    if not dry_run:
        hist = {"used_urls": []}
        if NEWS_HISTORY_FILE.exists():
            hist = json.loads(NEWS_HISTORY_FILE.read_text(encoding="utf-8"))
        if url not in hist["used_urls"]:
            hist["used_urls"].append(url)
        NEWS_HISTORY_FILE.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")

        state["pending_news_reel"] = {
            "prefix": prefix,
            "title": title,
            "url": url,
            "video_url": mp4_url,
            "caption": reel_caption,
            "prepared_at_est": datetime.now(EST).isoformat(),
        }
        state.setdefault("published_news", []).append(f"{prefix}_carousel")
        state.setdefault("history", []).append({
            "slot": "news-carousel",
            "item": title,
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        save_state(state)
        print(f"  [NEWS REEL QUEUED] Ready for 20:00 EST slot -> {mp4_url}", flush=True)


def run_news_reel_slot(state: dict, dry_run: bool) -> None:
    pending = state.get("pending_news_reel")
    if not pending or not pending.get("video_url"):
        print("No pre-rendered pending_news_reel found; skipping.", flush=True)
        return

    print(f"\n=== [SLOT NEWS REEL] Publishing {pending['title']} ===", flush=True)
    mid = publish_reel_url(pending["video_url"], pending["caption"], dry_run=dry_run)
    if not dry_run:
        state.setdefault("published_news", []).append(f"{pending['prefix']}_reel")
        state.setdefault("history", []).append({
            "slot": "news-reel",
            "item": pending["title"],
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        state["pending_news_reel"] = None
        save_state(state)


def run_auto_slot(state: dict, dry_run: bool) -> None:
    """Delay-proof 5-slot rotation scheduler: NEVER deadlocks when GitHub Actions delays a cron past midnight EST."""
    now = datetime.now(EST)
    cycle_order = ["gq-reel", "ppt-carousel", "ai-reel", "news-prep-and-carousel", "news-reel"]

    # Check elapsed time since last publish (minimum 90-min spacing so delayed jobs never burst-spam)
    hist = state.get("history", [])
    if hist:
        try:
            last_ts = datetime.fromisoformat(hist[-1]["published_at_est"])
            elapsed_min = (now - last_ts).total_seconds() / 60.0
            if elapsed_min < 90:
                print(f"[AUTO {now.strftime('%Y-%m-%d %H:%M')} EST] Last post was {elapsed_min:.1f}m ago (<90m spacing). Skipping.", flush=True)
                return
        except Exception:
            pass

    next_idx = int(state.get("cycle_index", 0)) % len(cycle_order)
    due = cycle_order[next_idx]
    # If news-reel is up next but no pending_news_reel exists, run news-prep-and-carousel instead
    if due == "news-reel" and not state.get("pending_news_reel"):
        due = "news-prep-and-carousel"

    print(f"[AUTO {now.strftime('%Y-%m-%d %H:%M')} EST] Publishing next rotation slot -> {due} (idx={next_idx})", flush=True)
    if due == "gq-reel":
        run_vault_reel_slot("GQ_", "published_gq", state, dry_run)
    elif due == "ai-reel":
        run_vault_reel_slot("AI_", "published_ai", state, dry_run)
    elif due == "ppt-carousel":
        run_ppt_carousel_slot(state, dry_run)
    elif due == "news-prep-and-carousel":
        run_news_prep_and_carousel(state, dry_run)
    elif due == "news-reel":
        run_news_reel_slot(state, dry_run)

    if not dry_run:
        state["cycle_index"] = (cycle_order.index(due) + 1) % len(cycle_order)
        today = now.strftime("%Y-%m-%d")
        state.setdefault("daily_done", {}).setdefault(today, [])
        if due not in state["daily_done"][today]:
            state["daily_done"][today].append(due)
        save_state(state)


def main() -> None:
    ap = argparse.ArgumentParser(description="AgentKystr 3+2 Daily Auto-Publisher")
    ap.add_argument(
        "--slot",
        required=True,
        choices=["auto", "gq-reel", "ppt-carousel", "ai-reel", "news-prep-and-carousel", "news-reel"],
    )
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    state = load_state()
    if args.slot == "auto":
        run_auto_slot(state, args.dry_run)
    elif args.slot == "gq-reel":
        run_vault_reel_slot("GQ_", "published_gq", state, args.dry_run)
    elif args.slot == "ai-reel":
        run_vault_reel_slot("AI_", "published_ai", state, args.dry_run)
    elif args.slot == "ppt-carousel":
        run_ppt_carousel_slot(state, args.dry_run)
    elif args.slot == "news-prep-and-carousel":
        run_news_prep_and_carousel(state, args.dry_run)
    elif args.slot == "news-reel":
        run_news_reel_slot(state, args.dry_run)


if __name__ == "__main__":
    main()
