#!/usr/bin/env python3
"""
Publish the 12 new V3.1/V4.0 broadcast Reels (P15-P22 + GQ01-GQ04) strictly IN ORDER
via GitHub Actions (`daily_ig_publish.yml` and `glossquote_bonus_publish.yml`),
waiting for each workflow run to complete cleanly before dispatching the next.
"""

import json
import subprocess
import time

REPO = "KYStr/ig-ai-faceless-launch-kit"

QUEUE = [
    ("daily_ig_publish.yml", "P15"),
    ("daily_ig_publish.yml", "P16"),
    ("daily_ig_publish.yml", "P17"),
    ("daily_ig_publish.yml", "P18"),
    ("daily_ig_publish.yml", "P19"),
    ("daily_ig_publish.yml", "P20"),
    ("daily_ig_publish.yml", "P21"),
    ("daily_ig_publish.yml", "P22"),
    ("glossquote_bonus_publish.yml", "GQ01"),
    ("glossquote_bonus_publish.yml", "GQ02"),
    ("glossquote_bonus_publish.yml", "GQ03"),
    ("glossquote_bonus_publish.yml", "GQ04"),
]


def latest_run_id(workflow: str) -> int | None:
    out = subprocess.check_output(
        ["gh", "run", "list", "-R", REPO, "--workflow", workflow, "-L", "1", "--json", "databaseId"],
        text=True,
    )
    arr = json.loads(out)
    return int(arr[0]["databaseId"]) if arr else None


def wait_for_run(run_id: int) -> str:
    for _ in range(90):  # up to 15 min max per video
        try:
            out = subprocess.check_output(
                ["gh", "run", "view", str(run_id), "-R", REPO, "--json", "status,conclusion"],
                text=True, stderr=subprocess.DEVNULL,
            )
            data = json.loads(out)
            if data["status"] == "completed":
                return data.get("conclusion") or "unknown"
        except Exception:
            pass
        time.sleep(10)
    return "timeout"


def already_published_ids() -> set[str]:
    from pathlib import Path
    subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ids: set[str] = set()
    for fn in ("published_state.json", "glossquote_published_state.json"):
        p = Path(fn)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            ids.update(data.get("published", {}).keys())
    return ids


def main() -> None:
    done = already_published_ids()
    print(f"Already published on IG: {sorted(done)}", flush=True)
    results = []
    for idx, (wf, pid) in enumerate(QUEUE, 1):
        if pid in done:
            print(f"[{idx:02d}/12] Skipping {pid} (already published).", flush=True)
            results.append((pid, "already_published"))
            continue
        prev_id = latest_run_id(wf)
        print(f"[{idx:02d}/12] Dispatching {pid} via {wf}...", flush=True)
        subprocess.run(
            ["gh", "workflow", "run", wf, "-R", REPO, "-f", f"post_id={pid}", "-f", "dry_run=false"],
            check=True,
        )
        new_id = None
        for _ in range(20):
            time.sleep(4)
            cur = latest_run_id(wf)
            if cur and cur != prev_id:
                new_id = cur
                break
        if not new_id:
            print(f"  [WARN] Could not detect new run ID for {pid}, continuing...", flush=True)
            results.append((pid, "unknown"))
            continue
        time.sleep(4)
        concl = wait_for_run(new_id)
        print(f"  -> {pid} run #{new_id} finished: {concl}", flush=True)
        results.append((pid, concl))
        time.sleep(5)

    print("\n=== ALL 12 PUBLISH DISPATCHES COMPLETE ===", flush=True)
    for pid, concl in results:
        print(f"  {pid}: {concl}", flush=True)


if __name__ == "__main__":
    main()
