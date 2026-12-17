#!/usr/bin/env python3
"""Sync finished Astra 50%-Off Batch PPT Carousels & Broadcast MP4s from GitHub Releases into organized Google Drive channel folders."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MAP_FILE = BASE_DIR / "studio" / "drive_folder_map.json"
REPO = "KYStr/ig-ai-faceless-launch-kit"


def gh_list(tag: str) -> list[str]:
    chk = subprocess.run(["gh", "release", "view", tag, "--repo", REPO, "--json", "assets"], capture_output=True, text=True)
    if chk.returncode != 0:
        return []
    return [a["name"] for a in json.loads(chk.stdout).get("assets", [])]


def drive_existing(folder_id: str) -> set[str]:
    out = subprocess.check_output(["gdrive", "readonly", "ls", folder_id, "--json"], text=True)
    return {x["name"] for x in json.loads(out)}


def target_folder(filename: str, fmap: dict) -> str | None:
    if filename.startswith("REL_ADV_"):
        return fmap["04_securepatterns"]["line2_voiceover_reels"]
    if filename.startswith("REL_STY_"):
        return fmap["04_securepatterns"]["line3_storytelling_reels"]
    if filename.startswith("HLT_BIO_"):
        return fmap["03_biomechlab"]["line2_reels"]
    if filename.startswith("FIN_PPT_"):
        return fmap["02_capitalmemo"]["line1_ppt_memos"]
    if filename.startswith("HLT_PPT_"):
        return fmap["03_biomechlab"]["line1_anatomy_ppt"]
    if filename.startswith("REL_PPT_"):
        return fmap["04_securepatterns"]["line1_psych_ppt"]
    return None


def main() -> None:
    fmap = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    folder_cache: dict[str, set[str]] = {}
    tmp = Path(tempfile.mkdtemp(prefix="astra_drive_sync_"))
    uploaded = 0
    try:
        for tag, exts in [("astra-stockpile-v1", (".zip",)), ("astra-rendered-mp4s", (".mp4", ".txt"))]:
            for name in sorted(gh_list(tag)):
                if tag == "astra-stockpile-v1" and not name.startswith(("FIN_PPT_", "HLT_PPT_", "REL_PPT_")):
                    continue
                if not name.endswith(exts):
                    continue
                fid = target_folder(name, fmap)
                if not fid:
                    continue
                if fid not in folder_cache:
                    folder_cache[fid] = drive_existing(fid)
                if name in folder_cache[fid]:
                    continue
                subprocess.run(["gh", "release", "download", tag, "--repo", REPO, "-p", name, "-D", str(tmp), "--clobber"], check=True)
                subprocess.run(["gdrive", "mutate", "upload", str(tmp / name), "--parent", fid], check=True)
                folder_cache[fid].add(name)
                (tmp / name).unlink(missing_ok=True)
                uploaded += 1
                print(f"[Drive Synced] {name} -> {fid} (total={uploaded})", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Drive sync complete: {uploaded} new files uploaded.", flush=True)


if __name__ == "__main__":
    main()
