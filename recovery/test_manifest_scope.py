import json
import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).parent
PILOT = ROOT / "production-manifest-2026-12-29.json"
FULL = ROOT / "production-manifest-303-2026-12-29.json"
EXPECTED_DEPLOYMENT = "aa5ab3e6-ebc0-415e-812d-a8c8b5706e13"
EXPECTED_URL = "https://aa5ab3e6.theprobablyproject.pages.dev"


class ProductionManifestScopeTests(unittest.TestCase):
    def test_full_manifest_is_complete_unique_and_bound_to_immutable_deployment(self):
        manifest = json.loads(FULL.read_text(encoding="utf-8"))
        files = manifest["files"]
        paths = [item["path"] for item in files]
        self.assertEqual(manifest["deployment_id"], EXPECTED_DEPLOYMENT)
        self.assertEqual(manifest["deployment_url"], EXPECTED_URL)
        self.assertEqual(manifest["manifest_count"], 303)
        self.assertEqual(len(files), 303)
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(paths, sorted(paths))
        for item in files:
            self.assertTrue(item["path"].startswith("/"))
            self.assertRegex(item["pages_blake3"], r"^[0-9a-f]{32}$")

    def test_pilot_manifest_is_exact_subset_of_full_manifest(self):
        pilot = json.loads(PILOT.read_text(encoding="utf-8"))
        full = json.loads(FULL.read_text(encoding="utf-8"))
        full_by_path = {item["path"]: item for item in full["files"]}
        for item in pilot["files"]:
            self.assertIn(item["path"], full_by_path)
            self.assertEqual(item["pages_blake3"], full_by_path[item["path"]]["pages_blake3"])
            self.assertEqual(item.get("hash_mode", "cloudflare_pages_blake3"), full_by_path[item["path"]].get("hash_mode", "cloudflare_pages_blake3"))

    def test_legacy_raw_hash_mode_is_explicit_and_per_file(self):
        pilot = json.loads(PILOT.read_text(encoding="utf-8"))
        modes = {item["path"]: item.get("hash_mode", "cloudflare_pages_blake3") for item in pilot["files"]}
        self.assertEqual(modes["/assets/tpp-bright-editorial-calendar.css"], "blake3_raw_bytes_legacy")
        legacy = next(item for item in pilot["files"] if item["path"] == "/assets/tpp-bright-editorial-calendar.css")
        self.assertIn("raw_response_bytes", legacy.get("hash_mode_evidence", ""))
        self.assertTrue(all(mode in {"cloudflare_pages_blake3", "blake3_raw_bytes_legacy"} for mode in modes.values()))
        self.assertEqual(sum(mode == "blake3_raw_bytes_legacy" for mode in modes.values()), 1)


if __name__ == "__main__":
    unittest.main()
