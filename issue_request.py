"""Validate owner-authored GitHub issue payloads for Omega job dispatch."""
from __future__ import annotations

import json
import os
from typing import Any


def parse_issue_request(raw: str) -> tuple[list[str], int]:
    try:
        payload: Any = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Issue body must be raw JSON.") from exc

    if not isinstance(payload, dict) or set(payload) != {"urls", "concurrency"}:
        raise ValueError('Request must contain exactly "urls" and "concurrency".')

    urls = payload["urls"]
    concurrency = payload["concurrency"]
    if not isinstance(urls, list) or not 1 <= len(urls) <= 10:
        raise ValueError("urls must be a list containing 1 to 10 URLs.")
    if any(not isinstance(url, str) for url in urls):
        raise ValueError("Every URL must be a string.")
    if isinstance(concurrency, bool) or not isinstance(concurrency, int) or not 1 <= concurrency <= 3:
        raise ValueError("concurrency must be an integer from 1 to 3.")
    return urls, concurrency


def main() -> int:
    urls, concurrency = parse_issue_request(os.environ.get("ISSUE_BODY", ""))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write("urls_json=" + json.dumps(urls, separators=(",", ":")) + chr(10))
        output.write("concurrency=" + str(concurrency) + chr(10))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
