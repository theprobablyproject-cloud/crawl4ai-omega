import unittest
from unittest.mock import patch

from crawler import validate_public_https_url


class URLSafetyTests(unittest.TestCase):
    def test_accepts_public_https_hostname(self):
        with patch("crawler.socket.getaddrinfo", return_value=[
            (2, 1, 6, "", ("93.184.216.34", 443))
        ]):
            self.assertEqual(
                validate_public_https_url("https://example.com/path#section"),
                "https://example.com/path",
            )

    def test_rejects_http(self):
        with self.assertRaises(ValueError):
            validate_public_https_url("http://example.com")

    def test_rejects_localhost(self):
        with self.assertRaises(ValueError):
            validate_public_https_url("https://localhost")

    def test_rejects_private_literal_ip(self):
        with self.assertRaises(ValueError):
            validate_public_https_url("https://127.0.0.1")

    def test_rejects_private_dns_result(self):
        with patch("crawler.socket.getaddrinfo", return_value=[
            (2, 1, 6, "", ("10.0.0.8", 443))
        ]):
            with self.assertRaises(ValueError):
                validate_public_https_url("https://internal.example")

    def test_rejects_mixed_public_and_private_dns_results(self):
        with patch("crawler.socket.getaddrinfo", return_value=[
            (2, 1, 6, "", ("93.184.216.34", 443)),
            (2, 1, 6, "", ("192.168.1.20", 443)),
        ]):
            with self.assertRaises(ValueError):
                validate_public_https_url("https://mixed.example")

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ValueError):
            validate_public_https_url("https://user:pass@example.com")

    def test_rejects_nonstandard_port(self):
        with self.assertRaises(ValueError):
            validate_public_https_url("https://example.com:8443")

    def test_rejects_unresolvable_hostname(self):
        with patch("crawler.socket.getaddrinfo", side_effect=__import__("socket").gaierror):
            with self.assertRaises(ValueError):
                validate_public_https_url("https://missing.example")


if __name__ == "__main__":
    unittest.main()
