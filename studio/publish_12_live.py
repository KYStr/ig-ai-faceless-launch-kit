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
        out = subprocess.check_output(
            ["gh", "run", "view", str(run_id), "-R", REPO, "--json", "status,conclusion"],
            text=True,
        )
        data = json.loads(out)
        if data["status"] == "completed":
            return data.get("conclusion") or "unknown"
        time.sleep(10)
    return "timeout"


def main() -> None:
    results = []
    for idx, (wf, pid) in enumerate(QUEUE, 1):
        prev_id = latest_run_id(wf)
        print(f"[{idx:02d}/12] Dispatching {pid} via {wf}...", flush=True)
        subprocess.run(
            ["gh", "workflow", "run", wf, "-R", REPO, "-f", f"post_id={pid}", "-f", "dry_run=false"],
            check=True,
        )
        # Wait for the new run ID to appear
        new_id = None
        for _ in range(18):
            time.sleep(3)
            cur = latest_run_id(wf)
            if cur and cur != prev_id:
                new_id = cur
                break
        if not new_id:
            print(f"  [WARN] Could not detect new run ID for {pid}, continuing...", flush=True)
            results.append((pid, "unknown"))
            continue
        concl = wait_for_run(new_id)
        print(f"  -> {pid} run #{new_id} finished: {concl}", flush=True)
        results.append((pid, concl))
        time.sleep(5)

    print("\n=== ALL 12 PUBLISH DISPATCHES COMPLETE ===", flush=True)
    for pid, concl in results:
        print(f"  {pid}: {concl}", flush=True)


if __name__ == "__main__":
    main()
