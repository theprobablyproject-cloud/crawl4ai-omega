"""Optional Browser Use local-browser adapter; never defaults to hosted cloud.

The adapter deliberately starts only a local Chromium browser. LLM inference is
not invoked here; a user must separately configure a local model (for example,
Ollama) or explicitly authorize a paid/hosted model provider.
"""
from __future__ import annotations


def create_local_browser():
    """Create a local-only Browser Use browser with an example.com allowlist."""
    try:
        from browser_use import Browser
    except ImportError as exc:
        raise RuntimeError(
            "Browser Use is optional; install requirements-browser-use.txt explicitly."
        ) from exc
    return Browser("chromium", allowed_domains=["example.com"], block_ip_addresses=True)


async def start_local_browser():
    """Start and stop a fresh local Chromium session without cloud/API calls."""
    browser = create_local_browser()
    try:
        return await browser.start()
    finally:
        await browser.stop()
