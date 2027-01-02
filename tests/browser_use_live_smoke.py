"""One bounded real local Chromium start/stop; no hosted browser or LLM calls."""
from __future__ import annotations

import asyncio

from browser_use_adapter import start_local_browser


async def main() -> None:
    result = await start_local_browser()
    if not isinstance(result, dict):
        raise RuntimeError("Browser Use did not return a browser-start result.")
    print("BROWSER_USE_LOCAL_CHROMIUM_OK")


if __name__ == "__main__":
    asyncio.run(main())
