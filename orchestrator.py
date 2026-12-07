"""Bounded, multi-URL orchestration for the public Crawl4AI runner.

This first deployment deliberately routes only to the self-hosted Crawl4AI
engine. Hosted providers (Tavily, Exa, TinyFish) are not called from this
workflow because their account billing and credentials are not configured
here. Provider routing is explicit so future adapters cannot be enabled
implicitly.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from crawler import crawl_one, validate_public_https_url

MAX_URLS = 10
MAX_CONCURRENCY = 3
MAX_CHARS_PER_PAGE = 8000


def parse_targets(raw: str) -> list[str]:
    """Parse a JSON array of public HTTPS URLs, validate and deduplicate it."""
    try:
        values = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("urls_json must be a valid JSON array.") from exc
    if not isinstance(values, list) or not values:
        raise ValueError("Provide a non-empty JSON array of URLs.")
    if len(values) > MAX_URLS:
        raise ValueError(f"At most {MAX_URLS} URLs are allowed per run.")

    targets: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            raise ValueError("Every URL must be a string.")
        safe = validate_public_https_url(value)
        if safe not in seen:
            seen.add(safe)
            targets.append(safe)
    if not targets:
        raise ValueError("No unique URLs remain after deduplication.")
    return targets


def choose_provider(_url: str) -> str:
    """Return the only provider permitted in the current no-spend deployment."""
    return "crawl4ai"


async def run_batch(urls: list[str], concurrency: int = MAX_CONCURRENCY) -> dict[str, Any]:
    if not 1 <= concurrency <= MAX_CONCURRENCY:
        raise ValueError(f"Concurrency must be between 1 and {MAX_CONCURRENCY}.")
    semaphore = asyncio.Semaphore(concurrency)

    async def run_one(url: str) -> dict[str, Any]:
        provider = choose_provider(url)
        async with semaphore:
            try:
                markdown = await crawl_one(url)
                return {
                    "url": url,
                    "provider": provider,
                    "status": "success",
                    "content": markdown[:MAX_CHARS_PER_PAGE],
                    "truncated": len(markdown) > MAX_CHARS_PER_PAGE,
                }
            except Exception as exc:  # isolate one target's failure from the batch
                return {
                    "url": url,
                    "provider": provider,
                    "status": "failed",
                    "error": f"{type(exc).__name__}: {exc}"[:1000],
                }

    results = await asyncio.gather(*(run_one(url) for url in urls))
    succeeded = sum(item["status"] == "success" for item in results)
    return {
        "orchestrator": "omega-crawler-orchestrator",
        "version": "0.1.0",
        "provider_policy": "crawl4ai-only-no-paid-connectors",
        "requested": len(urls),
        "succeeded": succeeded,
        "failed": len(results) - succeeded,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded public-URL crawl batch.")
    parser.add_argument("--urls-json", required=True, help="JSON array of public HTTPS URLs")
    parser.add_argument("--concurrency", type=int, default=MAX_CONCURRENCY)
    args = parser.parse_args()

    try:
        urls = parse_targets(args.urls_json)
        report = asyncio.run(run_batch(urls, args.concurrency))
    except Exception as exc:
        print(json.dumps({
            "orchestrator": "omega-crawler-orchestrator",
            "status": "rejected",
            "error": f"{type(exc).__name__}: {exc}",
        }, indent=2))
        return 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
