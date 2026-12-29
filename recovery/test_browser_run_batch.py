import json
import pathlib
import tempfile
import unittest

from blake3 import blake3
import base64

from browser_run_batch import process_batch


HOST = "aa5ab3e6.theprobablyproject.pages.dev"


def pages_hash(data, path):
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    return blake3(base64.b64encode(data) + extension).hexdigest()[:32]


class BrowserRunBatchTests(unittest.TestCase):
    def test_batch_accepts_only_exact_manifest_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            input_dir = root / "inputs"
            input_dir.mkdir()
            candidate_dir = root / "candidates"
            receipt_dir = root / "receipts"

            html = "<!doctype html><html><body>Exact</body></html>"
            css = "body{color:#222}\n"
            legacy_css = "body{background:#fafafa}\n"
            manifest = {
                "files": [
                    {"path": "/about.html", "pages_blake3": pages_hash(html.encode(), "about.html")},
                    {"path": "/assets/app.css", "pages_blake3": pages_hash(b"not-the-css", "app.css")},
                    {"path": "/assets/legacy.css", "pages_blake3": __import__("blake3").blake3(legacy_css.encode()).hexdigest()[:32], "hash_mode": "blake3_raw_bytes_legacy"},
                ]
            }
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (input_dir / "about.json").write_text(json.dumps({
                "success": True,
                "result": html,
                "meta": {"status": 200, "finalUrl": f"https://{HOST}/about"},
            }), encoding="utf-8")
            (input_dir / "legacy-css.json").write_text(json.dumps({
                "success": True,
                "result": legacy_css,
                "meta": {"status": 200, "finalUrl": f"https://{HOST}/assets/legacy.css"},
            }), encoding="utf-8")
            (input_dir / "app-css.json").write_text(json.dumps({
                "success": True,
                "result": css,
                "meta": {"status": 200, "finalUrl": f"https://{HOST}/assets/app.css"},
            }), encoding="utf-8")
            (input_dir / "index.json").write_text(json.dumps({
                "captures": [
                    {"path": "/about.html", "response_file": "about.json",
                     "requested_url": f"https://{HOST}/about.html", "deployment_host": HOST},
                    {"path": "/assets/app.css", "response_file": "app-css.json",
                     "requested_url": f"https://{HOST}/assets/app.css", "deployment_host": HOST},
                    {"path": "/assets/legacy.css", "response_file": "legacy-css.json",
                     "requested_url": f"https://{HOST}/assets/legacy.css", "deployment_host": HOST},
                ]
            }), encoding="utf-8")

            result = process_batch(input_dir, root / "manifest.json", candidate_dir, receipt_dir)
            self.assertEqual(result["processed"], 3)
            self.assertEqual(result["accepted"], 2)
            self.assertEqual(result["rejected"], 1)
            self.assertEqual((candidate_dir / "about.html").read_text(encoding="utf-8"), html)
            self.assertFalse((candidate_dir / "app.css").exists())
            self.assertEqual((candidate_dir / "assets" / "legacy.css").read_text(encoding="utf-8"), legacy_css)
            self.assertTrue((receipt_dir / "about.html.json").is_file())
            self.assertTrue((receipt_dir / "app.css.json").is_file())
            self.assertTrue((receipt_dir / "legacy.css.json").is_file())

    def test_missing_response_file_is_pending_not_a_false_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            input_dir = root / "inputs"
            input_dir.mkdir()
            manifest = {"files": [{"path": "/about.html", "pages_blake3": "0" * 32}]}
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (input_dir / "index.json").write_text(json.dumps({
                "captures": [{
                    "path": "/about.html",
                    "response_file": "not-yet-captured.json",
                    "requested_url": f"https://{HOST}/about.html",
                    "deployment_host": HOST,
                }]
            }), encoding="utf-8")
            result = process_batch(input_dir, root / "manifest.json", root / "candidates", root / "receipts")
            self.assertEqual(result["pending"], 1)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(result["accepted"], 0)

    def test_missing_input_index_is_a_clean_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            result = process_batch(root / "missing", root / "missing-manifest.json", root / "candidates", root / "receipts")
            self.assertEqual(result["status"], "no-captures")
            self.assertEqual(result["processed"], 0)


if __name__ == "__main__":
    unittest.main()
