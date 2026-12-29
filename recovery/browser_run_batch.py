#!/usr/bin/env python3
"""Batch processor for saved Browser Run responses; only exact per-file manifest-hash matches become candidates."""
from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

from browser_run_capture import verify_browser_run_response
from raw_byte_recovery import safe_relative_path


def process_batch(
    input_dir: pathlib.Path,
    manifest_path: pathlib.Path,
    candidate_dir: pathlib.Path,
    receipt_dir: pathlib.Path,
) -> dict[str, Any]:
    index_path = input_dir / "index.json"
    if not index_path.is_file():
        return {"processed": 0, "accepted": 0, "rejected": 0, "status": "no-captures"}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {x["path"]: x for x in manifest.get("files", [])}
    index = json.loads(index_path.read_text(encoding="utf-8"))
    items = index.get("captures") if isinstance(index, dict) else None
    if not isinstance(items, list):
        raise ValueError("Browser Run input index must contain a captures array")

    candidate_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.mkdir(parents=True, exist_ok=True)
    accepted = rejected = 0
    results = []
    for item in items:
        path = item["path"]
        if path not in expected:
            raise ValueError(f"Browser Run input path is not in the manifest: {path}")
        response_file = input_dir / safe_relative_path(item["response_file"])
        if not response_file.is_file():
            results.append({"path": path, "disposition": "pending-input", "response_file": item["response_file"]})
            continue
        response = json.loads(response_file.read_text(encoding="utf-8"))
        try:
            data, receipt = verify_browser_run_response(
                response, path, expected[path]["pages_blake3"], item["requested_url"], item["deployment_host"],
                str(expected[path].get("hash_mode", "cloudflare_pages_blake3"))
            )
            relative = safe_relative_path(path)
            target = candidate_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            receipt["accepted_candidate_path"] = target.relative_to(candidate_dir).as_posix()
            accepted += 1
            disposition = "accepted"
        except (ValueError, KeyError, TypeError) as exc:
            receipt = {
                "source": "cloudflare-browser-run-content",
                "path": path,
                "hash_mode": str(expected[path].get("hash_mode", "cloudflare_pages_blake3")),
                "verified": False,
                "rejection_reason": str(exc),
                "response_file": item["response_file"],
                "requested_url": item["requested_url"],
            }
            rejected += 1
            disposition = "rejected"
        receipt_path = receipt_dir / (relative_name(path) + ".json")
        receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        results.append({"path": path, "disposition": disposition, "receipt": receipt_path.name})

    processed = accepted + rejected
    return {"indexed": len(items), "processed": processed, "accepted": accepted, "rejected": rejected, "pending": len(items) - processed, "results": results}


def relative_name(path: str) -> str:
    return safe_relative_path(path).name


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--candidate-dir", required=True)
    parser.add_argument("--receipt-dir", required=True)
    args = parser.parse_args()
    result = process_batch(
        pathlib.Path(args.input_dir),
        pathlib.Path(args.manifest),
        pathlib.Path(args.candidate_dir),
        pathlib.Path(args.receipt_dir),
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
