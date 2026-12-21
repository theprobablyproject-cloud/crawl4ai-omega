#!/usr/bin/env python3
"""Flight 11.6 — recover the Shadowverse Evolve Illuminerdi article."""
# Retry policy hardened after the first Common Crawl connection reset.
from __future__ import annotations
import argparse, json, time
from urllib.error import URLError
import http.client
import flight_05_4_recovery as recovery
from pathlib import Path
from flight_05_4_recovery import recover

# Common Crawl occasionally closes index connections without an HTTP response.
# Retry transient connection failures instead of abandoning the first endpoint.
_original_request_bytes = recovery.request_bytes
def _request_bytes_with_retry(url, headers=None, timeout=45):
    last_error = None
    for attempt in range(5):
        try:
            return _original_request_bytes(url, headers=headers, timeout=timeout)
        except (OSError, URLError, TimeoutError, http.client.HTTPException) as exc:
            last_error = exc
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise last_error

recovery.request_bytes = _request_bytes_with_retry

TARGET = {
    "id": "ILLUM-2024-02-01-SHADOWVERSE-EVOLVE",
    "title": "SHADOWVERSE EVOLVE - Booster Set 'Flame of Laevateinn' Unleashes on Feb. 2",
    "url": "https://theilluminerdi.com/2024/02/01/shadowverse-evolve-booster-february/",
    "index_urls": [
        "theilluminerdi.com/2024/02/01/shadowverse-evolve-booster-february/",
        "www.theilluminerdi.com/2024/02/01/shadowverse-evolve-booster-february/",
    ],
    "collections": [
        "CC-MAIN-2024-22", "CC-MAIN-2024-18", "CC-MAIN-2024-14", "CC-MAIN-2024-10",
        "CC-MAIN-2024-05", "CC-MAIN-2023-50", "CC-MAIN-2023-40",
        "CC-MAIN-2023-30", "CC-MAIN-2023-23", "CC-MAIN-2023-14",
        "CC-MAIN-2023-06",
    ],
}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--recipient-public-key", required=True)
    args = parser.parse_args()
    outdir = Path(args.output_dir)
    public_key = Path(args.recipient_public_key).read_text(encoding="utf-8").strip()
    try:
        result = recover(TARGET, public_key, outdir)
    except Exception as exc:
        result = {
            "record_id": TARGET["id"], "title": TARGET["title"], "url": TARGET["url"],
            "status": "OPEN — NO VERIFIED CAPTURE", "error_type": type(exc).__name__,
            "error": str(exc)[:300], "plaintext_written_to_disk": False,
            "plaintext_in_logs": False,
        }
    manifest = {
        "mission": "Illuminerdi Flight 11.6 — Shadowverse Evolve",
        "source_of_identity": "Muck Rack author index plus original Illuminerdi publisher page",
        "publication_date": "2024-02-01", "byline": "Corbin Shanklin",
        "results": [result], "spend_usd": 0,
        "full_text_republication_rights": "NOT CLEARED",
    }
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "flight-11-6-shadowverse-evolve-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "mission": manifest["mission"],
        "results": [{
            "record_id": result.get("record_id"), "status": result.get("status"),
            "word_count": result.get("verification", {}).get("word_count_whitespace"),
            "article_text_sha256": result.get("verification", {}).get("article_text_sha256"),
            "encrypted_file": result.get("encrypted_file"),
            "error_type": result.get("error_type"), "error": result.get("error"),
        }], "spend_usd": 0,
    }, indent=2))
    return 0 if result.get("status") == "RECOVERED — COMPLETE" else 1

if __name__ == "__main__":
    raise SystemExit(main())
