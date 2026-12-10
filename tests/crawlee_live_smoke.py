"""Manually scoped CI smoke test against one public, static page."""
from __future__ import annotations

import asyncio

from crawlee_adapter import crawl_one_with_crawlee


async def main() -> None:
    content = await crawl_one_with_crawlee("https://example.com/")
    if "Example Domain" not in content:
        raise SystemExit("Crawlee smoke test did not return the expected page title.")
    print("CRAWLEE_LIVE_SMOKE_OK")


if __name__ == "__main__":
    asyncio.run(main())
