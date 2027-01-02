from __future__ import annotations

import base64
import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import shazam_warc_recovery as recovery


class FakeResponse(io.BytesIO):
    def __init__(self, data: bytes, status: int, headers: dict[str, str]):
        super().__init__(data)
        self.status = status
        self.headers = headers

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def synthetic_warc() -> bytes:
    title = recovery.EXPECTED_TITLE
    words = " ".join(["exclusive production update"] * 70)
    html = (
        '<html><head><title>' + title + '</title>'
        '<meta name="author" content="Corbin Shanklin"></head>'
        '<body><article><h1>' + title + '</h1><p>' + words + '</p></article></body></html>'
    ).encode()
    http = (
        b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
        + f"Content-Length: {len(html)}\r\n\r\n".encode()
        + html
    )
    warc_header = (
        b"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: "
        + recovery.TARGET_URL.encode()
        + b"\r\nContent-Length: "
        + str(len(http)).encode()
        + b"\r\n\r\n"
    )
    return gzip.compress(warc_header + http + b"\r\n\r\n", mtime=0)


class ShazamWarcRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.private = X25519PrivateKey.generate()
        self.public_b64 = base64.b64encode(
            self.private.public_key().public_bytes(
                serialization.Encoding.Raw, serialization.PublicFormat.Raw
            )
        ).decode()
        self.compressed = synthetic_warc()
        self.offset = recovery.WARC_OFFSET
        self.length = recovery.WARC_LENGTH

    def fake_open(self, request, timeout=30):
        self.assertEqual(request.get_header("Range"), f"bytes={self.offset}-{self.offset + len(self.compressed) - 1}")
        self.assertEqual(request.get_header("Accept-encoding"), "identity")
        return FakeResponse(
            self.compressed,
            206,
            {"Content-Range": f"bytes {self.offset}-{self.offset + len(self.compressed) - 1}/999999999"},
        )

    def decrypt_envelope(self, encrypted: bytes) -> dict:
        self.assertTrue(encrypted.startswith(recovery.MAGIC))
        header_end = encrypted.find(b"\n", len(recovery.MAGIC))
        header_bytes = encrypted[len(recovery.MAGIC):header_end]
        header = json.loads(header_bytes)
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
        ephemeral = X25519PublicKey.from_public_bytes(base64.b64decode(header["ephemeral_public_key_b64"]))
        shared = self.private.exchange(ephemeral)
        salt = base64.b64decode(header["salt_b64"])
        nonce = base64.b64decode(header["nonce_b64"])
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt,
                   info=recovery.ENCRYPTION_INFO).derive(shared)
        plaintext = AESGCM(key).decrypt(nonce, encrypted[header_end + 1:], header_bytes)
        return json.loads(plaintext)

    def test_fetches_exact_range_and_writes_only_encrypted_payload(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(recovery, "urlopen", self.fake_open):
            manifest = recovery.recover(Path(tmp), self.public_b64, offset=self.offset, length=len(self.compressed))
            encrypted = (Path(tmp) / "shazam2-recovery.omega.enc").read_bytes()
            metadata = json.loads((Path(tmp) / "recovery-manifest.json").read_text())
            payload = self.decrypt_envelope(encrypted)
            self.assertEqual(manifest["status"], "RECOVERED — COMPLETE")
            self.assertTrue(metadata["title_verified"])
            self.assertTrue(metadata["byline_verified"])
            self.assertGreater(metadata["word_count"], 100)
            self.assertIn("article_text", payload)
            self.assertFalse((Path(tmp) / "article-body.txt").exists())
            self.assertNotIn(payload["article_text"].encode(), encrypted)

    def test_rejects_non_partial_http_response(self):
        with patch.object(recovery, "urlopen", return_value=FakeResponse(self.compressed, 200, {})):
            with self.assertRaisesRegex(ValueError, "Expected HTTP 206"):
                recovery.fetch_range("https://data.commoncrawl.org/test", self.offset, len(self.compressed))

    def test_rejects_wrong_content_range(self):
        with patch.object(recovery, "urlopen", return_value=FakeResponse(
            self.compressed, 206, {"Content-Range": "bytes 0-10/999999"}
        )):
            with self.assertRaisesRegex(ValueError, "Content-Range"):
                recovery.fetch_range("https://data.commoncrawl.org/test", self.offset, len(self.compressed))

    def test_rejects_wrong_byte_count(self):
        short = self.compressed[:-1]
        with patch.object(recovery, "urlopen", return_value=FakeResponse(
            short, 206, {"Content-Range": f"bytes {self.offset}-{self.offset + len(self.compressed) - 1}/999999"}
        )):
            with self.assertRaisesRegex(ValueError, "Expected"):
                recovery.fetch_range("https://data.commoncrawl.org/test", self.offset, len(self.compressed))


if __name__ == "__main__":
    unittest.main()
