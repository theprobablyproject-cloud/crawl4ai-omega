#!/usr/bin/env python3
"""Read-only exact-hash search across the public source repository's path history."""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from raw_byte_recovery import pages_hash


def get_json(url: str):
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "Omega-Source-Recovery/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def get_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Omega-Source-Recovery/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--repository", default="theprobablyproject-cloud/probably-project-website")
    parser.add_argument("--output", default="history-probe.json")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    cutoff = datetime.fromisoformat(manifest["generated_utc"].replace("Z", "+00:00"))
    report = {"repository": args.repository, "cutoff_utc": cutoff.isoformat(), "paths": []}

    target_paths = {"/image-vault.html", "/about.html", "/contact.html", "/assets/tpp-bright-editorial-image-vault.css", "/assets/tpp-bright-editorial-about-contact.css", "/assets/tpp-bright-editorial-calendar.css"}
    for item in manifest["files"]:
        if item["path"] not in target_paths:
            continue
        path = item["path"]
        expected = item["pages_blake3"]
        encoded_path = urllib.parse.quote(path.lstrip("/"), safe="/")
        api_url = f"https://api.github.com/repos/{args.repository}/commits?path={encoded_path}&per_page=100"
        record = {"path": path, "expected_pages_blake3": expected, "commit_count": 0, "matches": [], "checked": 0}
        try:
            commits = get_json(api_url)
            record["commit_count"] = len(commits)
            for commit in commits:
                stamp = commit.get("commit", {}).get("committer", {}).get("date")
                if not stamp:
                    continue
                created = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if created > cutoff:
                    continue
                sha = commit["sha"]
                raw_url = f"https://raw.githubusercontent.com/{args.repository}/{sha}{path}"
                try:
                    data = get_bytes(raw_url)
                except urllib.error.HTTPError as exc:
                    if exc.code in (404, 410):
                        continue
                    raise
                record["checked"] += 1
                observed = pages_hash(data, path)
                if observed == expected:
                    record["matches"].append({
                        "commit": sha,
                        "commit_date": stamp,
                        "pages_blake3": observed,
                        "bytes": len(data),
                        "raw_url": raw_url,
                    })
        except Exception as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        report["paths"].append(record)

    Path(args.output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    total_matches = sum(len(item["matches"]) for item in report["paths"])
    print(f"HISTORY_PROBE_EXACT_MATCHES={total_matches}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
