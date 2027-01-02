"""Offline contract tests for the Browser Use adapter; no network or LLM calls."""
from __future__ import annotations

import asyncio
import sys
import types
import unittest
from unittest.mock import patch

import browser_use_adapter


class FakeBrowser:
    def __init__(self, mode, **kwargs):
        self.mode = mode
        self.options = kwargs
        self.started = False
        self.stopped = False

    async def start(self):
        self.started = True
        return {"status": "started-local"}

    async def stop(self):
        self.stopped = True


class BrowserUseAdapterTests(unittest.TestCase):
    def test_local_mode_and_domain_allowlist(self):
        fake = FakeBrowser("chromium")
        package = types.ModuleType("browser_use")
        package.Browser = lambda mode, **kwargs: self._factory(fake, mode, **kwargs)
        with patch.dict(sys.modules, {"browser_use": package}):
            browser = browser_use_adapter.create_local_browser()
        self.assertEqual(browser.mode, "chromium")
        self.assertEqual(browser.options["allowed_domains"], ["example.com"])
        self.assertTrue(browser.options["block_ip_addresses"])

    @staticmethod
    def _factory(fake, mode, **kwargs):
        fake.mode, fake.options = mode, kwargs
        return fake

    def test_start_and_stop_lifecycle(self):
        fake = FakeBrowser("chromium")
        package = types.ModuleType("browser_use")
        package.Browser = lambda mode, **kwargs: fake
        with patch.dict(sys.modules, {"browser_use": package}):
            result = asyncio.run(browser_use_adapter.start_local_browser())
        self.assertEqual(result["status"], "started-local")
        self.assertTrue(fake.started)
        self.assertTrue(fake.stopped)

    def test_missing_optional_dependency_is_clear(self):
        with patch.dict(sys.modules, {"browser_use": None}):
            with self.assertRaisesRegex(RuntimeError, "Browser Use is optional"):
                browser_use_adapter.create_local_browser()


if __name__ == "__main__":
    unittest.main()
