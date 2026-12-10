"""Offline tests for the optional Crawlee adapter; no network or API calls."""
from __future__ import annotations

import asyncio
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import crawlee_adapter


class FakeCrawler:
    def __init__(self, max_requests_per_crawl: int):
        self.max_requests_per_crawl = max_requests_per_crawl
        self.router = SimpleNamespace(default_handler=self._register)
        self.handler = None
        self.urls = []

    def _register(self, handler):
        self.handler = handler
        return handler

    async def run(self, urls):
        self.urls = urls
        soup = SimpleNamespace(
            title=SimpleNamespace(string="Example Domain"),
            get_text=lambda separator, strip: "Example page body",
        )
        await self.handler(SimpleNamespace(
            request=SimpleNamespace(url=urls[0]),
            soup=soup,
        ))


class CrawleeAdapterTests(unittest.TestCase):
    def _install_fake_crawlee(self, crawler_instance):
        package = types.ModuleType("crawlee")
        crawlers = types.ModuleType("crawlee.crawlers")
        crawlers.BeautifulSoupCrawler = lambda **kwargs: crawler_instance
        package.crawlers = crawlers
        return patch.dict(sys.modules, {
            "crawlee": package,
            "crawlee.crawlers": crawlers,
        })

    def test_single_page_result_and_bound(self):
        fake = FakeCrawler(max_requests_per_crawl=1)
        with self._install_fake_crawlee(fake), patch.object(
            crawlee_adapter, "validate_public_https_url",
            return_value="https://example.com/",
        ):
            result = asyncio.run(
                crawlee_adapter.crawl_one_with_crawlee("https://example.com/")
            )
        self.assertEqual(fake.max_requests_per_crawl, 1)
        self.assertEqual(fake.urls, ["https://example.com/"])
        self.assertIn("Example Domain", result)
        self.assertIn("Example page body", result)

    def test_rejects_url_before_import_or_run(self):
        with patch.object(
            crawlee_adapter, "validate_public_https_url",
            side_effect=ValueError("unsafe URL"),
        ):
            with self.assertRaisesRegex(ValueError, "unsafe URL"):
                asyncio.run(
                    crawlee_adapter.crawl_one_with_crawlee("http://localhost")
                )

    def test_missing_optional_dependency_is_clear(self):
        with patch.dict(sys.modules, {"crawlee": None, "crawlee.crawlers": None}):
            with patch.object(
                crawlee_adapter, "validate_public_https_url",
                return_value="https://example.com/",
            ):
                with self.assertRaisesRegex(RuntimeError, "Crawlee is optional"):
                    asyncio.run(
                        crawlee_adapter.crawl_one_with_crawlee("https://example.com/")
                    )


if __name__ == "__main__":
    unittest.main()
