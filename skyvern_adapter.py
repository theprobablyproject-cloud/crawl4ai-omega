"""Optional Skyvern local-browser adapter; no Skyvern Cloud or model calls.

Skyvern's local extra is AGPL-3.0. Keep this integration optional and isolated;
review licensing before distributing a combined application.
"""
from __future__ import annotations

ALLOWED_SMOKE_URL = "https://example.com"


def create_local_client():
    """Create an in-process local Skyvern client; never select Skyvern Cloud."""
    try:
        from skyvern import Skyvern
    except ImportError as exc:
        raise RuntimeError(
            "Skyvern is optional; install requirements-skyvern.txt explicitly."
        ) from exc
    return Skyvern.local()


async def run_local_browser_smoke(url: str = ALLOWED_SMOKE_URL) -> dict[str, str]:
    """Navigate one fixed allowlisted public test URL using local Chromium only."""
    if url != ALLOWED_SMOKE_URL:
        raise ValueError("Skyvern smoke test is restricted to https://example.com")
    client = create_local_client()
    browser = None
    try:
        browser = await client.launch_local_browser(headless=True)
        page = await browser.get_working_page()
        await page.goto(ALLOWED_SMOKE_URL, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        if title != "Example Domain":
            raise RuntimeError(f"Unexpected smoke-test page title: {title!r}")
        return {"status": "ok", "title": title}
    finally:
        if browser is not None:
            await browser.close()
        close = getattr(client, "aclose", None)
        if close is not None:
            await close()
