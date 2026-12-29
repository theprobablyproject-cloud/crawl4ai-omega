import base64
import hashlib
import json
import pathlib
import tarfile
import tempfile
import unittest

from blake3 import blake3
from independent_capsule_verify import verify_capsule


ROOT = "omega-source-capsule"


def pages_hash(data, path):
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    return blake3(base64.b64encode(data) + extension).hexdigest()[:32]


def build_fixture(root, corrupt=False, extra=False, legacy=False):
    root = pathlib.Path(root)
    bundle = root / "bundle"
    (bundle / "files" / "assets").mkdir(parents=True)
    data = b"body{color:#222}\n"
    hash_mode = "blake3_raw_bytes_legacy" if legacy else "cloudflare_pages_blake3"
    expected = blake3(data).hexdigest()[:32] if legacy else pages_hash(data, "assets/app.css")
    manifest = {
        "schema_version": "1.0",
        "deployment_id": "synthetic-deployment",
        "files": [{"path": "/assets/app.css", "pages_blake3": expected, "hash_mode": hash_mode}],
    }
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode("utf-8")
    (bundle / "PRODUCTION-MANIFEST.json").write_bytes(manifest_bytes)
    file_data = b"body{color:#223}\n" if corrupt else data
    (bundle / "files" / "assets" / "app.css").write_bytes(file_data)
    provenance = {
        "deployment_id": "synthetic-deployment",
        "files": [{
            "path": "/assets/app.css",
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }],
    }
    (bundle / "SOURCE-PROVENANCE.json").write_text(json.dumps(provenance), encoding="utf-8")
    receipt = {
        "verified": True,
        "deployment_id": "synthetic-deployment",
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "capsule_self_check": {"passed": True, "files_checked": 1},
        "files": [{
            "path": "/assets/app.css",
            "expected_pages_blake3": expected,
            "hash_mode": hash_mode,
            "verified": True,
        }],
    }
    (bundle / "RECOVERY-RECEIPT.json").write_text(json.dumps(receipt), encoding="utf-8")
    if extra:
        (bundle / "files" / "extra.txt").write_text("extra", encoding="utf-8")

    archive = root / "omega-source-capsule.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(bundle, arcname=ROOT)
    checksum = root / "omega-source-capsule.tar.gz.sha256"
    checksum.write_text(hashlib.sha256(archive.read_bytes()).hexdigest() + "  omega-source-capsule.tar.gz\n")
    manifest_path = root / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    return archive, manifest_path, checksum


class IndependentCapsuleVerifyTests(unittest.TestCase):
    def test_valid_capsule_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(tmp)
            result = verify_capsule(archive, manifest, checksum)
            self.assertTrue(result["verified"])
            self.assertEqual(result["files_checked"], 1)

    def test_explicit_legacy_raw_hash_mode_passes_independent_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(tmp, legacy=True)
            result = verify_capsule(archive, manifest, checksum)
            self.assertTrue(result["verified"])
            self.assertEqual(result["files_checked"], 1)
            self.assertEqual(result["files"][0]["hash_mode"], "blake3_raw_bytes_legacy")

    def test_seeded_file_corruption_fails_even_when_archive_checksum_is_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(tmp, corrupt=True)
            with self.assertRaisesRegex(ValueError, "Independent asset hash mismatch|SHA-256 mismatch"):
                verify_capsule(archive, manifest, checksum)

    def test_valid_capsule_passes_with_legacy_raw_hash_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(
                tmp, hash_mode="blake3_raw_bytes_legacy"
            )
            result = verify_capsule(archive, manifest, checksum)
            self.assertTrue(result["verified"])
            self.assertEqual(result["files_checked"], 1)

    def test_seeded_legacy_file_corruption_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(
                tmp, corrupt=True, hash_mode="blake3_raw_bytes_legacy"
            )
            with self.assertRaisesRegex(ValueError, "Independent asset hash mismatch"):
                verify_capsule(archive, manifest, checksum)

    def test_extra_capsule_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(tmp, extra=True)
            with self.assertRaisesRegex(ValueError, "file set"):
                verify_capsule(archive, manifest, checksum)

    def test_wrong_archive_sidecar_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, manifest, checksum = build_fixture(tmp)
            checksum.write_text("0" * 64 + "  omega-source-capsule.tar.gz\n")
            with self.assertRaisesRegex(ValueError, "archive SHA-256"):
                verify_capsule(archive, manifest, checksum)


if __name__ == "__main__":
    unittest.main()
