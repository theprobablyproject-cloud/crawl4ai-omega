"""Optional, single-page Crawlee fallback for Omega's public crawler.

This adapter is deliberately not wired into orchestrator routing. It is an
independent, opt-in engine and imports Crawlee only when invoked. It reuses
the existing public-HTTPS preflight and does not expand links.
"""
from __future__ import annotations

from datetime import timedelta

from crawler import validate_public_https_url


async def crawl_one_with_crawlee(url: str) -> str:
    """Fetch one validated public HTTPS page with Crawlee's HTTP crawler."""
    safe_url = validate_public_https_url(url)

    # Optional dependency: keep the existing Crawl4AI-only install path intact.
    try:
        from crawlee.crawlers import BeautifulSoupCrawler
    except ImportError as exc:
        raise RuntimeError(
            "Crawlee is optional and is not installed; install it explicitly "
            "with 'python -m pip install -r requirements-crawlee.txt'."
        ) from exc

    extracted: list[str] = []
    crawler = BeautifulSoupCrawler(
        max_requests_per_crawl=1,
        max_request_retries=0,
        max_session_rotations=0,
        use_session_pool=False,
        retry_on_blocked=False,
        navigation_timeout=timedelta(seconds=15),
        respect_robots_txt_file=True,
    )

    @crawler.router.default_handler
    async def handle_page(context) -> None:
        title = ""
        if context.soup.title and context.soup.title.string:
            title = context.soup.title.string.strip()
        body = context.soup.get_text(" ", strip=True)
        if not body:
            raise RuntimeError("Crawlee returned an empty page.")
        extracted.append(f"# {title}\n\n{body}" if title else body)

    await crawler.run([safe_url])

    if not extracted:
        raise RuntimeError("Crawlee completed without returning page content.")
    return extracted[0][:12000]
