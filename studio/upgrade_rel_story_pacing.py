#!/usr/bin/env python3
"""
Upgrade all 30 REL_STY_001..030 render bundles in `astra-render-queue` with natural
storytelling pauses, rising-falling emotional cadence, and homograph protection
(`enhance_storytelling_pacing()`), then re-sync Whisper timings & `l4_stage_v40.html`
with ZERO extra LLM stage cost before dispatching the 10-worker cloud render farm!
"""

import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "studio"))

from shell_v40 import assemble_v40_shell_html
from voice_engine import (
    RELATIONSHIP_FISH_VOICE_ID,
    RELATIONSHIP_MALE_FISH_VOICE_ID,
    align_beats_and_captions,
    enhance_storytelling_pacing,
    extract_word_timestamps,
    synthesize_voiceover,
)

REPO = "KYStr/ig-ai-faceless-launch-kit"


def upgrade_one(rid: str) -> str:
    tmp = Path(tempfile.mkdtemp(prefix=f"pace_{rid}_"))
    try:
        # Download current render bundle + storyboard asset zip
        subprocess.run(
            ["gh", "release", "download", "astra-render-queue", "--repo", REPO, "-p", f"{rid}.zip", "-D", str(tmp), "--clobber"],
            check=True, capture_output=True,
        )
        subprocess.run(
            ["gh", "release", "download", "astra-stockpile-v1", "--repo", REPO, "-p", f"{rid}_assets.zip", "-D", str(tmp), "--clobber"],
            check=True, capture_output=True,
        )
        render_dir = tmp / "render"
        asset_dir = tmp / "asset"
        render_dir.mkdir()
        asset_dir.mkdir()
        with zipfile.ZipFile(tmp / f"{rid}.zip") as zf:
            zf.extractall(render_dir)
        with zipfile.ZipFile(tmp / f"{rid}_assets.zip") as zf:
            zf.extractall(asset_dir)

        sb = json.loads((asset_dir / "storyboard.json").read_text(encoding="utf-8"))
        meta = json.loads((render_dir / "render_meta.json").read_text(encoding="utf-8"))
        old_html = (render_dir / "l4_stage_v40.html").read_text(encoding="utf-8")

        # 1. Re-synthesize expressive paused voiceover (Naomi / Naomi+Male)
        raw_joined = " ".join(b["spoken"].strip() for b in sb["beats"])
        has_male = "<|speaker:1|>" in raw_joined
        full_script = enhance_storytelling_pacing(sb["beats"], preserve_speakers=has_male)
        vo_mp3 = render_dir / "voiceover.mp3"
        if has_male:
            synthesize_voiceover(
                full_script, vo_mp3,
                voice_id=[RELATIONSHIP_FISH_VOICE_ID, RELATIONSHIP_MALE_FISH_VOICE_ID],
                fish_model="s3-pro", speed=1.00, profile="relationship_duet",
            )
        else:
            synthesize_voiceover(
                full_script, vo_mp3,
                voice_id=RELATIONSHIP_FISH_VOICE_ID,
                fish_model="s3-pro", speed=1.00, profile="relationship",
            )

        # 2. Whisper millisecond alignment
        wh_json = tmp / "whisper.json"
        extract_word_timestamps(vo_mp3, wh_json, handle_fix="@securepatterns")
        al = align_beats_and_captions(
            sb["beats"], wh_json, keywords=sb.get("highlight_keywords", []), handle_fix="@securepatterns"
        )

        # 3. Extract existing verified creative CSS/HTML/JS & re-assemble with updated timings!
        css_m = re.search(r"/\* === BESPOKE CREATIVE CSS.*?\*/\s*(.*?)\s*</style>", old_html, re.DOTALL)
        creative_css = re.split(r"/\* Hard Shell Geometry Lock", css_m.group(1))[0].strip() if css_m else ""
        html_m = re.search(r'<div id="creative-stage">\s*(.*?)\s*</div>\s*<div id="sh-caption-wrap">', old_html, re.DOTALL)
        creative_html = html_m.group(1).strip() if html_m else ""
        js_m = re.search(r"// === BESPOKE CREATIVE JS.*?\n(.*?)\n// === IRON SHELL MASTER CLOCK ===", old_html, re.DOTALL)
        creative_js = js_m.group(1).strip() if js_m else ""

        # Sync any hardcoded beat starts/durations arrays if present inside creative JS
        bs = al["beat_starts"]
        dur_total = float(al["duration"])
        durs = [round((bs[i + 1] if i + 1 < len(bs) else dur_total) - bs[i], 2) for i in range(len(bs))]
        creative_js = re.sub(
            r"starts\s*=\s*\[[0-9.,\s]+\]\s*,\s*dur\s*=\s*\[[0-9.,\s]+\]",
            f"starts={json.dumps(bs)},dur={json.dumps(durs)}",
            creative_js,
        )
        creative_js = re.sub(
            r"durations\s*=\s*\[[0-9.,\s]+\]",
            f"durations={json.dumps(durs)}",
            creative_js,
        )

        assemble_v40_shell_html(
            render_dir, sb, al,
            {"css": creative_css, "html": creative_html, "js": creative_js},
            width=1080, height=1920,
        )

        # 4. Update render_meta.json & re-pack zip
        meta["duration"] = dur_total
        meta["transition_times"] = al.get("transition_times", [])
        (render_dir / "render_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        out_zip = tmp / f"{rid}_new.zip"
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for fp in sorted(render_dir.iterdir()):
                if fp.is_file():
                    zf.write(fp, fp.name)
        final_zip = tmp / f"{rid}.zip"
        out_zip.replace(final_zip)
        subprocess.run(
            ["gh", "release", "upload", "astra-render-queue", "--repo", REPO, "--clobber", str(final_zip)],
            check=True, capture_output=True,
        )
        return f"{rid}: {dur_total:.2f}s OK"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> None:
    t0 = time.time()
    rids = [f"REL_STY_{i:03d}" for i in range(1, 31)]
    ok, fail = 0, []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(upgrade_one, r): r for r in rids}
        for fut in concurrent.futures.as_completed(futs):
            r = futs[fut]
            try:
                msg = fut.result()
                ok += 1
                print(f"  [{ok}/30] {msg}", flush=True)
            except Exception as exc:
                fail.append((r, str(exc)))
                print(f"  [ERR] {r}: {exc}", flush=True)
    print(f"DONE upgrading REL_STY pacing in {time.time()-t0:.1f}s: {ok}/30 OK, {len(fail)} failed", flush=True)
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
