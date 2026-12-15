#!/usr/bin/env python3
"""Decrypt an encrypted Illuminerdi WARC recovery artifact using its private key."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

MAGIC = b"OMEGA-ARCHIVE-ENC-1\n"
INFO = b"omega-illuminerdi-flight-05.3-shazam2-v1"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decrypt_artifact(encrypted_path: Path, private_key_path: Path, output_dir: Path) -> dict:
    raw = encrypted_path.read_bytes()
    if not raw.startswith(MAGIC):
        raise ValueError("Unrecognized encrypted archive format.")
    header_end = raw.find(b"\n", len(MAGIC))
    if header_end < 0:
        raise ValueError("Encrypted archive header is incomplete.")
    header_bytes = raw[len(MAGIC):header_end]
    header = json.loads(header_bytes.decode("utf-8"))
    ciphertext = raw[header_end + 1:]
    private_key = serialization.load_pem_private_key(private_key_path.read_bytes(), password=None)
    if not isinstance(private_key, X25519PrivateKey):
        raise ValueError("Private key is not an X25519 key.")
    ephemeral = X25519PrivateKey.from_private_bytes(b"\x00" * 32) if False else None
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
    ephemeral_public = X25519PublicKey.from_public_bytes(
        base64.b64decode(header["ephemeral_public_key_b64"], validate=True)
    )
    shared = private_key.exchange(ephemeral_public)
    salt = base64.b64decode(header["salt_b64"], validate=True)
    nonce = base64.b64decode(header["nonce_b64"], validate=True)
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=INFO).derive(shared)
    plaintext = AESGCM(key).decrypt(nonce, ciphertext, header_bytes)
    payload = json.loads(plaintext.decode("utf-8"))
    body = payload["article_text"].encode("utf-8")
    html = base64.b64decode(payload["original_html_base64"], validate=True)
    warc = base64.b64decode(payload["warc_record_base64"], validate=True)
    metadata = payload["metadata"]
    if sha256(body) != metadata["article_text_sha256"]:
        raise ValueError("Article text SHA-256 verification failed.")
    if sha256(html) != metadata["original_html_sha256"]:
        raise ValueError("Original HTML SHA-256 verification failed.")
    if sha256(warc) != metadata["warc_record_sha256"]:
        raise ValueError("WARC record SHA-256 verification failed.")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "shazam2-article-body.txt").write_bytes(body)
    (output_dir / "shazam2-original-html.html").write_bytes(html)
    (output_dir / "shazam2-original-record.warc").write_bytes(warc)
    (output_dir / "recovery-manifest.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "status": "DECRYPTED_AND_VERIFIED",
        "output_dir": str(output_dir),
        "word_count": metadata["word_count"],
        "article_text_sha256": metadata["article_text_sha256"],
        "original_html_sha256": metadata["original_html_sha256"],
        "warc_record_sha256": metadata["warc_record_sha256"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encrypted-file", required=True)
    parser.add_argument("--private-key", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    result = decrypt_artifact(Path(args.encrypted_file), Path(args.private_key), Path(args.output_dir))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
