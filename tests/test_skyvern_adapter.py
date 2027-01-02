"""Offline contract tests for the optional Skyvern local adapter."""
from __future__ import annotations

import asyncio
import sys
import types
import unittest
from unittest.mock import patch

import skyvern_adapter


class FakePage:
    async def goto(self, url, **kwargs):
        self.url = url
        self.options = kwargs

    async def title(self):
        return "Example Domain"


class FakeBrowser:
    def __init__(self):
        self.page = FakePage()
        self.closed = False

    async def get_working_page(self):
        return self.page

    async def close(self):
        self.closed = True


class FakeClient:
    def __init__(self):
        self.browser = FakeBrowser()
        self.closed = False

    async def launch_local_browser(self, **kwargs):
        self.launch_options = kwargs
        return self.browser

    async def aclose(self):
        self.closed = True


class SkyvernAdapterTests(unittest.TestCase):
    def test_cloud_or_non_allowlisted_target_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "restricted"):
            asyncio.run(skyvern_adapter.run_local_browser_smoke("https://example.org"))

    def test_uses_local_client_and_closes_browser(self):
        fake = FakeClient()
        package = types.ModuleType("skyvern")
        package.Skyvern = types.SimpleNamespace(local=lambda: fake)
        with patch.dict(sys.modules, {"skyvern": package}):
            result = asyncio.run(skyvern_adapter.run_local_browser_smoke())
        self.assertEqual(result, {"status": "ok", "title": "Example Domain"})
        self.assertEqual(fake.launch_options, {"headless": True})
        self.assertEqual(fake.browser.page.url, "https://example.com")
        self.assertTrue(fake.browser.closed)
        self.assertTrue(fake.closed)

    def test_missing_optional_dependency_is_clear(self):
        with patch.dict(sys.modules, {"skyvern": None}):
            with self.assertRaisesRegex(RuntimeError, "Skyvern is optional"):
                skyvern_adapter.create_local_client()


if __name__ == "__main__":
    unittest.main()
