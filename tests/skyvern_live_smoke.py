"""One bounded Skyvern local Chromium navigation; no LLM or cloud API calls."""
from __future__ import annotations

import asyncio

from skyvern_adapter import run_local_browser_smoke


async def main() -> None:
    result = await run_local_browser_smoke()
    if result != {"status": "ok", "title": "Example Domain"}:
        raise RuntimeError(f"Skyvern local browser smoke failed: {result!r}")
    print("SKYVERN_LOCAL_CHROMIUM_NAVIGATION_OK")


if __name__ == "__main__":
    asyncio.run(main())
