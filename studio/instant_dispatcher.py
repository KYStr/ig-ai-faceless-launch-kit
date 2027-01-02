#!/usr/bin/env python3
"""
AgentKystr Studio — On-Demand Instant Publisher & Transfer Dispatcher
Triggered directly from the live Content Factory Console (`manual_publish_dispatch.yml`):
  - Publishes either the NEXT item in sorted order (`item_id="NEXT"`) OR a specifically chosen `item_id`!
  - For real-time News pipelines (`ag_news_ppt`, `ag_news_reels`):
      * If stock exists in buffer (`news_buffer_ppt` / `news_buffer_reels` / `pending_news_reel`) -> publishes it immediately!
      * If stock is 0 -> fetches the #1 freshest real-source AI news story, renders it on the spot, and publishes it immediately!
  - Moves the published item cleanly from In-Vault -> Published Archive and rebuilds `monitor/snapshot.json`.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

import vault_autopublisher as va
import build_monitor_snapshot as bms

REPO = os.environ.get("GITHUB_REPOSITORY", "KYStr/ig-ai-faceless-launch-kit")
EST = ZoneInfo("America/New_York")
MULTI_STATE_FILE = BASE_DIR / "studio" / "multi_channel_publish_state.json"


def _load_multi_state() -> dict:
    if MULTI_STATE_FILE.exists():
        return json.loads(MULTI_STATE_FILE.read_text(encoding="utf-8"))
    return {"schema_version": "1.0", "channels": {}, "history": []}


def _save_multi_state(st: dict) -> None:
    MULTI_STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _publish_specific_or_next_vault_reel(state: dict, prefix: str, state_key: str, item_id: str, dry_run: bool) -> dict:
    assets = va.list_release_assets("vault-rendered-mp4s")
    asset_map = {a["name"]: a for a in assets}
    mp4s = sorted(n for n in asset_map if n.startswith(prefix) and n.endswith(".mp4"))
    published = set(state.get(state_key, []))

    if item_id and item_id.upper() != "NEXT":
        target_name = item_id if item_id.endswith(".mp4") else f"{item_id}.mp4"
        if target_name not in asset_map:
            # Fuzzy prefix match (e.g., GQ_014 -> GQ_014_duplicates.mp4)
            matches = [n for n in mp4s if n.startswith(item_id)]
            if not matches:
                raise RuntimeError(f"Requested Reel `{item_id}` not found in vault-rendered-mp4s.")
            target_name = matches[0]
        pick = target_name
    else:
        pick = next((n for n in mp4s if n not in published), None)
        if not pick:
            raise RuntimeError(f"No unpublished `{prefix}` Reels remaining in vault.")

    stem = pick[:-4]
    cap_name = f"{stem}_caption.txt"
    video_url = f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{pick}"
    caption = "Daily AI & browser leverage — save this tool and follow @agentkystr.\n\n#AITools #Productivity #Automation"
    if cap_name in asset_map:
        cap_url = f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{cap_name}"
        caption = urllib.request.urlopen(cap_url, timeout=20).read().decode("utf-8").strip()

    print(f"[INSTANT PUBLISH] {prefix} Reel -> {pick}", flush=True)
    mid = va.publish_reel_url(video_url, caption, dry_run=dry_run)
    if not dry_run:
        if pick not in published:
            state.setdefault(state_key, []).append(pick)
        state.setdefault("history", []).append({
            "slot": f"instant:{state_key}",
            "item": pick,
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        va.save_state(state)
    return {"published": pick, "ig_media_id": mid}


def _publish_specific_or_next_carousel(state: dict, item_id: str, dry_run: bool) -> dict:
    raw_base = f"https://raw.githubusercontent.com/{REPO}/carousels-vault-50"
    manifest = json.loads(urllib.request.urlopen(f"{raw_base}/manifest.json", timeout=20).read().decode("utf-8"))
    published = set(state.get("published_carousels", []))

    if item_id and item_id.upper() != "NEXT":
        pick = next((m for m in manifest if m["id"] == item_id or m.get("folder", "").startswith(item_id)), None)
        if not pick:
            raise RuntimeError(f"Requested Carousel `{item_id}` not found in carousels-vault-50.")
    else:
        pick = next((m for m in manifest if m["id"] not in published), None)
        if not pick:
            raise RuntimeError("No unpublished PPT carousels remaining.")

    folder = pick["folder"]
    image_urls = [f"{raw_base}/{folder}/{s}" for s in pick["slides"]]
    caption = urllib.request.urlopen(f"{raw_base}/{folder}/{pick['caption_file']}", timeout=20).read().decode("utf-8").strip()

    print(f"[INSTANT PUBLISH] PPT Carousel -> {folder}", flush=True)
    mid = va.publish_carousel_urls(image_urls, caption, dry_run=dry_run)
    if not dry_run:
        if pick["id"] not in published:
            state.setdefault("published_carousels", []).append(pick["id"])
        state.setdefault("history", []).append({
            "slot": "instant:ppt-carousel",
            "item": folder,
            "ig_media_id": mid,
            "published_at_est": datetime.now(EST).isoformat(),
        })
        va.save_state(state)
    return {"published": folder, "ig_media_id": mid}


def _publish_or_create_news(state: dict, pipeline_id: str, item_id: str, dry_run: bool) -> dict:
    """
    If news stock exists in buffer -> publish immediately!
    If stock == 0 -> fetch #1 freshest real-source AI news story, build it on the spot, and publish immediately!
    """
    if pipeline_id == "ag_news_reels":
        # 1. Check existing news reel buffer (`pending_news_reel` or `news_buffer_reels`)
        buf = state.get("news_buffer_reels", [])
        if state.get("pending_news_reel"):
            print("[INSTANT NEWS REEL] Found ready pending_news_reel in buffer -> publishing immediately!", flush=True)
            va.run_news_reel_slot(state, dry_run=dry_run)
            return {"mode": "from_stock", "pipeline": pipeline_id}
        if buf:
            idx = 0
            if item_id and item_id.upper() != "NEXT":
                idx = next((i for i, x in enumerate(buf) if x.get("prefix") == item_id), 0)
            chosen = buf.pop(idx)
            if not chosen.get("video_url") and chosen.get("mp4_asset"):
                chosen["video_url"] = f"https://github.com/{REPO}/releases/download/{va.NEWS_RELEASE}/{chosen['mp4_asset']}"
            if not chosen.get("caption") and chosen.get("caption_asset"):
                cap_url = f"https://github.com/{REPO}/releases/download/{va.NEWS_RELEASE}/{chosen['caption_asset']}"
                try:
                    chosen["caption"] = urllib.request.urlopen(cap_url, timeout=20).read().decode("utf-8").strip()
                except Exception:
                    chosen["caption"] = f"{chosen.get('title', 'Breaking AI News')}\n\nFollow @agentkystr for daily AI intel.\n\n#AINews #AITools #Automation"
            state["pending_news_reel"] = chosen
            state["news_buffer_reels"] = buf
            va.save_state(state)
            print(f"[INSTANT NEWS REEL] Popped buffered news reel `{chosen.get('title')}` -> publishing now!", flush=True)
            va.run_news_reel_slot(state, dry_run=dry_run)
            return {"mode": "from_buffer", "published": chosen.get("title")}

        # 2. Stock is 0 -> generate fresh real-source news Reel NOW & publish immediately!
        print("[INSTANT NEWS REEL] Buffer empty (0/10) -> fetching & rendering fresh AI news Reel on the spot!", flush=True)
        from media_fetcher import fetch_trending_ai_topics
        from news_producer import produce_news_pair
        topics = fetch_trending_ai_topics(va.NEWS_HISTORY_FILE, limit=5)
        if not topics:
            raise RuntimeError("No fresh trending AI news found.")
        pick = topics[0]
        slug = re.sub(r"[^a-z0-9]+", "-", pick["title"].lower()).strip("-")[:28] or "ai-news"
        prefix = f"news_{datetime.now(EST).strftime('%Y%m%d_%H%M')}_{slug}"
        res = produce_news_pair(pick["title"], pick["url"], prefix, make_reel=True)
        mp4_path = Path(res["reel_mp4"])
        rcap_path = Path(res["reel_caption"])
        up_mp4 = mp4_path.parent / f"{prefix}_reel.mp4"
        up_cap = rcap_path.parent / f"{prefix}_reel_caption.txt"
        mp4_path.rename(up_mp4)
        rcap_path.rename(up_cap)
        va.ensure_release(va.NEWS_RELEASE, "Daily Real-Source AI News Assets")
        va.upload_release_files(va.NEWS_RELEASE, [up_mp4, up_cap])
        video_url = f"https://github.com/{REPO}/releases/download/{va.NEWS_RELEASE}/{up_mp4.name}"
        caption = up_cap.read_text(encoding="utf-8").strip()
        mid = va.publish_reel_url(video_url, caption, dry_run=dry_run)
        if not dry_run:
            state.setdefault("published_news", []).append(f"{prefix}_reel")
            state.setdefault("history", []).append({
                "slot": "instant:news-reel",
                "item": pick["title"],
                "ig_media_id": mid,
                "published_at_est": datetime.now(EST).isoformat(),
            })
            va.save_state(state)
        return {"mode": "created_and_published", "published": pick["title"], "ig_media_id": mid}

    else:  # ag_news_ppt
        buf = state.get("news_buffer_ppt", [])
        if buf:
            idx = 0
            if item_id and item_id.upper() != "NEXT":
                idx = next((i for i, x in enumerate(buf) if x.get("prefix") == item_id), 0)
            chosen = buf.pop(idx)
            print(f"[INSTANT NEWS PPT] Popped buffered news carousel `{chosen.get('title')}` -> publishing now!", flush=True)
            mid = va.publish_carousel_urls(chosen["image_urls"], chosen["caption"], dry_run=dry_run)
            if not dry_run:
                state["news_buffer_ppt"] = buf
                state.setdefault("published_news", []).append(f"{chosen['prefix']}_carousel")
                state.setdefault("history", []).append({
                    "slot": "instant:news-carousel",
                    "item": chosen["title"],
                    "ig_media_id": mid,
                    "published_at_est": datetime.now(EST).isoformat(),
                })
                va.save_state(state)
            return {"mode": "from_buffer", "published": chosen["title"], "ig_media_id": mid}

        # Stock is 0 -> generate fresh real-source news Carousel NOW & publish immediately (and buffer the matching Reel for Slot 5 / next fire!)
        print("[INSTANT NEWS PPT] Buffer empty (0/10) -> fetching & building fresh AI news Carousel right now!", flush=True)
        va.run_news_prep_and_carousel(state, dry_run=dry_run)
        return {"mode": "created_and_published", "pipeline": pipeline_id}


def _publish_or_mark_other_channel(channel_id: str, pipeline_id: str, item_id: str, mode: str, dry_run: bool) -> dict:
    """
    Handles Channels #2 (@capitalmemo), #3 (@biomechlab), #4 (@securepatterns):
      - If channel IG credentials exist in env AND mode == 'publish', publishes live to Instagram!
      - Otherwise (or when mode == 'mark_published'), cleanly transfers the item from In-Vault -> Published in `multi_channel_publish_state.json`.
    """
    snap = bms.build_snapshot()
    ch = next((c for c in snap["channels"] if c["id"] == channel_id), None)
    if not ch:
        raise RuntimeError(f"Unknown channel: {channel_id}")
    pl = next((p for p in ch["pipelines"] if p["id"] == pipeline_id), None)
    if not pl:
        raise RuntimeError(f"Unknown pipeline: {pipeline_id}")

    if item_id and item_id.upper() != "NEXT":
        chosen = next((x for x in pl["in_vault"] if x["id"] == item_id), None)
        if not chosen:
            raise RuntimeError(f"Item `{item_id}` not found in vault for {pipeline_id}.")
    else:
        if not pl["in_vault"]:
            raise RuntimeError(f"No items in vault for {pipeline_id}.")
        chosen = pl["in_vault"][0]

    # Check for dedicated channel IG API credentials
    env_suffix = {"02_capitalmemo": "CAPITALMEMO", "03_biomechlab": "BIOMECHLAB", "04_securepatterns": "SECUREPATTERNS"}.get(channel_id, "")
    ch_ig_uid = os.environ.get(f"IG_USER_ID_{env_suffix}", "").strip()
    ch_ig_tok = os.environ.get(f"IG_ACCESS_TOKEN_{env_suffix}", "").strip()

    mid = "manual_transfer"
    if mode == "publish" and ch_ig_uid and ch_ig_tok and chosen.get("url", "").endswith(".mp4"):
        # Temporarily bind channel IG tokens for live Graph API publish!
        os.environ["IG_USER_ID"] = ch_ig_uid
        os.environ["IG_ACCESS_TOKEN"] = ch_ig_tok
        cap_url = chosen["url"].replace(".mp4", "_caption.txt")
        try:
            caption = urllib.request.urlopen(cap_url, timeout=20).read().decode("utf-8").strip()
        except Exception:
            caption = f"{chosen['title']}\n\nFollow {ch['handle']}."
        mid = va.publish_reel_url(chosen["url"], caption, dry_run=dry_run)
        print(f"[LIVE CHANNEL PUBLISH] {ch['handle']} -> {chosen['id']} (IG Media ID: {mid})", flush=True)
    else:
        print(f"[VAULT -> PUBLISHED TRANSFER] {ch['handle']} · {pipeline_id} -> {chosen['id']} (mode={mode})", flush=True)

    if not dry_run:
        mst = _load_multi_state()
        ch_dict = mst.setdefault("channels", {}).setdefault(channel_id, {})
        pl_list = ch_dict.setdefault(pipeline_id, [])
        if chosen["id"] not in pl_list:
            pl_list.append(chosen["id"])
        mst.setdefault("history", []).append({
            "channel": ch["handle"],
            "slot": f"console:{pipeline_id}",
            "item": f"{chosen['id']} — {chosen['title'][:60]}",
            "ig_media_id": mid,
            "published_at": datetime.now(EST).isoformat(),
        })
        _save_multi_state(mst)

    return {"channel": ch["handle"], "pipeline": pipeline_id, "published": chosen["id"], "ig_media_id": mid}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True)
    ap.add_argument("--pipeline", required=True)
    ap.add_argument("--item-id", default="NEXT")
    ap.add_argument("--mode", choices=["publish", "mark_published"], default="publish")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    state = va.load_state()
    if args.channel == "01_agentkystr":
        if args.pipeline == "ag_gq_reels":
            res = _publish_specific_or_next_vault_reel(state, "GQ_", "published_gq", args.item_id, args.dry_run)
        elif args.pipeline == "ag_ai_reels":
            res = _publish_specific_or_next_vault_reel(state, "AI_", "published_ai", args.item_id, args.dry_run)
        elif args.pipeline == "ag_ppt":
            res = _publish_specific_or_next_carousel(state, args.item_id, args.dry_run)
        elif args.pipeline in ("ag_news_ppt", "ag_news_reels"):
            res = _publish_or_create_news(state, args.pipeline, args.item_id, args.dry_run)
        else:
            raise RuntimeError(f"Unknown @agentkystr pipeline: {args.pipeline}")
    else:
        res = _publish_or_mark_other_channel(args.channel, args.pipeline, args.item_id, args.mode, args.dry_run)

    bms.build_snapshot()
    print("[INSTANT DISPATCH DONE]", json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
