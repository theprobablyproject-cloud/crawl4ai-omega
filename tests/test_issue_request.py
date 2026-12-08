import json
import unittest

from issue_request import parse_issue_request


class IssueRequestTests(unittest.TestCase):
    def test_accepts_valid_request(self):
        urls, concurrency = parse_issue_request(json.dumps({
            "urls": ["https://example.com", "https://www.iana.org/domains/reserved"],
            "concurrency": 2,
        }))
        self.assertEqual(urls, ["https://example.com", "https://www.iana.org/domains/reserved"])
        self.assertEqual(concurrency, 2)

    def test_rejects_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_issue_request("not-json")

    def test_rejects_extra_or_missing_keys(self):
        with self.assertRaises(ValueError):
            parse_issue_request('{"urls":["https://example.com"],"concurrency":2,"extra":true}')
        with self.assertRaises(ValueError):
            parse_issue_request('{"urls":["https://example.com"]}')

    def test_rejects_empty_or_oversized_url_list(self):
        with self.assertRaises(ValueError):
            parse_issue_request('{"urls":[],"concurrency":2}')
        oversized = [f"https://site{i}.example" for i in range(11)]
        with self.assertRaises(ValueError):
            parse_issue_request(json.dumps({"urls": oversized, "concurrency": 2}))

    def test_rejects_non_string_url(self):
        with self.assertRaises(ValueError):
            parse_issue_request('{"urls":["https://example.com",42],"concurrency":2}')

    def test_rejects_boolean_concurrency(self):
        with self.assertRaises(ValueError):
            parse_issue_request('{"urls":["https://example.com"],"concurrency":true}')

    def test_rejects_concurrency_outside_range(self):
        for value in (0, 4):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_issue_request(json.dumps({"urls": ["https://example.com"], "concurrency": value}))


if __name__ == "__main__":
    unittest.main()
