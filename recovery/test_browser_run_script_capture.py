import base64
import hashlib
import json
import pathlib
import tempfile
import unittest

from blake3 import blake3
from browser_run_script_capture import process_script_response, verify_script_item


HOST = "aa5ab3e6.theprobablyproject.pages.dev"


def pages_hash(data, path):
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    return blake3(base64.b64encode(data) + extension).hexdigest()[:32]


def item(path, data, status=200, final_path=None, host=HOST, encoding=None):
    suffix = pathlib.PurePosixPath(path).suffix
    requested_path = "/" + path.lstrip("/")
    final_path = final_path or requested_path
    return {
        "path": path,
        "requestedUrl": f"https://{HOST}{requested_path}?omega_raw_probe=flight29c",
        "finalUrl": f"https://{host}{final_path}",
        "status": status,
        "contentType": "text/css" if suffix == ".css" else "text/html",
        "contentEncoding": encoding,
        "contentLength": len(data),
        "bodyBase64": base64.b64encode(data).decode("ascii"),
    }


class BrowserRunScriptCaptureTests(unittest.TestCase):
    def test_exact_html_bytes_are_accepted_after_clean_url_redirect(self):
        data = b"<!doctype html><html><body>exact</body></html>"
        captured = item("/about.html", data, final_path="/about")
        result, receipt = verify_script_item(
            captured, "/about.html", pages_hash(data, "about.html"), HOST
        )
        self.assertEqual(result, data)
        self.assertTrue(receipt["verified"])

    def test_encoded_request_path_is_accepted_after_decoding(self):
        data = b"<!doctype html><html><body>encoded route</body></html>"
        captured = item("/about.html", data, final_path="/about")
        captured["requestedUrl"] = f"https://{HOST}/about%2Ehtml?omega_raw_probe=flight29c"
        result, receipt = verify_script_item(
            captured, "/about.html", pages_hash(data, "about.html"), HOST
        )
        self.assertEqual(result, data)
        self.assertTrue(receipt["verified"])

    def test_exact_css_bytes_are_accepted(self):
        data = b"body{color:#222}\n"
        captured = item("/assets/app.css", data)
        result, receipt = verify_script_item(
            captured, "/assets/app.css", pages_hash(data, "assets/app.css"), HOST
        )
        self.assertEqual(result, data)
        self.assertTrue(receipt["verified"])

    def test_mismatched_bytes_are_rejected(self):
        captured = item("/about.html", b"not the original")
        with self.assertRaisesRegex(ValueError, "does not match the manifest"):
            verify_script_item(
                captured, "/about.html", "0" * 32, HOST
            )

    def test_cross_host_redirect_is_rejected(self):
        data = b"body{}"
        captured = item("/assets/app.css", data, host="theprobablyproject.pages.dev")
        with self.assertRaisesRegex(ValueError, "left the immutable deployment host"):
            verify_script_item(
                captured, "/assets/app.css", pages_hash(data, "assets/app.css"), HOST
            )

    def test_non_identity_encoding_is_rejected(self):
        data = b"body{}"
        captured = item("/assets/app.css", data, encoding="gzip")
        with self.assertRaisesRegex(ValueError, "Non-identity content encoding"):
            verify_script_item(
                captured, "/assets/app.css", pages_hash(data, "assets/app.css"), HOST
            )

    def test_decoded_length_mismatch_is_rejected(self):
        data = b"body{}"
        captured = item("/assets/app.css", data)
        captured["contentLength"] += 1
        with self.assertRaisesRegex(ValueError, "byte length"):
            verify_script_item(
                captured, "/assets/app.css", pages_hash(data, "assets/app.css"), HOST
            )

    def test_batch_writes_only_hash_matching_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            manifest = {
                "files": [
                    {"path": "/about.html", "pages_blake3": pages_hash(b"good", "about.html")},
                    {"path": "/assets/app.css", "pages_blake3": "0" * 32},
                ]
            }
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            response = {
                "success": True,
                "result": {
                    "results": [
                        item("/about.html", b"good", final_path="/about"),
                        item("/assets/app.css", b"bad"),
                    ]
                },
            }
            candidate_dir = root / "candidates"
            receipt_dir = root / "receipts"
            result = process_script_response(
                response, manifest_path, HOST, candidate_dir, receipt_dir
            )
            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["rejected"], 1)
            self.assertEqual((candidate_dir / "default" / "about.html").read_bytes(), b"good")
            self.assertFalse((candidate_dir / "default" / "assets" / "app.css").exists())

    def test_saved_playwright_payload_is_read_only_and_covers_five_unresolved_paths(self):
        payload = pathlib.Path(__file__).with_name("browser_run_script_payload.js").read_text(encoding="utf-8")
        self.assertIn("context.request.get", payload)
        self.assertIn("await browser.close()", payload)
        self.assertIn('"Accept-Encoding": "identity"', payload)
        self.assertIn('"Cache-Control": "no-cache, no-store"', payload)
        self.assertIn('probeId: "encoded-dot"', payload)
        self.assertIn('probeId: "encoded-first"', payload)
        self.assertIn('probeId: "encoded-extension"', payload)
        self.assertNotIn("tpp-bright-editorial-calendar.css", payload)
        for target in [
            "/image-vault.html",
            "/assets/tpp-bright-editorial-image-vault.css",
            "/about.html",
            "/contact.html",
            "/assets/tpp-bright-editorial-about-contact.css",
        ]:
            self.assertIn(target, payload)
        self.assertNotIn("tpp-bright-editorial-calendar.css", payload)

    def test_429_stop_reason_and_retry_after_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps({
                "files": [
                    {"path": "/about.html", "pages_blake3": "0" * 32},
                    {"path": "/contact.html", "pages_blake3": "0" * 32},
                ]
            }), encoding="utf-8")
            blocked = item("/about.html", b"rate limited", status=429)
            blocked["retryAfter"] = "7200"
            response = {
                "success": True,
                "result": {
                    "requestedPaths": ["/about.html", "/contact.html"],
                    "stopReason": "HTTP 429; stop all further requests and honor Retry-After: 7200",
                    "results": [blocked],
                },
            }
            result = process_script_response(
                response, manifest_path, HOST, root / "candidates", root / "receipts"
            )
            self.assertEqual(result["rejected"], 1)
            self.assertEqual(result["pending"], 1)
            self.assertIn("HTTP 429", result["stop_reason"])
            receipt = json.loads((root / "receipts" / "about.html.default.script.json").read_text())
            self.assertEqual(receipt["retry_after"], "7200")
            self.assertEqual(receipt["http_status"], 429)

    def test_rate_limit_is_rejected_and_retry_after_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps({
                "files": [{"path": "/about.html", "pages_blake3": "0" * 32}]
            }), encoding="utf-8")
            response = {
                "success": True,
                "result": {"results": [{
                    "path": "/about.html",
                    "requestedUrl": f"https://{HOST}/about.html",
                    "finalUrl": f"https://{HOST}/about.html",
                    "status": 429,
                    "retryAfter": "7200",
                    "error": "HTTP 429",
                }]},
            }
            result = process_script_response(
                response, manifest_path, HOST, root / "candidates", root / "receipts"
            )
            self.assertEqual(result["rejected"], 1)
            receipt = json.loads((root / "receipts" / "about.html.default.script.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["http_status"], 429)
            self.assertEqual(receipt["retry_after"], "7200")
            self.assertFalse((root / "candidates" / "about.html").exists())

    def test_payload_stops_on_rate_limit_and_permission_error(self):
        payload = pathlib.Path(__file__).with_name("browser_run_script_payload.js").read_text(encoding="utf-8")
        self.assertIn("status === 429", payload)
        self.assertIn("status === 403", payload)
        self.assertIn("honor Retry-After", payload)
        self.assertIn("break;", payload)

    def test_duplicate_asset_path_probes_are_saved_to_separate_candidate_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            good = b"exact bytes"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps({
                "files": [{"path": "/about.html", "pages_blake3": pages_hash(good, "about.html")}]
            }), encoding="utf-8")
            wrong = item("/about.html", b"wrong bytes")
            wrong["probeId"] = "literal"
            exact = item("/about.html", good, final_path="/about")
            exact["probeId"] = "encoded-dot"
            response = {"success": True, "result": {"results": [wrong, exact]}}
            candidates = root / "candidates"
            receipts = root / "receipts"
            result = process_script_response(response, manifest_path, HOST, candidates, receipts)
            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["rejected"], 1)
            self.assertEqual((candidates / "encoded-dot" / "about.html").read_bytes(), good)
            self.assertFalse((candidates / "literal" / "about.html").exists())

    def test_unsafe_probe_identifier_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            good = b"exact bytes"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps({
                "files": [{"path": "/about.html", "pages_blake3": pages_hash(good, "about.html")}]
            }), encoding="utf-8")
            captured = item("/about.html", good)
            captured["probeId"] = "../escape"
            response = {"success": True, "result": {"results": [captured]}}
            with self.assertRaisesRegex(ValueError, "Invalid Browser Run probe ID"):
                process_script_response(
                    response, manifest_path, HOST, root / "candidates", root / "receipts"
                )

    def test_response_path_outside_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps({"files": []}), encoding="utf-8")
            response = {"success": True, "result": {"results": [item("/evil.css", b"x")]}}
            with self.assertRaisesRegex(ValueError, "outside the manifest"):
                process_script_response(
                    response, manifest_path, HOST, root / "candidates", root / "receipts"
                )


if __name__ == "__main__":
    unittest.main()
