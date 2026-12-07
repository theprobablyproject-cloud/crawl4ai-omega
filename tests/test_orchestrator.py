import json
import unittest
from unittest.mock import patch

from orchestrator import MAX_CONCURRENCY, MAX_URLS, choose_provider, parse_targets, run_batch


class OrchestratorInputTests(unittest.TestCase):
    def test_accepts_and_deduplicates_public_urls(self):
        with patch("orchestrator.validate_public_https_url", side_effect=lambda x: x):
            self.assertEqual(
                parse_targets('["https://example.com", "https://example.com"]'),
                ["https://example.com"],
            )

    def test_rejects_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_targets("not-json")

    def test_rejects_non_array(self):
        with self.assertRaises(ValueError):
            parse_targets('"https://example.com"')

    def test_rejects_empty_array(self):
        with self.assertRaises(ValueError):
            parse_targets("[]")

    def test_rejects_more_than_maximum(self):
        values = [f"https://site{i}.example" for i in range(MAX_URLS + 1)]
        with patch("orchestrator.validate_public_https_url", side_effect=lambda x: x):
            with self.assertRaises(ValueError):
                parse_targets(json.dumps(values))

    def test_rejects_non_string_items(self):
        with self.assertRaises(ValueError):
            parse_targets('["https://example.com", 42]')

    def test_routes_only_to_crawl4ai(self):
        self.assertEqual(choose_provider("https://example.com"), "crawl4ai")

    def test_concurrency_is_bounded(self):
        with self.assertRaises(ValueError):
            import asyncio
            asyncio.run(run_batch(["https://example.com"], MAX_CONCURRENCY + 1))


if __name__ == "__main__":
    unittest.main()
