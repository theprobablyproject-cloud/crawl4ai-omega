import pathlib
import unittest
from raw_byte_recovery import pages_hash, safe_relative_path, encoded_url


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


if __name__ == "__main__":
    unittest.main()
