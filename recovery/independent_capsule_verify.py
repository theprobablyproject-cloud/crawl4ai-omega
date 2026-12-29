#!/usr/bin/env python3
"""Independent, read-only verifier for a completed Omega source capsule."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import tarfile
from typing import Any

from blake3 import blake3


ROOT = "omega-source-capsule"


def _safe_member_name(name: str) -> str:
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or not p.parts or any(part in ("", ".", "..") for part in p.parts):
        raise ValueError(f"Unsafe archive member path: {name}")
    return p.as_posix()


def _pages_hash(data: bytes, path: str) -> str:
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".")
    return blake3(base64.b64encode(data) + extension.encode("utf-8")).hexdigest()[:32]


def _asset_hash(data: bytes, path: str, hash_mode: str) -> str:
    if hash_mode == "cloudflare_pages_blake3":
        return _pages_hash(data, path)
    if hash_mode == "blake3_raw_bytes_legacy":
        return blake3(data).hexdigest()[:32]
    raise ValueError(f"Unsupported per-file hash mode: {hash_mode}")


def _read_member(tar: tarfile.TarFile, name: str) -> bytes:
    member = tar.getmember(name)
    if not member.isfile() or member.issym() or member.islnk():
        raise ValueError(f"Expected a regular file in capsule: {name}")
    stream = tar.extractfile(member)
    if stream is None:
        raise ValueError(f"Cannot read capsule member: {name}")
    return stream.read()


def verify_capsule(
    archive_path: pathlib.Path,
    manifest_path: pathlib.Path,
    checksum_path: pathlib.Path,
) -> dict[str, Any]:
    archive_bytes = archive_path.read_bytes()
    actual_archive_sha256 = hashlib.sha256(archive_bytes).hexdigest()
    sidecar = checksum_path.read_text(encoding="utf-8").strip().split()
    if not sidecar or sidecar[0].lower() != actual_archive_sha256:
        raise ValueError("Capsule archive SHA-256 does not match its sidecar")

    external_manifest_bytes = manifest_path.read_bytes()
    external_manifest = json.loads(external_manifest_bytes)
    expected_files = external_manifest.get("files")
    if not isinstance(expected_files, list) or not expected_files:
        raise ValueError("External manifest has no files array")

    with tarfile.open(archive_path, "r:gz") as tar:
        members = tar.getmembers()
        names = [_safe_member_name(m.name) for m in members]
        if len(names) != len(set(names)):
            raise ValueError("Capsule contains duplicate member names")
        for member in members:
            if not (member.isfile() or member.isdir()):
                raise ValueError(f"Unsupported archive member type: {member.name}")
            _safe_member_name(member.name)

        manifest_name = f"{ROOT}/PRODUCTION-MANIFEST.json"
        provenance_name = f"{ROOT}/SOURCE-PROVENANCE.json"
        receipt_name = f"{ROOT}/RECOVERY-RECEIPT.json"
        embedded_manifest_bytes = _read_member(tar, manifest_name)
        if embedded_manifest_bytes != external_manifest_bytes:
            raise ValueError("Embedded production manifest differs from the external manifest")
        provenance = json.loads(_read_member(tar, provenance_name))
        receipt = json.loads(_read_member(tar, receipt_name))
        provenance_files = provenance.get("files")
        receipt_files = receipt.get("files")
        if not isinstance(provenance_files, list) or not isinstance(receipt_files, list):
            raise ValueError("Capsule provenance or receipt has no files array")
        if receipt.get("verified") is not True:
            raise ValueError("Producer receipt does not declare verified=true")
        if receipt.get("capsule_self_check", {}).get("passed") is not True:
            raise ValueError("Producer receipt does not contain a passing capsule self-check")
        if receipt.get("deployment_id") != external_manifest.get("deployment_id"):
            raise ValueError("Deployment ID differs between manifest and receipt")
        manifest_sha = hashlib.sha256(external_manifest_bytes).hexdigest()
        if receipt.get("manifest_sha256") != manifest_sha:
            raise ValueError("Manifest SHA-256 does not match the producer receipt")

        expected_by_path = {}
        for item in expected_files:
            path = "/" + _safe_member_name(item["path"].lstrip("/"))
            digest = str(item["pages_blake3"]).lower()
            if len(digest) != 32 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError(f"Invalid manifest Pages hash for {path}")
            if path in expected_by_path:
                raise ValueError(f"Duplicate manifest path: {path}")
            mode = str(item.get("hash_mode", "cloudflare_pages_blake3"))
            if mode not in {"cloudflare_pages_blake3", "blake3_raw_bytes_legacy"}:
                raise ValueError(f"Unsupported per-file hash mode for {path}: {mode}")
            expected_by_path[path] = {"digest": digest, "hash_mode": mode}

        provenance_by_path = {x["path"]: x for x in provenance_files}
        receipt_by_path = {x["path"]: x for x in receipt_files}
        if set(provenance_by_path) != set(expected_by_path):
            raise ValueError("Provenance path set does not exactly match the manifest")
        if set(receipt_by_path) != set(expected_by_path):
            raise ValueError("Receipt path set does not exactly match the manifest")

        expected_members = {
            f"{ROOT}/PRODUCTION-MANIFEST.json",
            f"{ROOT}/SOURCE-PROVENANCE.json",
            f"{ROOT}/RECOVERY-RECEIPT.json",
        }
        expected_members.update(f"{ROOT}/files/{p.lstrip('/')}" for p in expected_by_path)
        actual_files = {m.name for m in members if m.isfile()}
        if actual_files != expected_members:
            raise ValueError("Capsule file set does not exactly match the manifest and metadata")

        checked = []
        for path, expected_pages in expected_by_path.items():
            record = receipt_by_path[path]
            expected_digest = expected_pages["digest"]
            expected_mode = expected_pages["hash_mode"]
            if (record.get("verified") is not True or record.get("expected_pages_blake3") != expected_digest
                    or record.get("hash_mode", "cloudflare_pages_blake3") != expected_mode):
                raise ValueError(f"Producer receipt does not verify manifest path and hash mode: {path}")
            member_name = f"{ROOT}/files/{path.lstrip('/')}"
            data = _read_member(tar, member_name)
            observed_pages = _asset_hash(data, path.lstrip("/"), expected_mode)
            if observed_pages != expected_digest:
                raise ValueError(f"Independent asset hash mismatch for {path} ({expected_mode}): {observed_pages} != {expected_digest}")
            observed_sha = hashlib.sha256(data).hexdigest()
            if provenance_by_path[path].get("sha256") != observed_sha:
                raise ValueError(f"Independent SHA-256 mismatch for {path}")
            if provenance_by_path[path].get("bytes") != len(data):
                raise ValueError(f"Byte-count mismatch for {path}")
            checked.append({"path": path, "bytes": len(data), "hash_mode": expected_mode, "verified_hash": observed_pages, "sha256": observed_sha})

    return {
        "verified": True,
        "files_checked": len(checked),
        "deployment_id": external_manifest.get("deployment_id"),
        "manifest_sha256": manifest_sha,
        "archive_sha256": actual_archive_sha256,
        "files": checked,
        "verification_context": "separate independent recovery-QC job",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--checksum", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = verify_capsule(
        pathlib.Path(args.archive), pathlib.Path(args.manifest), pathlib.Path(args.checksum)
    )
    pathlib.Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
