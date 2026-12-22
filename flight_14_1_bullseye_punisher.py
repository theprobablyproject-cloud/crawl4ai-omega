#!/usr/bin/env python3
"""Flight 14.1 — recover the Muck Rack-verified Bullseye vs. Punisher article.

Discovery is bounded and observable: a known-positive Scream VII control runs
first, then exact canonical/www URL lookups across relevant Common Crawl
collections. Index errors remain UNKNOWN, never false NO-CAPTURE claims.
Only verified plaintext is encrypted; no article text or private key is logged.
"""
from __future__ import annotations

import argparse
import http.client
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

import flight_05_4_recovery as recovery

# Newest to oldest; all collections post-date the article's publication.
COLLECTIONS = [
    "CC-MAIN-2026-51", "CC-MAIN-2026-47", "CC-MAIN-2026-43",
    "CC-MAIN-2026-39", "CC-MAIN-2026-34", "CC-MAIN-2026-30",
    "CC-MAIN-2026-25", "CC-MAIN-2026-21", "CC-MAIN-2026-17",
    "CC-MAIN-2026-12", "CC-MAIN-2026-08", "CC-MAIN-2026-04",
    "CC-MAIN-2025-51", "CC-MAIN-2025-47", "CC-MAIN-2025-43",
    "CC-MAIN-2025-38", "CC-MAIN-2025-33", "CC-MAIN-2025-30",
    "CC-MAIN-2025-26", "CC-MAIN-2025-21", "CC-MAIN-2025-18",
    "CC-MAIN-2025-13", "CC-MAIN-2025-08", "CC-MAIN-2025-05",
    "CC-MAIN-2024-51", "CC-MAIN-2024-46", "CC-MAIN-2024-42",
    "CC-MAIN-2024-38", "CC-MAIN-2024-33", "CC-MAIN-2024-30",
    "CC-MAIN-2024-26", "CC-MAIN-2024-22", "CC-MAIN-2024-18",
    "CC-MAIN-2024-10",
]

SCREAM_CONTROL = {
    "id": "ILLUM-2024-03-12-SCREAM-VII-CONTROL",
    "title": "SCREAM VII: Neve Campbell Announces Return for Controversial Sequel",
    "url": "https://theilluminerdi.com/2024/03/12/scream-vii-neve-campbell-returns/",
    "index_urls": [
        "theilluminerdi.com/2024/03/12/scream-vii-neve-campbell-returns/",
        "www.theilluminerdi.com/2024/03/12/scream-vii-neve-campbell-returns/",
    ],
    "collections": ["CC-MAIN-2025-05"],
}

TARGET = {
    "id": "ILLUM-2024-01-29-BULLSEYE-VS-PUNISHER",
    "title": "BORN AGAIN - Bullseye Vs. Punisher...Who Would Win?",
    "url": "https://theilluminerdi.com/2024/01/29/daredevil-bullseye-vs-punisher/",
    "index_urls": [
        "theilluminerdi.com/2024/01/29/daredevil-bullseye-vs-punisher/",
        "www.theilluminerdi.com/2024/01/29/daredevil-bullseye-vs-punisher/",
    ],
    "collections": COLLECTIONS,
}


def request_with_retry(url: str, timeout: int = 10):
    last_error = None
    for attempt in range(3):
        try:
            return recovery.request_bytes(url, timeout=timeout)
        except (HTTPError, URLError, TimeoutError, OSError, http.client.HTTPException) as exc:
            last_error = exc
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise last_error


def discover(target: dict) -> tuple[dict | None, str | None, list[dict]]:
    attempts: list[dict] = []
    for collection in target["collections"]:
        for hostpath in target["index_urls"]:
            params = {
                "url": hostpath,
                "output": "json",
                "matchType": "exact",
                "filter": "status:200",
                "fl": "url,timestamp,filename,offset,length,digest,status",
            }
            index_url = (
                "https://index.commoncrawl.org/" + collection
                + "-index?" + urlencode(params)
            )
            try:
                status, headers, body = request_with_retry(index_url, timeout=10)
                rows = []
                if status == 200:
                    for line in body.decode("utf-8", "replace").splitlines():
                        try:
                            row = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if (
                            row.get("status") == "200"
                            and row.get("filename")
                            and row.get("offset") is not None
                            and row.get("length") is not None
                        ):
                            rows.append(row)
                attempts.append({
                    "collection": collection,
                    "index_url": hostpath,
                    "http_status": status,
                    "matching_rows": len(rows),
                    "outcome": "CAPTURE_FOUND" if rows else "NO_MATCH",
                })
                if rows:
                    rows.sort(key=lambda row: row.get("timestamp", ""), reverse=True)
                    return rows[0], collection, attempts
            except (HTTPError, URLError, TimeoutError, OSError, http.client.HTTPException, ValueError) as exc:
                attempts.append({
                    "collection": collection,
                    "index_url": hostpath,
                    "outcome": "REQUEST_ERROR",
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:180],
                })
        print(json.dumps({
            "target_id": target["id"],
            "collection_checked": collection,
            "attempts_so_far": len(attempts),
            "captures_found": sum(a.get("outcome") == "CAPTURE_FOUND" for a in attempts),
            "request_errors": sum(a.get("outcome") == "REQUEST_ERROR" for a in attempts),
        }), flush=True)
        time.sleep(0.25)
    return None, None, attempts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--recipient-public-key", required=True)
    args = parser.parse_args()
    outdir = Path(args.output_dir)
    public_key = Path(args.recipient_public_key).read_text(encoding="ascii").strip()

    # Keep CDX retries single-layered. Patch WARC transport only after discovery.
    original_request = recovery.request_bytes
    def retry_request(url, headers=None, timeout=45):
        last_error = None
        for attempt in range(3):
            try:
                return original_request(url, headers=headers, timeout=timeout)
            except (HTTPError, URLError, TimeoutError, OSError, http.client.HTTPException) as exc:
                last_error = exc
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        raise last_error

    control_row, control_collection, control_attempts = discover(SCREAM_CONTROL)
    control_errors = sum(a.get("outcome") == "REQUEST_ERROR" for a in control_attempts)
    print(json.dumps({
        "phase": "known_positive_scream_control",
        "capture_found": bool(control_row),
        "collection": control_collection,
        "attempt_count": len(control_attempts),
        "request_error_count": control_errors,
    }), flush=True)

    capture, collection, attempts = discover(TARGET)
    error_count = sum(a.get("outcome") == "REQUEST_ERROR" for a in attempts)
    valid_queries = sum(a.get("http_status") == 200 for a in attempts)
    result = {
        "record_id": TARGET["id"],
        "title": TARGET["title"],
        "url": TARGET["url"],
        "status": "OPEN / UNKNOWN — INDEX ERRORS",
        "discovery": {
            "known_positive_scream_control_found": bool(control_row),
            "known_positive_scream_control_collection": control_collection,
            "collections_checked": sorted({a["collection"] for a in attempts}),
            "attempt_count": len(attempts),
            "valid_http_200_query_count": valid_queries,
            "request_error_count": error_count,
            "capture_found": bool(capture),
        },
        "discovery_attempts": attempts,
        "plaintext_written_to_disk": False,
        "plaintext_in_logs": False,
    }

    if capture:
        target = dict(TARGET)
        target["fallback_capture"] = {
            **capture,
            "collection": collection,
            "index_source": "Common Crawl exact-URL CDX lookup",
        }
        try:
            recovery.request_bytes = retry_request
            result = recovery.recover(target, public_key, outdir)
            result["discovery"] = {
                "known_positive_scream_control_found": bool(control_row),
                "known_positive_scream_control_collection": control_collection,
                "capture_collection": collection,
                "capture_timestamp": capture.get("timestamp"),
                "capture_digest": capture.get("digest"),
                "collections_checked": sorted({a["collection"] for a in attempts}),
                "attempt_count": len(attempts),
                "valid_http_200_query_count": valid_queries,
                "request_error_count": error_count,
            }
            result["discovery_attempts"] = attempts
        except Exception as exc:
            result.update({
                "status": "BLOCKED — CAPTURE FOUND BUT RECOVERY FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc)[:300],
            })
    elif error_count == 0 and valid_queries == len(attempts) and attempts:
        result["status"] = "NO VERIFIED CAPTURE — BOUNDED SWEEP COMPLETE"

    manifest = {
        "mission": "Illuminerdi Flight 14.1 — Born Again: Bullseye vs. Punisher",
        "source_of_identity": "Muck Rack author index; exact headline, date, byline, publisher, and canonical URL verified",
        "publication_date": "2024-01-29",
        "byline": "Corbin Shanklin, Aaron Moorhead, Justin Benson",
        "results": [result],
        "known_positive_control": {
            "article": "Scream VII",
            "url": SCREAM_CONTROL["url"],
            "capture_found": bool(control_row),
            "collection": control_collection,
            "attempts": control_attempts,
        },
        "spend_usd": 0,
        "full_text_republication_rights": "NOT CLEARED",
    }
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "flight-14-1-bullseye-punisher-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "mission": manifest["mission"],
        "status": result.get("status"),
        "word_count": result.get("verification", {}).get("word_count_whitespace"),
        "article_text_sha256": result.get("verification", {}).get("article_text_sha256"),
        "encrypted_file": result.get("encrypted_file"),
        "known_positive_control_found": bool(control_row),
        "target_capture_found": bool(capture),
        "spend_usd": 0,
    }, indent=2), flush=True)
    return 0 if result.get("status") == "RECOVERED — COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
