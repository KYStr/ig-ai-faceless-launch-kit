#!/usr/bin/env python3
"""
Builds `monitor/snapshot.json` — the single real-time inventory & production snapshot
powering `https://kystr.github.io/ig-ai-faceless-launch-kit/monitor/`.

Reads live GitHub Releases (`vault-rendered-mp4s`, `vault-render-queue`, `astra-rendered-mp4s`,
`astra-render-queue`, `astra-stockpile-v1`), live publish states (`vault_publish_state.json`,
`multi_channel_publish_state.json`, `published_state.json`), `carousels-vault-50/manifest.json`,
`batch_topics_160.json`, `batch_astra_state.json`, `drive_folder_map.json`, and recent GitHub Actions runs.
"""

import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "KYStr/ig-ai-faceless-launch-kit")
OUT_FILE = BASE_DIR / "monitor" / "snapshot.json"


def _read_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def _gh_release_assets(tag: str) -> list[dict]:
    try:
        out = subprocess.check_output(
            ["gh", "release", "view", tag, "--repo", REPO, "--json", "assets"],
            text=True, stderr=subprocess.DEVNULL,
        )
        return json.loads(out).get("assets", [])
    except Exception:
        return []


def _gh_recent_runs() -> list[dict]:
    try:
        out = subprocess.check_output(
            [
                "gh", "run", "list", "--repo", REPO, "--limit", "25",
                "--json", "databaseId,workflowName,status,conclusion,createdAt,updatedAt,url,event",
            ],
            text=True, stderr=subprocess.DEVNULL,
        )
        runs = json.loads(out)
        return [r for r in runs if r.get("workflowName") != "pages-build-deployment"][:12]
    except Exception:
        return []


def _fetch_carousels_manifest() -> list[dict]:
    url = f"https://raw.githubusercontent.com/{REPO}/carousels-vault-50/manifest.json"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return []


def _drive_url(folder_id: str | None) -> str:
    return f"https://drive.google.com/drive/folders/{folder_id}" if folder_id else ""


def build_snapshot() -> dict:
    pub_ai = _read_json(BASE_DIR / "studio" / "vault_publish_state.json", {})
    pub_multi = _read_json(BASE_DIR / "studio" / "multi_channel_publish_state.json", {"channels": {}, "history": []})
    pub_legacy = _read_json(BASE_DIR / "published_state.json", {"published": {}})
    astra_state = _read_json(BASE_DIR / "studio" / "batch_astra_state.json", {})
    waterlines_cfg = _read_json(BASE_DIR / "studio" / "waterlines_config.json", {"auto_replenish_enabled": True, "pipelines": {}})
    keeper_report = _read_json(BASE_DIR / "studio" / "waterline_keeper_report.json", {})
    topics_160 = _read_json(BASE_DIR / "studio" / "batch_topics_160.json", {"items": []}).get("items", [])
    fmap = _read_json(BASE_DIR / "studio" / "drive_folder_map.json", {})

    topic_map = {it["id"]: it["topic"] for it in topics_160}

    # Live release assets
    vault_mp4_assets = [a["name"] for a in _gh_release_assets("vault-rendered-mp4s") if a["name"].endswith(".mp4")]
    astra_mp4_assets = [a["name"] for a in _gh_release_assets("astra-rendered-mp4s") if a["name"].endswith(".mp4")]
    astra_q_assets = [a["name"] for a in _gh_release_assets("astra-render-queue") if a["name"].endswith(".zip")]
    carousels_50 = _fetch_carousels_manifest()

    # Channel #1 published sets
    pub_gq_set = set(pub_ai.get("published_gq", []))
    pub_ai_set = set(pub_ai.get("published_ai", []))
    pub_car_set = set(pub_ai.get("published_carousels", []))
    pub_news_list = pub_ai.get("published_news", [])
    pending_news_reel = pub_ai.get("pending_news_reel")

    gq_mp4s = sorted(n for n in vault_mp4_assets if n.startswith("GQ_"))
    ai_mp4s = sorted(n for n in vault_mp4_assets if n.startswith("AI_"))

    # Channel #2/#3/#4 published sets
    ch_pub = pub_multi.get("channels", {})
    pub_fin_ppt = set(ch_pub.get("02_capitalmemo", {}).get("fin_ppt", []))
    pub_fin_reels = set(ch_pub.get("02_capitalmemo", {}).get("fin_reels", []))
    pub_hlt_ppt = set(ch_pub.get("03_biomechlab", {}).get("hlt_ppt", []))
    pub_hlt_bio = set(ch_pub.get("03_biomechlab", {}).get("hlt_biomech", []))
    pub_rel_ppt = set(ch_pub.get("04_securepatterns", {}).get("rel_ppt", []))
    pub_rel_adv = set(ch_pub.get("04_securepatterns", {}).get("rel_advice", []))
    pub_rel_sty = set(ch_pub.get("04_securepatterns", {}).get("rel_story", []))

    # Build item lists for every pipeline
    def _split_reel_items(prefix: str, mp4_list: list[str], q_zips: list[str], pub_set: set[str], rel_tag: str, extra_sample: dict | None = None):
        mp4_stems = {n[:-4] for n in mp4_list if n.startswith(prefix)}
        q_stems = {n[:-4] for n in q_zips if n.startswith(prefix)}
        all_stems = sorted(mp4_stems | q_stems)
        in_vault, published, queued = [], [], []
        if extra_sample:
            if extra_sample["id"] in pub_set:
                published.append(extra_sample)
            else:
                in_vault.append(extra_sample)
        for st in all_stems:
            fname = f"{st}.mp4"
            rec = {
                "id": st,
                "title": topic_map.get(st, st.replace("_", " ")),
                "status": "mp4_ready" if st in mp4_stems else "queued_render",
                "url": f"https://github.com/{REPO}/releases/download/{rel_tag}/{fname}" if st in mp4_stems else "",
            }
            if st in pub_set or fname in pub_set:
                rec["status"] = "published"
                published.append(rec)
            elif st in mp4_stems:
                in_vault.append(rec)
            else:
                queued.append(rec)
        return in_vault, published, queued

    # Channel #1 items
    gq_vault = [{"id": n[:-4], "title": n[:-4].replace("_", " "), "status": "mp4_ready", "url": f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{n}"} for n in gq_mp4s if n not in pub_gq_set]
    gq_pub = [{"id": n[:-4], "title": n[:-4].replace("_", " "), "status": "published", "url": f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{n}"} for n in sorted(pub_gq_set)]

    ai_vault = [{"id": n[:-4], "title": n[:-4].replace("_", " "), "status": "mp4_ready", "url": f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{n}"} for n in ai_mp4s if n not in pub_ai_set]
    ai_pub = [{"id": n[:-4], "title": n[:-4].replace("_", " "), "status": "published", "url": f"https://github.com/{REPO}/releases/download/vault-rendered-mp4s/{n}"} for n in sorted(pub_ai_set)]

    car_vault = [{"id": c["id"], "title": c.get("folder", c["id"]).replace("_", " "), "status": "ppt_ready", "url": f"https://github.com/{REPO}/tree/carousels-vault-50/{c.get('folder','')}"} for c in carousels_50 if c["id"] not in pub_car_set]
    car_pub = [{"id": c["id"], "title": c.get("folder", c["id"]).replace("_", " "), "status": "published", "url": f"https://github.com/{REPO}/tree/carousels-vault-50/{c.get('folder','')}"} for c in carousels_50 if c["id"] in pub_car_set]

    news_car_pub = [{"id": n, "title": n.replace("_carousel", "").replace("_", " "), "status": "published", "url": ""} for n in pub_news_list if n.endswith("_carousel")]
    news_car_vault = [
        {"id": x.get("prefix", f"news_ppt_{i}"), "title": x.get("title", "Fresh News Carousel"), "status": "ppt_ready", "url": (x.get("image_urls") or [""])[0]}
        for i, x in enumerate(pub_ai.get("news_buffer_ppt", []))
    ]
    news_reel_pub = [{"id": n, "title": n.replace("_reel", "").replace("_", " "), "status": "published", "url": ""} for n in pub_news_list if n.endswith("_reel")]
    news_reel_vault = []
    if pending_news_reel:
        news_reel_vault.append({"id": str(pending_news_reel.get("prefix", "pending_news")), "title": str(pending_news_reel.get("title", "Pending News Reel")), "status": "mp4_ready", "url": ""})
    for x in pub_ai.get("news_buffer_reels", []):
        news_reel_vault.append({"id": x.get("prefix", "news_reel_buf"), "title": x.get("title", "Fresh News Reel"), "status": "mp4_ready", "url": f"https://github.com/{REPO}/releases/download/daily-news-assets/{x.get('mp4_asset','')}"})

    # PPT helper for Channels #2/#3/#4
    ppts_done_set = set(astra_state.get("ppts_done_ids", []))
    def _split_ppt_items(prefix: str, pub_set: set[str], zip_name: str, extra_sample: dict | None = None):
        ids = sorted(i for i in ppts_done_set if i.startswith(prefix))
        in_vault, published = [], []
        if extra_sample:
            (published if extra_sample["id"] in pub_set else in_vault).append(extra_sample)
        for pid in ids:
            rec = {
                "id": pid,
                "title": topic_map.get(pid, pid),
                "status": "published" if pid in pub_set else "ppt_ready",
                "url": f"https://github.com/{REPO}/releases/download/astra-stockpile-v1/{zip_name}",
            }
            (published if pid in pub_set else in_vault).append(rec)
        return in_vault, published

    fin_ppt_vault, fin_ppt_pub = _split_ppt_items(
        "FIN_PPT_", pub_fin_ppt, "FIN_PPT_20_capitalmemo.zip",
        {"id": "MEMO_001_V3", "title": "Your $10K is sitting in checking — 4-step order (V3 Approved Sample)", "status": "ppt_ready", "url": _drive_url(fmap.get("02_capitalmemo", {}).get("line1_ppt_memos"))},
    )
    hlt_ppt_vault, hlt_ppt_pub = _split_ppt_items(
        "HLT_PPT_", pub_hlt_ppt, "HLT_PPT_20_biomechlab.zip",
        {"id": "HLT_PPT_SAMPLE", "title": "Why Your Lateral Raises Hit Traps Instead of Side Delts (Sample)", "status": "ppt_ready", "url": _drive_url(fmap.get("03_biomechlab", {}).get("line1_anatomy_ppt"))},
    )
    rel_ppt_vault, rel_ppt_pub = _split_ppt_items(
        "REL_PPT_", pub_rel_ppt, "REL_PPT_20_securepatterns.zip",
        {"id": "REL_PPT_SAMPLE", "title": "The Anxious-Avoidant Texting Loop (Sample)", "status": "ppt_ready", "url": _drive_url(fmap.get("04_securepatterns", {}).get("line1_psych_ppt"))},
    )

    hlt_bio_vault, hlt_bio_pub, hlt_bio_q = _split_reel_items(
        "HLT_BIO_", astra_mp4_assets, astra_q_assets, pub_hlt_bio, "astra-rendered-mp4s",
        {"id": "HLT_001_PILOT", "title": "Incline Dumbbell Press 30° Biomechanics Fix (Pilot · 97/100)", "status": "mp4_ready", "url": "https://drive.google.com/file/d/1ARN_EMrB9gFBqaX_lNlIO6CQHMcYYQDA/view"},
    )
    rel_adv_vault, rel_adv_pub, rel_adv_q = _split_reel_items(
        "REL_ADV_", astra_mp4_assets, astra_q_assets, pub_rel_adv, "astra-rendered-mp4s",
        {"id": "REL_001_V2_PILOT", "title": "The Anxious-Avoidant Repair Dialogue (V2 Approved Pilot)", "status": "mp4_ready", "url": "https://drive.google.com/file/d/1dBOZnXmGR1KpdgLtiaQWE46TfM-JbHYy/view"},
    )
    rel_sty_vault, rel_sty_pub, rel_sty_q = _split_reel_items(
        "REL_STY_", astra_mp4_assets, astra_q_assets, pub_rel_sty, "astra-rendered-mp4s",
        {"id": "REL_STORY_001_PILOT", "title": "The Night She Stopped Explaining (Pilot · 96/100)", "status": "mp4_ready", "url": "https://drive.google.com/file/d/1rPidv5RcIIClWThtZ01Ex-GPE8BnXvse/view"},
    )

    channels = [
        {
            "id": "01_agentkystr",
            "index": 1,
            "name": "AI 工具與即時新聞",
            "handle": "@agentkystr",
            "status": "auto_live",
            "status_label": "每日 5 篇自動發布中",
            "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("folder_id")),
            "pipelines": [
                {
                    "id": "ag_gq_reels",
                    "name": "產線 1 · GlossQuote 工具 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 1.0,
                    "schedule": "每日 09:11 EST (Slot 1)",
                    "voice": "Fish Ethan (536d3a5e) · 1.12x",
                    "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("line1_glossquote_reels")),
                    "in_vault": gq_vault,
                    "published": gq_pub,
                    "queued": [],
                },
                {
                    "id": "ag_ai_reels",
                    "name": "產線 2 · AI 實戰工具 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 1.0,
                    "schedule": "每日 15:37 EST (Slot 3)",
                    "voice": "Fish Ethan (536d3a5e) · 1.12x",
                    "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("line2_ai_tools_reels")),
                    "in_vault": ai_vault,
                    "published": ai_pub,
                    "queued": [],
                },
                {
                    "id": "ag_ppt",
                    "name": "產線 3 · 知識型 PPT 圖文",
                    "format": "PPT 輪播",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 1.0,
                    "schedule": "每日 12:23 EST (Slot 2)",
                    "voice": "純圖文（無配音）",
                    "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("line3_ppt_carousels")),
                    "in_vault": car_vault,
                    "published": car_pub,
                    "queued": [],
                },
                {
                    "id": "ag_news_ppt",
                    "name": "產線 4 · 即時 AI 新聞 PPT",
                    "format": "PPT 輪播",
                    "stock_type": "fresh_cap10",
                    "capacity": 10,
                    "daily_rate": 1.0,
                    "schedule": "每日 17:41 EST 現抓現發 (Slot 4)",
                    "voice": "純圖文（含新聞原圖與出處）",
                    "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("line4_realtime_news")),
                    "in_vault": news_car_vault,
                    "published": news_car_pub,
                    "queued": [],
                },
                {
                    "id": "ag_news_reels",
                    "name": "產線 5 · 即時 AI 新聞 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "fresh_cap10",
                    "capacity": 10,
                    "daily_rate": 1.0,
                    "schedule": "每日 20:19 EST (Slot 5)",
                    "voice": "Fish Ethan (536d3a5e) · 1.12x",
                    "drive_url": _drive_url(fmap.get("01_agentkystr", {}).get("line4_realtime_news")),
                    "in_vault": news_reel_vault,
                    "published": news_reel_pub,
                    "queued": [],
                },
            ],
        },
        {
            "id": "02_capitalmemo",
            "index": 2,
            "name": "美國理財行動備忘錄",
            "handle": "@capitalmemo",
            "status": "stockpiled",
            "status_label": "首發庫存已屯妥 · 待接 IG 排程",
            "drive_url": _drive_url(fmap.get("02_capitalmemo", {}).get("folder_id")),
            "pipelines": [
                {
                    "id": "fin_ppt",
                    "name": "產線 1 · 私人銀行行動備忘錄 PPT",
                    "format": "7 頁 4:5 PPT",
                    "stock_type": "evergreen",
                    "capacity": 30,
                    "daily_rate": 0.43,
                    "schedule": "每週 3 篇（二/四/日 19:00 EST）",
                    "voice": "純圖文（2027 IRS Notice 2026-66 核對）",
                    "drive_url": _drive_url(fmap.get("02_capitalmemo", {}).get("line1_ppt_memos")),
                    "in_vault": fin_ppt_vault,
                    "published": fin_ppt_pub,
                    "queued": [],
                },
                {
                    "id": "fin_reels",
                    "name": "產線 2 · 精選理財短片 Reels（輔助）",
                    "format": "Reels 30fps",
                    "stock_type": "fresh_cap10",
                    "capacity": 10,
                    "daily_rate": 0.14,
                    "schedule": "每週 0–1 支（精選高收藏備忘錄拆片）",
                    "voice": "Fish 深沉顧問男聲 (b1b4f30b) · 1.00x",
                    "drive_url": _drive_url(fmap.get("02_capitalmemo", {}).get("line2_reels")),
                    "in_vault": [],
                    "published": [],
                    "queued": [],
                },
            ],
        },
        {
            "id": "03_biomechlab",
            "index": 3,
            "name": "健康健身動作解剖科學",
            "handle": "@biomechlab",
            "status": "stockpiled",
            "status_label": "首發 62 件已屯妥 · 97 分達標",
            "drive_url": _drive_url(fmap.get("03_biomechlab", {}).get("folder_id")),
            "pipelines": [
                {
                    "id": "hlt_ppt",
                    "name": "產線 1 · 解剖科學 PPT 圖文",
                    "format": "5 頁 4:5 PPT",
                    "stock_type": "evergreen",
                    "capacity": 30,
                    "daily_rate": 0.5,
                    "schedule": "隔日 1 篇（與 Reels 交錯）",
                    "voice": "純圖文（@pheasyque 無字解剖插畫）",
                    "drive_url": _drive_url(fmap.get("03_biomechlab", {}).get("line1_anatomy_ppt")),
                    "in_vault": hlt_ppt_vault,
                    "published": hlt_ppt_pub,
                    "queued": [],
                },
                {
                    "id": "hlt_biomech",
                    "name": "產線 2 · 動作解剖科學 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 1.0,
                    "schedule": "每日 1 支（美東晚間健身高峰）",
                    "voice": "Fish justyap (a66157c8) · 1.00x",
                    "drive_url": _drive_url(fmap.get("03_biomechlab", {}).get("line2_reels")),
                    "in_vault": hlt_bio_vault,
                    "published": hlt_bio_pub,
                    "queued": hlt_bio_q,
                },
            ],
        },
        {
            "id": "04_securepatterns",
            "index": 4,
            "name": "情感關係與深夜說故事",
            "handle": "@securepatterns",
            "status": "stockpiled",
            "status_label": "首發 82 件已屯妥 · 96 分達標",
            "drive_url": _drive_url(fmap.get("04_securepatterns", {}).get("folder_id")),
            "pipelines": [
                {
                    "id": "rel_ppt",
                    "name": "產線 1 · 依附心理對話 PPT 圖文",
                    "format": "5 頁 4:5 PPT",
                    "stock_type": "evergreen",
                    "capacity": 30,
                    "daily_rate": 0.5,
                    "schedule": "隔日 1 篇（高收藏情侶互傳）",
                    "voice": "純圖文（暖米白 iMessage 改寫）",
                    "drive_url": _drive_url(fmap.get("04_securepatterns", {}).get("line1_psych_ppt")),
                    "in_vault": rel_ppt_vault,
                    "published": rel_ppt_pub,
                    "queued": [],
                },
                {
                    "id": "rel_advice",
                    "name": "產線 2 · 情感建議與對話修復 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 0.7,
                    "schedule": "每週 5 支（真實男女對戲＋修復句）",
                    "voice": "Fish Naomi (cbc3add1) + 男聲 (b1b4f30b)",
                    "drive_url": _drive_url(fmap.get("04_securepatterns", {}).get("line2_voiceover_reels")),
                    "in_vault": rel_adv_vault,
                    "published": rel_adv_pub,
                    "queued": rel_adv_q,
                },
                {
                    "id": "rel_story",
                    "name": "產線 3 · 深夜情感說故事 Reels",
                    "format": "Reels 30fps",
                    "stock_type": "evergreen",
                    "capacity": 50,
                    "daily_rate": 0.7,
                    "schedule": "每週 5 支（A24 純敘事＋停頓抑揚頓挫）",
                    "voice": "Fish Naomi (cbc3add1) + 男聲 (b1b4f30b)",
                    "drive_url": _drive_url(fmap.get("04_securepatterns", {}).get("line3_storytelling_reels")),
                    "in_vault": rel_sty_vault,
                    "published": rel_sty_pub,
                    "queued": rel_sty_q,
                },
            ],
        },
    ]

    # Combined published timeline (newest first)
    history = []
    for h in pub_ai.get("history", []):
        history.append({
            "channel": "@agentkystr",
            "slot": h.get("slot", ""),
            "item": h.get("item", ""),
            "ig_media_id": h.get("ig_media_id", ""),
            "published_at": h.get("published_at_est", ""),
        })
    for h in pub_multi.get("history", []):
        history.append(h)
    history.sort(key=lambda x: x.get("published_at", ""), reverse=True)

    # Attach live waterline settings onto every pipeline
    wl_map = waterlines_cfg.get("pipelines", {})
    for ch in channels:
        for p in ch["pipelines"]:
            pc = wl_map.get(p["id"], {})
            p["waterline"] = int(pc.get("waterline", p.get("capacity", 50)))
            p["max_cap"] = int(pc.get("max_cap", 10 if p["stock_type"] == "fresh_cap10" else 100))
            p["auto_replenish"] = bool(pc.get("auto_replenish", True))

    snapshot = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": REPO,
        "drive_root_url": _drive_url(fmap.get("root")),
        "waterlines_config": waterlines_cfg,
        "keeper_report": keeper_report,
        "astra_batch": {
            "stage": astra_state.get("stage", "idle"),
            "model": astra_state.get("model", "gpt-6.3-astra"),
            "phase1_cost_usd": float(astra_state.get("phase1_cost_usd", 0.0)),
            "phase2_cost_usd": float(astra_state.get("phase2_cost_usd", 0.0)),
            "total_llm_usd": round(float(astra_state.get("phase1_cost_usd", 0.0)) + float(astra_state.get("phase2_cost_usd", 0.0)), 2),
            "budget_usd": float(waterlines_cfg.get("monthly_budget_usd", 200.0)),
        },
        "legacy_published_count": len(pub_legacy.get("published", {})),
        "channels": channels,
        "publish_history": history[:40],
        "recent_runs": _gh_recent_runs(),
    }
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[Monitor Snapshot] Built -> {OUT_FILE} ({OUT_FILE.stat().st_size/1024:.1f} KB)", flush=True)
    return snapshot


if __name__ == "__main__":
    build_snapshot()
