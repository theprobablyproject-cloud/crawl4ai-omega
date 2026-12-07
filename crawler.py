"""Single-page Crawl4AI runner with conservative URL preflight checks."""
from __future__ import annotations

import argparse
import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit


def validate_public_https_url(url: str) -> str:
    """Return normalized URL or raise ValueError for unsafe destinations."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("A non-empty URL is required.")

    candidate = url.strip()
    parsed = urlsplit(candidate)

    if parsed.scheme.lower() != "https":
        raise ValueError("Only HTTPS URLs are accepted.")
    if not parsed.hostname:
        raise ValueError("URL must include a hostname.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URLs containing embedded credentials are not accepted.")
    if parsed.port not in (None, 443):
        raise ValueError("Only the standard HTTPS port is accepted.")

    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
        raise ValueError("Localhost destinations are not accepted.")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    if ip is not None:
        if not ip.is_global:
            raise ValueError("The destination IP is not globally routable.")
    else:
        try:
            records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ValueError("Hostname could not be resolved.") from exc

        addresses = {record[4][0].split("%", 1)[0] for record in records}
        if not addresses:
            raise ValueError("Hostname returned no addresses.")
        for address in addresses:
            try:
                parsed_ip = ipaddress.ip_address(address)
            except ValueError as exc:
                raise ValueError("Hostname returned an invalid IP address.") from exc
            if not parsed_ip.is_global:
                raise ValueError("Hostname resolves to a non-public IP address.")

    # Strip fragments; they are client-side only and irrelevant to the request.
    return candidate.split("#", 1)[0]


async def crawl_one(url: str) -> str:
    safe_url = validate_public_https_url(url)
    # Import at execution time so the URL-safety suite can run without
    # installing a browser stack.
    from crawl4ai import AsyncWebCrawler, CacheMode, CrawlerRunConfig

    config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        page_timeout=15000,
        word_count_threshold=1,
        exclude_external_links=True,
        exclude_external_images=True,
        scan_full_page=False,
    )
    async with AsyncWebCrawler(verbose=False) as crawler:
        result = await crawler.arun(url=safe_url, config=config)
    if not result.success:
        raise RuntimeError(f"Crawl failed: {result.error_message or 'unknown error'}")
    markdown = result.markdown or ""
    if not markdown.strip():
        raise RuntimeError("Crawl completed but returned no Markdown content.")
    return markdown[:12000]


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl one public HTTPS page.")
    parser.add_argument("--url", required=True, help="One public HTTPS URL")
    args = parser.parse_args()

    try:
        markdown = asyncio.run(crawl_one(args.url))
    except Exception as exc:  # surfaced as a concise workflow failure
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 1

    print("CRAWL_OK")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
