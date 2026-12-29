#!/usr/bin/env python3
"""Fail-closed importer for Browser Run /script Playwright raw-response captures."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import re
import urllib.parse
from typing import Any

from raw_byte_recovery import pages_hash, safe_relative_path


def verify_script_item(
    item: dict[str, Any],
    path: str,
    expected_pages_hash: str,
    deployment_host: str,
) -> tuple[bytes, dict[str, Any]]:
    relative = safe_relative_path(path)
    if item.get("path") != path:
        raise ValueError("Captured item path does not match the manifest path")
    if item.get("error"):
        raise ValueError(f"Browser Run Playwright request failed: {item['error']}")
    if item.get("status") != 200:
        raise ValueError(f"Asset HTTP status is not 200: {item.get('status')!r}")

    requested_url = item.get("requestedUrl")
    final_url = item.get("finalUrl")
    if not isinstance(requested_url, str) or not isinstance(final_url, str):
        raise ValueError("Requested or final URL is missing")
    requested = urllib.parse.urlsplit(requested_url)
    final = urllib.parse.urlsplit(final_url)
    host = deployment_host.lower()
    if requested.scheme != "https" or requested.netloc.lower() != host:
        raise ValueError("Requested URL is not on the immutable deployment host")
    if final.scheme != "https" or final.netloc.lower() != host:
        raise ValueError("Final URL left the immutable deployment host")

    requested_path = "/" + relative.as_posix()
    clean_path = "/" + relative.with_suffix("").as_posix()
    allowed_final_paths = {requested_path, clean_path} if relative.suffix.lower() == ".html" else {requested_path}
    if urllib.parse.unquote(requested.path) != requested_path:
        raise ValueError("Requested URL path does not match the manifest path")
    decoded_final_path = urllib.parse.unquote(final.path)
    if decoded_final_path not in allowed_final_paths:
        raise ValueError("Final URL path is not the requested asset or its clean-URL equivalent")

    encoding = item.get("contentEncoding")
    if encoding not in (None, "", "identity"):
        raise ValueError(f"Non-identity content encoding is not accepted: {encoding!r}")
    body_base64 = item.get("bodyBase64")
    if not isinstance(body_base64, str) or not body_base64:
        raise ValueError("Captured response has no Base64 body")
    try:
        data = base64.b64decode(body_base64, validate=True)
    except Exception as exc:
        raise ValueError(f"Captured response Base64 is invalid: {exc}") from exc
    if item.get("contentLength") != len(data):
        raise ValueError("Captured byte length does not match the decoded response body")

    observed = pages_hash(data, relative.as_posix())
    expected = expected_pages_hash.lower()
    receipt = {
        "schema_version": "1.0",
        "source": "cloudflare-browser-run-script-playwright-api-request",
        "path": path,
        "requested_url": requested_url,
        "final_url": final_url,
        "http_status": item.get("status"),
        "content_type": item.get("contentType"),
        "content_encoding": encoding,
        "bytes": len(data),
        "expected_pages_blake3": expected,
        "observed_pages_blake3": observed,
        "sha256": hashlib.sha256(data).hexdigest(),
        "verified": observed == expected,
        "verification_basis": "Base64-decoded Playwright APIRequestContext response body; Pages BLAKE3",
    }
    if observed != expected:
        raise ValueError(f"Raw response body does not match the manifest: {observed} != {expected}")
    return data, receipt


def process_script_response(
    response: dict[str, Any],
    manifest_path: pathlib.Path,
    deployment_host: str,
    candidate_dir: pathlib.Path,
    receipt_dir: pathlib.Path,
) -> dict[str, Any]:
    if response.get("success") is not True:
        raise ValueError("Browser Run /script response success is not true")
    result = response.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("results"), list):
        raise ValueError("Browser Run /script result has no results array")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {x["path"]: x["pages_blake3"] for x in manifest.get("files", [])}
    results = result["results"]
    requested_paths = result.get("requestedPaths")
    if requested_paths is None:
        requested_paths = list(dict.fromkeys(item.get("path") for item in results))
    if not isinstance(requested_paths, list) or any(path not in expected for path in requested_paths):
        raise ValueError("Browser Run requestedPaths contains a path outside the manifest")
    targeted_paths = set(requested_paths)
    by_path: dict[str, list[dict[str, Any]]] = {}
    seen_probe_ids: set[tuple[str, str]] = set()
    for item in results:
        path = item.get("path")
        if path not in expected:
            raise ValueError(f"Browser Run returned a path outside the manifest: {path!r}")
        probe_id = str(item.get("probeId") or "default")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", probe_id):
            raise ValueError(f"Invalid Browser Run probe ID: {probe_id!r}")
        identity = (path, probe_id)
        if identity in seen_probe_ids:
            raise ValueError(f"Browser Run returned a duplicate path/probe: {path}/{probe_id}")
        seen_probe_ids.add(identity)
        by_path.setdefault(path, []).append(item)

    candidate_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.mkdir(parents=True, exist_ok=True)
    accepted = rejected = 0
    details = []
    for path, path_items in by_path.items():
      for item in path_items:
        probe_id = str(item.get("probeId") or "default")
        try:
            data, receipt = verify_script_item(item, path, expected[path], deployment_host)
            relative = safe_relative_path(path)
            target = candidate_dir / probe_id / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            receipt["probe_id"] = probe_id
            receipt["accepted_candidate_path"] = target.relative_to(candidate_dir).as_posix()
            accepted += 1
            disposition = "accepted"
        except (ValueError, KeyError, TypeError) as exc:
            receipt = {
                "source": "cloudflare-browser-run-script-playwright-api-request",
                "path": path,
                "probe_id": probe_id,
                "requested_url": item.get("requestedUrl"),
                "final_url": item.get("finalUrl"),
                "verified": False,
                "rejection_reason": str(exc),
                "http_status": item.get("status"),
                "retry_after": item.get("retryAfter"),
            }
            rejected += 1
            disposition = "rejected"
        receipt_path = receipt_dir / (safe_relative_path(path).name + "." + probe_id + ".script.json")
        receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        details.append({"path": path, "probe_id": probe_id, "disposition": disposition, "receipt": receipt_path.name})

    pending = len(targeted_paths) - len(set(by_path).intersection(targeted_paths))
    return {
        "indexed": len(targeted_paths),
        "returned": len(results),
        "accepted": accepted,
        "rejected": rejected,
        "pending": pending,
        "stop_reason": result.get("stopReason"),
        "results": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--response-json", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--deployment-host", required=True)
    parser.add_argument("--candidate-dir", required=True)
    parser.add_argument("--receipt-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    response = json.loads(pathlib.Path(args.response_json).read_text(encoding="utf-8"))
    result = process_script_response(
        response,
        pathlib.Path(args.manifest),
        args.deployment_host,
        pathlib.Path(args.candidate_dir),
        pathlib.Path(args.receipt_dir),
    )
    pathlib.Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
