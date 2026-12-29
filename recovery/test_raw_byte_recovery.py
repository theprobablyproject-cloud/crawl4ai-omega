import pathlib
import unittest
from raw_byte_recovery import pages_hash, verification_hash, safe_relative_path, encoded_url, request_candidates, response_diagnostics, resolve_verified_bytes


class RecoveryVerifierTests(unittest.TestCase):
    def test_pages_hash_uses_extension_without_dot(self):
        value = pages_hash(b"hello omega", "nested/file.css")
        self.assertEqual(len(value), 32)
        self.assertEqual(value, pages_hash(b"hello omega", "file.css"))
        self.assertNotEqual(value, pages_hash(b"hello omega", "file.js"))

    def test_explicit_legacy_raw_hash_mode_matches_exact_bytes(self):
        from blake3 import blake3
        data = b"legacy fixture bytes"
        expected = blake3(data).hexdigest()[:32]
        self.assertEqual(verification_hash(data, "legacy.css", "blake3_raw_bytes_legacy"), expected)
        self.assertNotEqual(verification_hash(data, "legacy.css"), expected)

    def test_unknown_hash_mode_fails_closed(self):
        with self.assertRaises(ValueError):
            verification_hash(b"fixture", "file.css", "unknown-mode")

    def test_safe_path_accepts_root_relative_manifest_path(self):
        self.assertEqual(safe_relative_path("/assets/site.css").as_posix(), "assets/site.css")

    def test_safe_path_rejects_parent_traversal(self):
        for value in ("../secret", "/../../secret", "assets/../secret", "assets\\secret"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    safe_relative_path(value)

    def test_request_candidates_include_encoded_route_probes(self):
        html = request_candidates("https://example.test/image-vault.html", "image-vault.html")
        methods = {x[2] for x in html}
        self.assertIn("GET/encoded-dot-html", methods)
        self.assertIn("GET/encoded-first-path-character", methods)
        css = request_candidates("https://example.test/assets/site.css", "assets/site.css")
        self.assertIn("GET/encoded-extension-character", {x[2] for x in css})

    def test_encoded_url_preserves_path_segments(self):
        path = pathlib.PurePosixPath("assets/a file.css")
        self.assertEqual(
            encoded_url("https://example.pages.dev", path),
            "https://example.pages.dev/assets/a%20file.css",
        )


    def test_etag_is_not_substituted_for_body_hash(self):
        expected = "a" * 32
        result = response_diagnostics(
            expected,
            "b" * 32,
            {"etag": f'"{expected}"', "final_url": "https://example.test/page"},
            "https://example.test/page",
        )
        self.assertTrue(result["etag_matches_expected_pages_key"])
        self.assertFalse(result["body_hash_matches_expected_pages_key"])
        self.assertTrue(result["etag_body_hash_disagreement"])

    def test_clean_url_redirect_is_recorded(self):
        result = response_diagnostics(
            "a" * 32,
            "b" * 32,
            {"etag": None, "final_url": "https://example.test/about"},
            "https://example.test/about.html",
        )
        self.assertTrue(result["redirected_path"])
        self.assertFalse(result["etag_matches_expected_pages_key"])

    def test_official_blake3_vectors(self):
        import json
        import urllib.request
        from blake3 import blake3

        url = "https://raw.githubusercontent.com/BLAKE3-team/BLAKE3/master/test_vectors/test_vectors.json"
        with urllib.request.urlopen(url, timeout=30) as response:
            vectors = json.loads(response.read().decode("utf-8"))
        self.assertEqual(len(vectors["cases"]), 35)
        for case in vectors["cases"]:
            with self.subTest(input_len=case["input_len"]):
                source = bytes(i % 251 for i in range(case["input_len"]))
                observed = blake3(source).digest(length=131).hex()
                self.assertEqual(observed, case["hash"])


    def test_etag_match_cannot_accept_mismatched_body(self):
        expected = pages_hash(b"original source bytes", "file.css")
        transformed = b"transformed response bytes"

        def fake_fetcher(url, headers):
            return transformed, {
                "status": 200,
                "requested_url": url,
                "final_url": url,
                "content_type": "text/css",
                "etag": f'"{expected}"',
                "bytes": len(transformed),
            }

        data, winner, attempts = resolve_verified_bytes(
            pathlib.PurePosixPath("file.css"),
            expected,
            [("fixture", "https://example.test")],
            fetcher=fake_fetcher,
        )
        self.assertIsNone(data)
        self.assertEqual(winner, {})
        self.assertTrue(all(attempt["etag_matches_expected_pages_key"] for attempt in attempts))
        self.assertTrue(all(not attempt["match"] for attempt in attempts))
        self.assertTrue(all(attempt["verification_basis"] == "unverified-response-body" for attempt in attempts))


if __name__ == "__main__":
    unittest.main()
