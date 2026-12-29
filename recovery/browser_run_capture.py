#!/usr/bin/env python3
"""Fail-closed verifier for a saved Cloudflare Browser Run content response.

This helper never makes network requests. It accepts a saved JSON response only
when the exact UTF-8 bytes in result reproduce the Pages hash for the requested
manifest path and both request/final URLs remain on the immutable deployment host.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import urllib.parse
from html.parser import HTMLParser
from typing import Any

from raw_byte_recovery import verification_hash, safe_relative_path


class _PreTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts: list[str] = []
        self.count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "pre":
            self.depth += 1
            self.count += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "pre" and self.depth:
            self.depth -= 1

    def handle_data(self, data: str) -> None:
        if self.depth:
            self.parts.append(data)


def extract_browser_run_payload(result: str) -> tuple[str, str]:
    """Extract a browser's plain-text resource viewer when present; otherwise retain raw result."""
    parser = _PreTextExtractor()
    parser.feed(result)
    if parser.count == 1:
        return "".join(parser.parts), "preformatted-resource-text"
    if parser.count > 1:
        raise ValueError("Browser Run response contains multiple preformatted payloads")
    return result, "raw-result-string"


def verify_browser_run_response(
    response: dict[str, Any],
    path: str,
    expected_pages_hash: str,
    requested_url: str,
    deployment_host: str,
    hash_mode: str = "cloudflare_pages_blake3",
) -> tuple[bytes, dict[str, Any]]:
    relative = safe_relative_path(path)
    if response.get("success") is not True:
        raise ValueError("Browser Run response success is not true")
    result = response.get("result")
    if not isinstance(result, str):
        raise ValueError("Browser Run response result is not a string")
    meta = response.get("meta")
    if not isinstance(meta, dict):
        raise ValueError("Browser Run response meta is missing")
    if meta.get("status") != 200:
        raise ValueError(f"Browser Run HTTP status is not 200: {meta.get('status')!r}")
    final_url = meta.get("finalUrl")
    if not isinstance(final_url, str) or not final_url:
        raise ValueError("Browser Run meta.finalUrl is missing")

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
    if requested.path != requested_path:
        raise ValueError("Requested URL path does not match the manifest path")
    if final.path not in allowed_final_paths:
        raise ValueError("Final URL path is not the requested asset or its clean-URL equivalent")

    payload_text, representation = extract_browser_run_payload(result)
    data = payload_text.encode("utf-8")
    observed = verification_hash(data, relative.as_posix(), hash_mode)
    expected = expected_pages_hash.lower()
    receipt = {
        "schema_version": "1.0",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "cloudflare-browser-run-content",
        "requested_url": requested_url,
        "final_url": final_url,
        "http_status": meta.get("status"),
        "content_type": meta.get("contentType"),
        "path": "/" + relative.as_posix(),
        "expected_pages_blake3": expected,
        "hash_mode": hash_mode,
        "observed_pages_blake3": observed,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "verified": observed == expected,
        "result_representation": representation,
        "verification_basis": "exact UTF-8 result or preformatted resource text; " + hash_mode,
    }
    if observed != expected:
        raise ValueError(
            f"Browser Run result is not byte-identical to the manifest: {observed} != {expected}"
        )
    return data, receipt


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--response-json", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--requested-url", required=True)
    parser.add_argument("--deployment-host", required=True)
    parser.add_argument("--candidate-dir", required=True)
    parser.add_argument("--receipt-dir", required=True)
    args = parser.parse_args()

    manifest = json.loads(pathlib.Path(args.manifest).read_text(encoding="utf-8"))
    entry = next((x for x in manifest.get("files", []) if x.get("path") == args.path), None)
    if entry is None:
        raise SystemExit(f"Path is not in the manifest: {args.path}")
    response = json.loads(pathlib.Path(args.response_json).read_text(encoding="utf-8"))

    try:
        data, receipt = verify_browser_run_response(
            response, args.path, entry["pages_blake3"], args.requested_url, args.deployment_host,
            str(entry.get("hash_mode", "cloudflare_pages_blake3"))
        )
    except (ValueError, KeyError, TypeError) as exc:
        receipt = {
            "schema_version": "1.0",
            "source": "cloudflare-browser-run-content",
            "path": args.path,
            "hash_mode": str(entry.get("hash_mode", "cloudflare_pages_blake3")),
            "verified": False,
            "rejection_reason": str(exc),
            "requested_url": args.requested_url,
        }
        receipt_dir = pathlib.Path(args.receipt_dir)
        receipt_dir.mkdir(parents=True, exist_ok=True)
        (receipt_dir / (pathlib.Path(args.path).name + ".rejected.json")).write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        raise SystemExit(str(exc))

    relative = safe_relative_path(args.path)
    candidate_dir = pathlib.Path(args.candidate_dir)
    target = candidate_dir / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    receipt_dir = pathlib.Path(args.receipt_dir)
    receipt_dir.mkdir(parents=True, exist_ok=True)
    (receipt_dir / (relative.name + ".verified.json")).write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
