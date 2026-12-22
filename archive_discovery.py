#!/usr/bin/env python3
"""Resumable, bounded Wayback CDX indexer for The Illuminerdi.

Uses only the Python standard library. It stores a durable local checkpoint
and a deduplicated URL/capture inventory after every CDX page. It does not
fetch article bodies; that is a separate recovery stage.
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CDX_ENDPOINT = "https://web.archive.org/cdx/search/cdx"
DOMAIN = "theilluminerdi.com"
FIELDS = "timestamp,original,mimetype,statuscode,digest,length"


def build_jobs(start_year: int, end_year: int) -> list[dict[str, str]]:
    if start_year < 1990 or end_year < start_year or end_year > 2100:
        raise ValueError("Invalid year range.")
    jobs: list[dict[str, str]] = []
    for year in range(start_year, end_year + 1):
        jobs.append({
            "label": f"domain-{year}",
            "url": DOMAIN,
            "matchType": "domain",
            "from": f"{year}0101",
            "to": f"{year}1231",
        })
    # Target author archives separately in case they are sparse or omitted
    # by broad indexes. These are discovery paths, not proof of authorship.
    for host in (DOMAIN, f"www.{DOMAIN}"):
        for path, label in (("/author/", "all-authors"), ("/author/corbin-shanklin/", "corbin-shanklin")):
            jobs.append({
                "label": f"author-{label}-{host}",
                "url": f"{host}{path}",
                "matchType": "prefix",
                "from": f"{start_year}0101",
                "to": f"{end_year}1231",
            })
    return jobs


def parse_cdx_json(payload: Any) -> tuple[list[dict[str, str]], str | None]:
    if not isinstance(payload, list) or not payload:
        raise ValueError("Unexpected CDX JSON response.")
    header = payload[0]
    if not isinstance(header, list) or "original" not in header:
        raise ValueError("CDX response is missing its header.")
    rows: list[dict[str, str]] = []
    resume_key: str | None = None
    for row in payload[1:]:
        if not isinstance(row, list):
            continue
        if len(row) == 1 and isinstance(row[0], str):
            # CDX emits the resumption key as a final one-element JSON row.
            resume_key = row[0]
            continue
        if len(row) != len(header):
            continue
        rows.append({str(k): str(v) for k, v in zip(header, row)})
    return rows, resume_key


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def fetch_page(params: dict[str, str], timeout: int, retries: int = 3) -> Any:
    query = dict(params)
    query.update({
        "output": "json",
        "fl": FIELDS,
        "filter": ["statuscode:200", "mimetype:text/html"],
        "collapse": "urlkey",
        "limit": "1000",
        "showResumeKey": "true",
        "gzip": "false",
    })
    # urlencode with doseq preserves both CDX filters.
    url = CDX_ENDPOINT + "?" + urlencode(query, doseq=True)
    request = Request(url, headers={"User-Agent": "Omega-Illuminerdi-Recovery/1.0"})
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                raise
            if attempt + 1 < retries:
                time.sleep(min(2 ** attempt, 8))
    assert last_error is not None
    raise last_error


def new_state(start_year: int, end_year: int) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "target_domain": DOMAIN,
        "author_identity": "Corbin Shanklin",
        "start_year": start_year,
        "end_year": end_year,
        "jobs": build_jobs(start_year, end_year),
        "job_index": 0,
        "resume_key": None,
        "records": [],
        "seen_capture_keys": [],
        "completed_jobs": [],
        "last_error": None,
    }


def run(checkpoint: Path, inventory: Path, start_year: int, end_year: int,
        timeout: int = 30, max_pages: int = 10) -> dict[str, Any]:
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1.")
    if checkpoint.exists():
        state = json.loads(checkpoint.read_text(encoding="utf-8"))
        if state.get("target_domain") != DOMAIN or state.get("schema_version") != 1:
            raise ValueError("Checkpoint does not belong to this recovery engine.")
    else:
        state = new_state(start_year, end_year)

    pages = 0
    seen = set(state.get("seen_capture_keys", []))
    while state["job_index"] < len(state["jobs"]) and pages < max_pages:
        job = state["jobs"][state["job_index"]]
        params = {key: value for key, value in job.items() if key != "label"}
        if state.get("resume_key"):
            params["resumeKey"] = state["resume_key"]
        try:
            payload = fetch_page(params, timeout)
            rows, resume_key = parse_cdx_json(payload)
            for row in rows:
                key = "|".join((row.get("original", ""), row.get("timestamp", ""), row.get("digest", "")))
                if key not in seen:
                    seen.add(key)
                    state["records"].append(row)
            state["resume_key"] = resume_key
            state["last_error"] = None
            pages += 1
            if not resume_key:
                state["completed_jobs"].append(job["label"])
                state["job_index"] += 1
                state["resume_key"] = None
        except Exception as exc:
            state["last_error"] = {
                "job": job["label"],
                "type": type(exc).__name__,
                "message": str(exc)[:1000],
            }
            state["seen_capture_keys"] = sorted(seen)
            atomic_json(checkpoint, state)
            atomic_json(inventory, {
                "schema_version": 1,
                "target_domain": DOMAIN,
                "author_identity": "Corbin Shanklin",
                "records": state["records"],
            })
            return state

        state["seen_capture_keys"] = sorted(seen)
        atomic_json(checkpoint, state)
        atomic_json(inventory, {
            "schema_version": 1,
            "target_domain": DOMAIN,
            "author_identity": "Corbin Shanklin",
            "records": state["records"],
        })
    return state


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", default="illuminerdi_checkpoint.json")
    parser.add_argument("--inventory", default="illuminerdi_inventory.json")
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2026)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--max-pages", type=int, default=10,
                        help="Maximum CDX pages per execution; rerun to resume.")
    args = parser.parse_args()
    state = run(Path(args.checkpoint), Path(args.inventory), args.start_year,
                args.end_year, args.timeout, args.max_pages)
    print(json.dumps({
        "target_domain": state["target_domain"],
        "job_index": state["job_index"],
        "jobs_total": len(state["jobs"]),
        "completed_jobs": len(state["completed_jobs"]),
        "capture_records": len(state["records"]),
        "last_error": state["last_error"],
        "checkpoint": args.checkpoint,
        "inventory": args.inventory,
    }, indent=2))
    return 1 if state["last_error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
