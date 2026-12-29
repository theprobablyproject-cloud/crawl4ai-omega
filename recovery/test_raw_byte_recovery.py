import pathlib
import unittest
from raw_byte_recovery import pages_hash, safe_relative_path, encoded_url, response_diagnostics


class RecoveryVerifierTests(unittest.TestCase):
    def test_pages_hash_uses_extension_without_dot(self):
        value = pages_hash(b"hello omega", "nested/file.css")
        self.assertEqual(len(value), 32)
        self.assertEqual(value, pages_hash(b"hello omega", "file.css"))
        self.assertNotEqual(value, pages_hash(b"hello omega", "file.js"))

    def test_safe_path_accepts_root_relative_manifest_path(self):
        self.assertEqual(safe_relative_path("/assets/site.css").as_posix(), "assets/site.css")

    def test_safe_path_rejects_parent_traversal(self):
        for value in ("../secret", "/../../secret", "assets/../secret", "assets\\secret"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    safe_relative_path(value)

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


if __name__ == "__main__":
    unittest.main()
