#!/usr/bin/env python3
"""
AgentKystr Studio — 5-Tier Unified Media Asset Manager (L1–L5)
Built for both 20s Instagram Reels (9:16) and multi-minute long-form explainers (16:9).

Media Tiers:
  L1: Playwright Live Browser Video Recording & Real Website Capture ($0, real-world)
  L2: Pexels Commercial-Free Stock Video B-Roll API ($0, requires PEXELS_API_KEY)
  L3: Official Page / GitHub README Media Extraction ($0, auto-credited)
  L4: LLM-Generated HTML Motion Graphics (`gpt-6.2-sol`, handled by compositor/factory)
  L5: AI-Generated Cinematic Footage Hook (Colab A100 Wan/LTX-Video or Veo/Kling API — optional flagship)
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

AI_KEYWORDS = [
    "ai", "llm", "gpt", "claude", "gemini", "agent", "model", "open-weight",
    "open source", "multimodal", "voice", "video", "coding", "mcp", "automation",
    "neural", "inference", "gpu", "benchmark", "workflow", "robotics",
]


def fetch_trending_ai_topics(history_file: Path, limit: int = 7) -> list[dict]:
    """Auto-discover fresh trending AI stories from Hacker News Official API (zero login wall)."""
    seen_urls: set[str] = set()
    if history_file.exists():
        try:
            seen_urls = set(json.loads(history_file.read_text(encoding="utf-8")).get("used_urls", []))
        except Exception:
            seen_urls = set()

    top_ids = json.loads(
        urllib.request.urlopen("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=15).read()
    )[:60]

    candidates: list[dict] = []
    for sid in top_ids:
        try:
            item = json.loads(
                urllib.request.urlopen(f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=10).read()
            )
        except Exception:
            continue
        url = (item.get("url") or "").strip()
        title = (item.get("title") or "").strip()
        score = int(item.get("score") or 0)
        if not url or url in seen_urls or score < 80:
            continue
        tl = title.lower()
        if any(k in tl for k in AI_KEYWORDS):
            candidates.append({
                "id": sid,
                "score": score,
                "title": title,
                "url": url,
                "domain": urllib.parse.urlparse(url).netloc.replace("www.", ""),
            })

    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates[:limit]


def capture_l1_browser_media(
    url: str,
    out_dir: Path,
    record_video: bool = True,
    viewport: tuple[int, int] = (1280, 960),
    scroll_steps: tuple[int, ...] = (0, 680, 1400),
) -> dict:
    """
    L1 Media Tier:
    Opens a live URL in headless Chrome (dark mode), extracts grounded page text,
    takes crisp screenshots, AND optionally records a smooth live scrolling MP4!
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    shots: list[str] = []
    video_mp4: str | None = None
    extracted_text = ""
    official_imgs: list[str] = []

    tmp_vid_dir = Path(tempfile.mkdtemp(prefix="l1_rec_"))
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            ctx_kwargs = {
                "viewport": {"width": viewport[0], "height": viewport[1]},
                "color_scheme": "dark",
                "device_scale_factor": 1.25,
            }
            if record_video:
                ctx_kwargs["record_video_dir"] = str(tmp_vid_dir)
                ctx_kwargs["record_video_size"] = {"width": viewport[0], "height": viewport[1]}

            ctx = browser.new_context(**ctx_kwargs)
            page = ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            extracted_text = page.evaluate("""() => {
                const main = document.querySelector('article.markdown-body, main, article') || document.body;
                return (main.innerText || '').slice(0, 4000);
            }""")

            # L3 opportunistic extraction: grab large official hero/benchmark image URLs
            official_imgs = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('img'))
                    .filter(i => i.naturalWidth >= 500 && i.src && i.src.startsWith('http'))
                    .slice(0, 4)
                    .map(i => i.src);
            }""")

            for idx, sy in enumerate(scroll_steps, start=1):
                page.evaluate(f"window.scrollTo({{top: {sy}, behavior: 'smooth'}})")
                page.wait_for_timeout(1200)
                shot_path = out_dir / f"l1_shot_{idx}.jpg"
                page.screenshot(path=str(shot_path), type="jpeg", quality=92)
                shots.append(str(shot_path))

            vid_handle = page.video if record_video else None
            ctx.close()
            browser.close()

            if vid_handle:
                raw_webm = Path(vid_handle.path())
                if raw_webm.exists():
                    target_mp4 = out_dir / "l1_browser_capture.mp4"
                    subprocess.run([
                        "ffmpeg", "-y", "-loglevel", "error",
                        "-i", str(raw_webm),
                        "-c:v", "libx264", "-preset", "fast", "-crf", "21",
                        "-pix_fmt", "yuv420p", "-an",
                        str(target_mp4),
                    ], check=True)
                    video_mp4 = str(target_mp4)
    finally:
        shutil.rmtree(tmp_vid_dir, ignore_errors=True)

    return {
        "tier": "L1",
        "url": url,
        "screenshots": shots,
        "video_mp4": video_mp4,
        "l3_official_image_urls": official_imgs,
        "extracted_text": extracted_text,
    }


def fetch_l2_pexels_broll(
    query: str,
    out_path: Path,
    orientation: str = "portrait",
    min_duration: int = 5,
) -> Path | None:
    """
    L2 Media Tier:
    Fetches a commercial-free HD B-roll MP4 from Pexels Video API using `PEXELS_API_KEY`.
    Returns None gracefully if `PEXELS_API_KEY` is unset or no clip matches.
    """
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        return None

    qs = urllib.parse.urlencode({"query": query, "orientation": orientation, "per_page": 6})
    req = urllib.request.Request(
        f"https://api.pexels.com/videos/search?{qs}",
        headers={"Authorization": api_key, "User-Agent": "AgentKystrStudio/2.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[L2 Pexels] Search failed for '{query}': {exc}")
        return None

    for vid in data.get("videos", []):
        if int(vid.get("duration", 0)) < min_duration:
            continue
        files = sorted(
            [f for f in vid.get("video_files", []) if f.get("file_type") == "video/mp4" and (f.get("width") or 0) >= 720],
            key=lambda f: abs((f.get("width") or 1080) - 1080),
        )
        if not files:
            continue
        dl_url = files[0]["link"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        dl_req = urllib.request.Request(dl_url, headers={"User-Agent": "AgentKystrStudio/2.0"})
        with urllib.request.urlopen(dl_req, timeout=60) as r, open(out_path, "wb") as wf:
            shutil.copyfileobj(r, wf)
        print(f"[L2 Pexels] Downloaded {out_path.name} ({out_path.stat().st_size // 1024} KB) for '{query}'")
        return out_path
    return None


def fetch_l5_ai_video_hook(prompt: str, out_path: Path) -> Path | None:
    """
    L5 Media Tier (Optional Flagship Hook):
    Plug in Colab A100 (Wan/LTX-Video) or Veo/Kling API here when building flagship long-form videos.
    Defaults to None in lean daily IG Reels mode.
    """
    if os.environ.get("ENABLE_L5_AI_VIDEO", "").lower() != "true":
        return None
    print(f"[L5 AI Video] Hook enabled for prompt: {prompt[:80]}... (configure provider endpoint here)")
    return None
