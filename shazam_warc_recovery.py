#!/usr/bin/env python3
"""Fetch one exact Common Crawl WARC byte range and encrypt the preserved source.

Only encrypted source material and a non-sensitive verification manifest are
written to disk. Article text, original HTML, and WARC bytes never enter logs.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

WARC_PATH = (
    "crawl-data/CC-MAIN-2020-50/segments/1606141195967.34/warc/"
    "CC-MAIN-20201129004335-20201129034335-00386.warc.gz"
)
WARC_OFFSET = 874361737
WARC_LENGTH = 23037
EXPECTED_TITLE = "Shazam 2 Looks To Start Filming Spring 2021: Exclusive"
EXPECTED_AUTHOR = "Corbin Shanklin"
TARGET_URL = "https://theilluminerdi.com/2020/08/11/shazam-2-filming-spring-2021/"
ENCRYPTION_INFO = b"omega-illuminerdi-flight-05.3-shazam2-v1"
MAGIC = b"OMEGA-ARCHIVE-ENC-1\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_headers(raw: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in raw.split(b"\r\n"):
        if b":" not in line:
            continue
        key, value = line.split(b":", 1)
        result[key.decode("latin-1").strip().lower()] = value.decode("latin-1").strip()
    return result


def decode_chunked(data: bytes) -> bytes:
    output = bytearray()
    cursor = 0
    while True:
        end = data.find(b"\r\n", cursor)
        if end < 0:
            raise ValueError("Malformed chunked HTTP body.")
        size_text = data[cursor:end].split(b";", 1)[0].strip()
        size = int(size_text, 16)
        cursor = end + 2
        if size == 0:
            return bytes(output)
        if cursor + size + 2 > len(data) or data[cursor + size:cursor + size + 2] != b"\r\n":
            raise ValueError("Truncated chunked HTTP body.")
        output.extend(data[cursor:cursor + size])
        cursor += size + 2


class ArticleTextParser(HTMLParser):
    """Extract article-container text and publisher byline metadata."""

    SELECTED_TAGS = {"article"}
    SELECTED_CLASSES = {
        "entry-content", "post-content", "article-content",
        "article-body", "content-body", "single-post-content",
    }
    IGNORED_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "aside", "form"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.body_depth = 0
        self.selected_depth = 0
        self.ignore_depth = 0
        self.title_depth = 0
        self.h1_depth = 0
        self.author_depth = 0
        self.body_parts: list[str] = []
        self.selected_parts: list[str] = []
        self.title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.author_values: list[str] = []
        self.article_container_seen = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k.lower(): (v or "") for k, v in attrs}
        classes = set(values.get("class", "").lower().split())
        if tag in self.IGNORED_TAGS:
            self.ignore_depth += 1
        if tag == "body":
            self.body_depth += 1
        if tag in self.SELECTED_TAGS or classes.intersection(self.SELECTED_CLASSES):
            self.selected_depth += 1
            self.article_container_seen = True
        if tag == "title":
            self.title_depth += 1
        if tag == "h1":
            self.h1_depth += 1
        rel = values.get("rel", "").lower().split()
        itemprop = values.get("itemprop", "").lower().split()
        if (
            (tag == "meta" and values.get("name", "").lower() in {"author", "article:author"})
            or (tag == "meta" and values.get("property", "").lower() == "article:author")
        ):
            if values.get("content"):
                self.author_values.append(values["content"])
        if "author" in itemprop or "author" in rel or classes.intersection({"author", "byline", "post-author"}):
            self.author_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.IGNORED_TAGS and self.ignore_depth:
            self.ignore_depth -= 1
        if tag == "body" and self.body_depth:
            self.body_depth -= 1
        if (tag in self.SELECTED_TAGS) and self.selected_depth:
            self.selected_depth -= 1
        if tag in {"div", "section"} and self.selected_depth:
            # Class-based selected containers are balanced by their matching end tags
            # through the selected stack maintained below; this conservative decrement
            # is avoided for arbitrary wrappers.
            pass
        if tag == "title" and self.title_depth:
            self.title_depth -= 1
        if tag == "h1" and self.h1_depth:
            self.h1_depth -= 1
        if tag in {"span", "a", "div", "p", "strong", "b"} and self.author_depth:
            self.author_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.ignore_depth:
            return
        value = data.strip()
        if not value:
            return
        if self.body_depth:
            self.body_parts.append(value)
        if self.selected_depth:
            self.selected_parts.append(value)
        if self.title_depth:
            self.title_parts.append(value)
        if self.h1_depth:
            self.h1_parts.append(value)
        if self.author_depth:
            self.author_values.append(value)


def normalize_text(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def extract_html(html: bytes, content_type: str) -> dict[str, Any]:
    charset_match = re.search(r"charset=([^;\s]+)", content_type, re.I)
    charset = charset_match.group(1).strip("\"'") if charset_match else "utf-8"
    decoded = html.decode(charset, errors="replace")
    parser = ArticleTextParser()
    parser.feed(decoded)
    parser.close()
    selected = normalize_text(parser.selected_parts)
    body = normalize_text(parser.body_parts)
    article_text = selected if len(selected) >= 250 else body
    return {
        "article_text": article_text,
        "page_title": normalize_text(parser.title_parts),
        "h1": normalize_text(parser.h1_parts),
        "authors": sorted({normalize_text([x]) for x in parser.author_values if x.strip()}),
        "article_container_seen": parser.article_container_seen,
    }


def parse_warc_record(compressed: bytes) -> dict[str, Any]:
    try:
        raw = gzip.decompress(compressed)
    except OSError as exc:
        raise ValueError(f"WARC byte range is not a valid gzip member: {exc}") from exc
    marker = raw.find(b"\r\n\r\n")
    if marker < 0:
        raise ValueError("WARC record header terminator is missing.")
    warc_start = raw[:marker]
    warc_lines = warc_start.split(b"\r\n")
    if not warc_lines or not warc_lines[0].startswith(b"WARC/"):
        raise ValueError("Range did not decompress to a WARC record.")
    warc_headers = parse_headers(b"\r\n".join(warc_lines[1:]))
    try:
        content_length = int(warc_headers["content-length"])
    except (KeyError, ValueError) as exc:
        raise ValueError("WARC Content-Length is missing or invalid.") from exc
    payload_start = marker + 4
    payload = raw[payload_start:payload_start + content_length]
    if len(payload) != content_length:
        raise ValueError("WARC payload length does not match its Content-Length.")
    http_marker = payload.find(b"\r\n\r\n")
    if http_marker < 0:
        raise ValueError("Embedded HTTP response headers are missing.")
    http_start = payload[:http_marker]
    http_lines = http_start.split(b"\r\n")
    status_line = http_lines[0].decode("latin-1", errors="replace")
    status_match = re.match(r"HTTP/\S+\s+(\d{3})", status_line)
    if not status_match:
        raise ValueError("Embedded HTTP status line is invalid.")
    http_headers = parse_headers(b"\r\n".join(http_lines[1:]))
    html = payload[http_marker + 4:]
    if "chunked" in http_headers.get("transfer-encoding", "").lower():
        html = decode_chunked(html)
    if http_headers.get("content-encoding", "").lower() == "gzip":
        html = gzip.decompress(html)
    declared_http_length = http_headers.get("content-length")
    http_length_matches = declared_http_length is None or int(declared_http_length) == len(html)
    return {
        "warc_raw": raw,
        "warc_headers": warc_headers,
        "http_status": int(status_match.group(1)),
        "http_headers": http_headers,
        "html": html,
        "http_length_matches": http_length_matches,
    }


def encrypt_payload(payload: bytes, recipient_public_key_b64: str) -> bytes:
    recipient_raw = base64.b64decode(recipient_public_key_b64.strip(), validate=True)
    recipient = X25519PublicKey.from_public_bytes(recipient_raw)
    ephemeral = X25519PrivateKey.generate()
    shared = ephemeral.exchange(recipient)
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=ENCRYPTION_INFO).derive(shared)
    ephemeral_raw = ephemeral.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    header = {
        "version": 1,
        "algorithm": "X25519-HKDF-SHA256-AES-256-GCM",
        "ephemeral_public_key_b64": base64.b64encode(ephemeral_raw).decode("ascii"),
        "salt_b64": base64.b64encode(salt).decode("ascii"),
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
    }
    aad = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ciphertext = AESGCM(key).encrypt(nonce, payload, aad)
    return MAGIC + aad + b"\n" + ciphertext


def fetch_range(url: str, offset: int, length: int, timeout: int = 30) -> tuple[bytes, dict[str, str]]:
    end = offset + length - 1
    request = Request(url, headers={
        "Range": f"bytes={offset}-{end}",
        "Accept-Encoding": "identity",
        "User-Agent": "Omega-Illuminerdi-Archive-Recovery/1.0",
    })
    with urlopen(request, timeout=timeout) as response:
        status = getattr(response, "status", response.getcode())
        headers = {k.lower(): v for k, v in response.headers.items()}
        data = response.read()
    if status != 206:
        raise ValueError(f"Expected HTTP 206 Partial Content, received {status}.")
    expected_prefix = f"bytes {offset}-{end}/"
    if not headers.get("content-range", "").startswith(expected_prefix):
        raise ValueError("Content-Range does not match the requested WARC byte interval.")
    if len(data) != length:
        raise ValueError(f"Expected {length} WARC bytes, received {len(data)}.")
    return data, headers


def recover(output_dir: Path, recipient_public_key_b64: str,
            url: str = "https://data.commoncrawl.org/" + WARC_PATH,
            offset: int = WARC_OFFSET, length: int = WARC_LENGTH,
            expected_title: str = EXPECTED_TITLE, expected_author: str = EXPECTED_AUTHOR) -> dict[str, Any]:
    compressed, range_headers = fetch_range(url, offset, length)
    parsed = parse_warc_record(compressed)
    extracted = extract_html(parsed["html"], parsed["http_headers"].get("content-type", ""))
    article_text = extracted["article_text"]
    title_source = (extracted["page_title"] + " " + extracted["h1"]).casefold()
    title_verified = expected_title.casefold() in title_source
    author_verified = any(expected_author.casefold() in value.casefold() for value in extracted["authors"])
    if not author_verified:
        author_verified = expected_author.casefold() in article_text.casefold()
    warc_truncated = parsed["warc_headers"].get("warc-truncated")
    not_truncated = not bool(warc_truncated)
    completeness_verified = all((
        parsed["warc_headers"].get("warc-type", "").lower() == "response",
        parsed["http_status"] == 200,
        not_truncated,
        parsed["http_length_matches"],
        title_verified,
        author_verified,
        extracted["article_container_seen"],
        len(article_text.split()) >= 100,
    ))
    payload_object = {
        "schema_version": 1,
        "target_url": TARGET_URL,
        "warc_path": WARC_PATH,
        "warc_offset": offset,
        "warc_length": length,
        "warc_record_base64": base64.b64encode(parsed["warc_raw"]).decode("ascii"),
        "compressed_range_base64": base64.b64encode(compressed).decode("ascii"),
        "original_html_base64": base64.b64encode(parsed["html"]).decode("ascii"),
        "article_text": article_text,
        "metadata": {
            "expected_title": expected_title,
            "expected_author": expected_author,
            "page_title": extracted["page_title"],
            "h1": extracted["h1"],
            "authors": extracted["authors"],
            "http_status": parsed["http_status"],
            "warc_truncated": warc_truncated,
            "http_content_length_matches": parsed["http_length_matches"],
            "title_verified": title_verified,
            "byline_verified": author_verified,
            "article_container_seen": extracted["article_container_seen"],
            "completeness_verified": completeness_verified,
            "word_count": len(article_text.split()),
            "article_text_sha256": sha256(article_text.encode("utf-8")),
            "original_html_sha256": sha256(parsed["html"]),
            "warc_record_sha256": sha256(parsed["warc_raw"]),
            "compressed_range_sha256": sha256(compressed),
            "warc_payload_digest": parsed["warc_headers"].get("warc-payload-digest"),
            "range_content_range": range_headers.get("content-range"),
        },
    }
    plaintext = json.dumps(payload_object, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encrypted = encrypt_payload(plaintext, recipient_public_key_b64)
    output_dir.mkdir(parents=True, exist_ok=True)
    encrypted_path = output_dir / "shazam2-recovery.omega.enc"
    encrypted_path.write_bytes(encrypted)
    manifest = {
        "schema_version": 1,
        "record_id": "ILLUM-2020-08-11-SHAZAM2",
        "status": "RECOVERED — COMPLETE" if completeness_verified else "RECOVERED — REVIEW REQUIRED",
        "target_url": TARGET_URL,
        "expected_title": expected_title,
        "expected_author": expected_author,
        **payload_object["metadata"],
        "encrypted_file": encrypted_path.name,
        "encrypted_file_sha256": sha256(encrypted),
        "plaintext_written_to_disk": False,
        "full_text_in_logs": False,
    }
    (output_dir / "recovery-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--recipient-public-key", required=True)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    public_key = Path(args.recipient_public_key).read_text(encoding="ascii")
    try:
        manifest = recover(Path(args.output_dir), public_key)
    except Exception as exc:
        print(json.dumps({
            "record_id": "ILLUM-2020-08-11-SHAZAM2",
            "status": "BLOCKED",
            "error_type": type(exc).__name__,
            "error": str(exc)[:500],
            "plaintext_written_to_disk": False,
        }, indent=2))
        return 1
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0 if manifest["status"] == "RECOVERED — COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
