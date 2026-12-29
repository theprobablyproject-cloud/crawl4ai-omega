#!/usr/bin/env python3
"""Read-only, multi-origin Cloudflare Pages source recovery with strict byte verification."""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import pathlib
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from blake3 import blake3


def pages_hash(data: bytes, path: str) -> str:
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    return blake3(base64.b64encode(data) + extension).hexdigest()[:32]


def verification_hash(data: bytes, path: str, hash_mode: str = "cloudflare_pages_blake3") -> str:
    if hash_mode == "cloudflare_pages_blake3":
        return pages_hash(data, path)
    if hash_mode == "blake3_raw_bytes_legacy":
        return blake3(data).hexdigest()[:32]
    raise ValueError(f"Unsupported per-file hash mode: {hash_mode}")

def hash_candidates(data: bytes, path: str) -> dict[str, str]:
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    encoded = base64.b64encode(data)
    variants = {
        "blake3_base64_plus_extension": encoded + extension,
        "sha256_base64_plus_extension": encoded + extension,
        "blake3_base64_plus_dot_extension": encoded + b"." + extension,
        "sha256_base64_plus_dot_extension": encoded + b"." + extension,
        "blake3_raw_plus_extension": data + extension,
        "sha256_raw_plus_extension": data + extension,
        "blake3_base64_only": encoded,
        "sha256_base64_only": encoded,
        "blake3_raw_only": data,
        "sha256_raw_only": data,
    }
    out = {}
    for name, payload in variants.items():
        digest = blake3(payload).hexdigest() if name.startswith("blake3_") else hashlib.sha256(payload).hexdigest()
        out[name] = digest[:32]
    return out


def safe_relative_path(raw: str) -> pathlib.PurePosixPath:
    value = raw.lstrip("/")
    path = pathlib.PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or "\\" in value
        or any(part in ("", ".", "..") for part in path.parts)
    ):
        raise ValueError(f"Unsafe manifest path: {raw!r}")
    return path


def request_candidates(url: str, path: str) -> list[tuple[str, dict[str, str]]]:
    base_headers = {
        "User-Agent": "Omega-ReadOnly-Recovery/2.0",
        "Accept": "*/*",
        "Accept-Encoding": "identity",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }
    candidates = [(url, dict(base_headers), "GET/identity")]
    no_transform_headers = dict(base_headers)
    no_transform_headers["Cache-Control"] = "no-cache, no-transform"
    candidates.append((url, no_transform_headers, "GET/no-transform"))
    range_headers = dict(base_headers)
    range_headers["Range"] = "bytes=0-"
    candidates.append((url, range_headers, "GET/range-full"))
    octet_headers = dict(base_headers)
    octet_headers["Accept"] = "application/octet-stream"
    candidates.append((url, octet_headers, "GET/octet-stream"))
    parsed = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    query.append(("__omega_raw_probe", "1"))
    query_url = urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), parsed.fragment)
    )
    candidates.append((query_url, dict(base_headers), "GET/query-probe"))

    # Cloudflare Pages clean-URL and path normalization rules may intercept a
    # literal ".html" request before the static asset resolver. Percent-encoded
    # path probes preserve the same logical asset while testing that routing layer.
    encoded_path = parsed.path
    if encoded_path.lower().endswith(".html"):
        candidates.append((
            urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, encoded_path[:-5] + "%2Ehtml", parsed.query, parsed.fragment)),
            dict(base_headers), "GET/encoded-dot-html"
        ))
        if len(encoded_path) > 1:
            first = encoded_path[1]
            candidates.append((
                urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "/" + "%" + format(ord(first), "02X") + encoded_path[2:], parsed.query, parsed.fragment)),
                dict(base_headers), "GET/encoded-first-path-character"
            ))
    elif "." in pathlib.PurePosixPath(encoded_path).name:
        stem, suffix = encoded_path.rsplit(".", 1)
        if suffix:
            encoded_suffix = suffix[:-1] + "%" + format(ord(suffix[-1]), "02X")
            candidates.append((
                urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, stem + "." + encoded_suffix, parsed.query, parsed.fragment)),
                dict(base_headers), "GET/encoded-extension-character"
            ))
    return candidates


def fetch_response(url: str, headers: dict[str, str]) -> tuple[bytes, dict[str, Any]]:
    request = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(request, timeout=45) as response:
        status = response.status
        data = response.read()
        meta = {
            "status": status,
            "requested_url": url,
            "final_url": response.geturl(),
            "content_type": response.headers.get("Content-Type"),
            "content_encoding": response.headers.get("Content-Encoding"),
            "content_range": response.headers.get("Content-Range"),
            "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"),
            "cache_control": response.headers.get("Cache-Control"),
            "cf_cache_status": response.headers.get("CF-Cache-Status"),
            "age": response.headers.get("Age"),
            "bytes": len(data),
        }
        if status not in (200, 206):
            raise RuntimeError(f"Unexpected HTTP status {status}")
        if status == 206:
            content_range = response.headers.get("Content-Range", "")
            if not content_range.startswith("bytes 0-") or "/" not in content_range:
                raise RuntimeError(f"Incomplete or unexpected range response: {content_range!r}")
            total = content_range.rsplit("/", 1)[1]
            if total.isdigit() and len(data) != int(total):
                raise RuntimeError(f"Range response incomplete: received {len(data)} of {total} bytes")
        return data, meta


def encoded_url(base_url: str, relative: pathlib.PurePosixPath) -> str:
    return urllib.parse.urljoin(
        base_url.rstrip("/") + "/",
        urllib.parse.quote(relative.as_posix(), safe="/"),
    )



def response_diagnostics(expected: str, observed: str, meta: dict[str, Any], requested_url: str) -> dict[str, Any]:
    """Separate response-body integrity from provider asset-key metadata."""
    etag = str(meta.get("etag") or "").strip().strip('"').lower()
    final_url = str(meta.get("final_url") or requested_url)
    requested_path = urllib.parse.urlsplit(requested_url).path
    final_path = urllib.parse.urlsplit(final_url).path
    etag_matches = bool(etag) and etag == expected
    body_matches = observed == expected
    return {
        "etag_pages_key": etag or None,
        "etag_matches_expected_pages_key": etag_matches,
        "body_hash_matches_expected_pages_key": body_matches,
        "etag_body_hash_disagreement": etag_matches and not body_matches,
        "redirected_path": final_path != requested_path,
    }

def persist_rejected_body(
    rejected_dir: pathlib.Path | None,
    relative: pathlib.PurePosixPath,
    source: str,
    method: str,
    data: bytes,
    metadata: dict[str, Any],
    observed_pages_hash: str,
    expected_pages_hash: str,
) -> str | None:
    """Preserve rejected bytes as diagnostics only; never promote them to the capsule."""
    if rejected_dir is None:
        return None
    safe_source = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in source)
    safe_method = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in method)
    destination = rejected_dir / safe_source / relative.parent / f"{relative.name}.{safe_method}.rejected.bin"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    receipt = {
        "path": "/" + relative.as_posix(),
        "source": source,
        "method": method,
        "requested_url": metadata.get("requested_url"),
        "final_url": metadata.get("final_url"),
        "status": metadata.get("status"),
        "content_type": metadata.get("content_type"),
        "content_encoding": metadata.get("content_encoding"),
        "bytes": len(data),
        "expected_pages_blake3": expected_pages_hash,
        "observed_pages_blake3": observed_pages_hash,
        "sha256": hashlib.sha256(data).hexdigest(),
        "accepted": False,
        "purpose": "diagnostic-only rejected response; not source-capsule content",
    }
    destination.with_suffix(destination.suffix + ".json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
    )
    return destination.as_posix()


def resolve_verified_bytes(
    relative: pathlib.PurePosixPath,
    expected: str,
    source_bases: list[tuple[str, str]],
    fetcher: Callable[[str, dict[str, str]], tuple[bytes, dict[str, Any]]] = fetch_response,
    candidate_dir: pathlib.Path | None = None,
    rejected_dir: pathlib.Path | None = None,
    hash_mode: str = "cloudflare_pages_blake3",
) -> tuple[bytes | None, dict[str, Any], list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    if candidate_dir is not None:
        direct = candidate_dir / relative
        candidates = ([direct] if direct.is_file() else [])
        suffix_pattern = "*" + relative.suffix if relative.suffix else relative.name
        candidates.extend(p for p in candidate_dir.rglob(suffix_pattern) if p.is_file() and p != direct)
        for candidate in candidates:
            data = candidate.read_bytes()
            observed = verification_hash(data, relative.as_posix(), hash_mode)
            clean_url_path = relative.with_suffix("").as_posix()
            clean_url_hash = pages_hash(data, clean_url_path)
            attempt = {"source": "staged-github-transport-candidate", "method": "local-candidate", "candidate_path": candidate.relative_to(candidate_dir).as_posix(), "requested_url": str(candidate), "bytes": len(data), "observed_pages_blake3": observed, "observed_clean_url_pages_blake3": clean_url_hash, "hash_candidates": hash_candidates(data, relative.as_posix()), "hash_mode": hash_mode, "verification_basis": hash_mode, "match": observed == expected, "sha256": hashlib.sha256(data).hexdigest()}
            if observed != expected:
                attempt["diagnostic_body_path"] = persist_rejected_body(
                    rejected_dir, relative, "staged-github-transport-candidate", "local-candidate",
                    data, {"requested_url": str(candidate)}, observed, expected
                )
            attempts.append(attempt)
            if observed == expected:
                return data, attempt, attempts
    for source_name, base in source_bases:
        canonical_url = encoded_url(base, relative)
        for candidate_url, headers, method in request_candidates(canonical_url, relative.as_posix()):
            attempt: dict[str, Any] = {
                "source": source_name,
                "method": method,
                "requested_url": candidate_url,
            }
            try:
                data, meta = fetcher(candidate_url, headers)
                observed = verification_hash(data, relative.as_posix(), hash_mode)
                final_path = urllib.parse.urlsplit(str(meta.get("final_url") or candidate_url)).path.lstrip("/")
                final_route_hash = pages_hash(data, final_path) if final_path else None
                attempt.update(meta)
                attempt["observed_pages_blake3"] = observed
                attempt["observed_final_route_pages_blake3"] = final_route_hash
                attempt["hash_candidates"] = hash_candidates(data, relative.as_posix())
                attempt.update(response_diagnostics(expected, observed, meta, candidate_url))
                etag = str(meta.get("etag") or "").strip().strip('"').lower()
                etag_match = len(etag) == 32 and etag == expected
                attempt["verification_basis"] = hash_mode if observed == expected else "unverified-response-body"
                attempt["hash_mode"] = hash_mode
                attempt["etag_matches_expected_pages_key"] = etag_match
                attempt["sha256"] = hashlib.sha256(data).hexdigest()
                # ETag is diagnostic only. The selected per-file content hash must match the exact response body.
                attempt["match"] = observed == expected
                if not attempt["match"]:
                    attempt["diagnostic_body_path"] = persist_rejected_body(
                        rejected_dir, relative, source_name, method, data, meta, observed, expected
                    )
                attempts.append(attempt)
                if attempt["match"]:
                    return data, attempt, attempts
            except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
                attempt.update({"match": False, "error": str(exc)})
                attempts.append(attempt)
    return None, {}, attempts


def verify_archive(archive: pathlib.Path, expected_sha256_by_path: dict[str, str]) -> dict[str, Any]:
    checked = 0
    with tarfile.open(archive, "r:gz") as tar:
        members = {m.name: m for m in tar.getmembers() if m.isfile()}
        for path, expected_sha256 in expected_sha256_by_path.items():
            member_name = "omega-source-capsule/files/" + path.lstrip("/")
            member = members.get(member_name)
            if member is None:
                raise RuntimeError(f"Capsule is missing {member_name}")
            stream = tar.extractfile(member)
            if stream is None:
                raise RuntimeError(f"Cannot read {member_name} from capsule")
            data = stream.read()
            observed = hashlib.sha256(data).hexdigest()
            if observed != expected_sha256:
                raise RuntimeError(f"Capsule SHA-256 self-check failed for {path}: {observed} != {expected_sha256}")
            checked += 1
    return {"passed": True, "files_checked": checked}

def write_archive(bundle: pathlib.Path, archive: pathlib.Path) -> None:
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(bundle, arcname="omega-source-capsule")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True, help="Immutable Cloudflare Pages deployment URL")
    parser.add_argument("--fallback-base-url", action="append", default=[], help="Independent read-only source URL; repeatable")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--candidate-dir", help="Optional staged candidate files; accepted only after exact Pages-hash match")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    source_bases = [("cloudflare-immutable-deployment", args.base_url)]
    source_bases.extend((f"fallback-{i+1}", value) for i, value in enumerate(args.fallback_base_url))
    for label, value in source_bases:
        parsed = urllib.parse.urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"{label} must be an HTTPS base URL")

    manifest_path = pathlib.Path(args.manifest)
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if not isinstance(manifest.get("files"), list) or not manifest["files"]:
        raise ValueError("Manifest must contain a non-empty files array")
    output = pathlib.Path(args.output_dir)
    bundle = output / "bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    rejected_dir = output / "rejected-responses"

    receipt: dict[str, Any] = {
        "schema_version": "2.0",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "deployment_id": manifest.get("deployment_id"),
        "source_bases": [{"name": name, "url": url} for name, url in source_bases],
        "manifest_file": manifest_path.name,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "verification_method": "Per-file exact-body BLAKE3. Default Cloudflare Pages mode: BLAKE3(Base64(file_bytes) + UTF-8 extension without leading dot), first 32 lowercase hex. Explicit legacy raw-byte mode is permitted only when declared on that manifest entry and the exact response-body BLAKE3(raw bytes) equals the immutable deployment asset key. ETag is diagnostic only. Capsule bytes are independently verified by SHA-256.",
        "files": [],
        "verified": False,
        "capsule_self_check": {"passed": False, "files_checked": 0},
    }
    failures: list[str] = []
    expected_by_path: dict[str, str] = {}
    provenance: list[dict[str, Any]] = []
    expected_sha256_by_path: dict[str, str] = {}

    for item in manifest["files"]:
        relative = safe_relative_path(item["path"])
        path_key = "/" + relative.as_posix()
        expected = str(item["pages_blake3"]).lower()
        if len(expected) != 32 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError(f"Invalid Pages BLAKE3 value for {path_key}")
        if path_key in expected_by_path:
            raise ValueError(f"Duplicate manifest path: {path_key}")
        expected_by_path[path_key] = expected

        data, winner, attempts = resolve_verified_bytes(
            relative, expected, source_bases,
            candidate_dir=pathlib.Path(args.candidate_dir) if args.candidate_dir else None,
            rejected_dir=rejected_dir,
            hash_mode=str(item.get("hash_mode", "cloudflare_pages_blake3")),
        )
        record = {
            "path": path_key,
            "expected_pages_blake3": expected,
            "hash_mode": str(item.get("hash_mode", "cloudflare_pages_blake3")),
            "verified": data is not None,
            "winning_attempt": winner or None,
            "attempts": attempts,
        }
        receipt["files"].append(record)
        if data is None:
            failures.append(path_key)
            continue
        destination = bundle / "files" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        sha256 = hashlib.sha256(data).hexdigest()
        expected_sha256_by_path[path_key] = sha256
        provenance.append({
            "path": path_key,
            "source": winner["source"],
            "retrieval_method": winner["method"],
            "requested_url": winner["requested_url"],
            "final_url": winner.get("final_url"),
            "bytes": len(data),
            "sha256": sha256,
        })

    receipt["failed_paths"] = failures
    receipt["verified"] = not failures and len(receipt["files"]) == len(expected_by_path)
    output.mkdir(parents=True, exist_ok=True)
    (output / "recovery-receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if not receipt["verified"]:
        print(json.dumps(receipt, indent=2))
        raise SystemExit(f"Verification failed for {len(failures)} path(s); no capsule archive created.")

    (bundle / "PRODUCTION-MANIFEST.json").write_bytes(manifest_bytes)
    (bundle / "SOURCE-PROVENANCE.json").write_text(
        json.dumps({"deployment_id": manifest.get("deployment_id"), "files": provenance}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (bundle / "RECOVERY-RECEIPT.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    archive = output / "omega-source-capsule.tar.gz"
    write_archive(bundle, archive)
    receipt["capsule_self_check"] = verify_archive(archive, expected_sha256_by_path)
    (bundle / "RECOVERY-RECEIPT.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_archive(bundle, archive)
    receipt["capsule_self_check"] = verify_archive(archive, expected_sha256_by_path)
    (output / "recovery-receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output / "omega-source-capsule.tar.gz.sha256").write_text(
        f"{archive_sha}  omega-source-capsule.tar.gz\n", encoding="utf-8"
    )
    if not receipt["capsule_self_check"]["passed"]:
        raise SystemExit("Capsule archive self-check failed.")
    print(json.dumps({
        "verified": True,
        "files": len(receipt["files"]),
        "capsule": str(archive),
        "capsule_bytes": archive.stat().st_size,
        "capsule_sha256": archive_sha,
        "capsule_self_check": receipt["capsule_self_check"],
        "source_counts": {
            name: sum(1 for p in provenance if p["source"] == name)
            for name, _ in source_bases
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
