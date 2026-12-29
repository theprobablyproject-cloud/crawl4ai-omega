#!/usr/bin/env python3
"""Read-only Cloudflare Pages raw-byte recovery with Pages BLAKE3 verification."""
from __future__ import annotations
import argparse, base64, datetime as dt, hashlib, json, pathlib, tarfile
import urllib.error, urllib.parse, urllib.request
from blake3 import blake3

def pages_hash(data: bytes, path: str) -> str:
    extension = pathlib.PurePosixPath(path).suffix.lstrip(".").encode("utf-8")
    return blake3(base64.b64encode(data) + extension).hexdigest()[:32]

def safe_relative_path(raw: str) -> pathlib.PurePosixPath:
    value = raw.lstrip("/")
    path = pathlib.PurePosixPath(value)
    if not value or path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"Unsafe manifest path: {raw!r}")
    return path

def fetch_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent":"Omega-ReadOnly-Recovery/1.0","Accept":"*/*","Accept-Encoding":"identity","Cache-Control":"no-cache","Pragma":"no-cache"}, method="GET")
    with urllib.request.urlopen(request, timeout=45) as response:
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP status {response.status} for {url}")
        return response.read(), {"status": response.status, "content_type": response.headers.get("Content-Type"), "content_encoding": response.headers.get("Content-Encoding"), "etag": response.headers.get("ETag"), "last_modified": response.headers.get("Last-Modified"), "cache_control": response.headers.get("Cache-Control"), "cf_cache_status": response.headers.get("CF-Cache-Status"), "age": response.headers.get("Age")}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/") + "/"
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Deployment base URL must be HTTPS")
    manifest_path = pathlib.Path(args.manifest)
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    output = pathlib.Path(args.output_dir)
    bundle = output / "bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema_version":"1.0",
        "created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_base_url":base_url,
        "manifest_file":manifest_path.name,
        "manifest_sha256":hashlib.sha256(manifest_bytes).hexdigest(),
        "verification_method":"BLAKE3(base64(file_bytes) + UTF-8 extension without leading dot), first 32 lowercase hex",
        "files":[],
        "verified":False
    }
    failures=[]
    for item in manifest["files"]:
        relative=safe_relative_path(item["path"])
        expected=item["pages_blake3"].lower()
        encoded=urllib.parse.quote(relative.as_posix(),safe="/")
        url=urllib.parse.urljoin(base_url,encoded)
        record={"path":"/"+relative.as_posix(),"url":url,"expected_pages_blake3":expected}
        try:
            data,response_meta=fetch_bytes(url)
            observed=pages_hash(data,relative.as_posix())
            record["response"] = response_meta
            record.update({"bytes":len(data),"observed_pages_blake3":observed,
                "sha256":hashlib.sha256(data).hexdigest(),"match":observed==expected})
            if observed==expected:
                dest=bundle.joinpath(*relative.parts)
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            else:
                failures.append(record["path"])
        except (urllib.error.URLError,TimeoutError,OSError,RuntimeError) as exc:
            record.update({"match":False,"error":str(exc)})
            failures.append(record["path"])
        receipt["files"].append(record)
    receipt["verified"]=not failures and len(receipt["files"])==len(manifest["files"])
    receipt["failed_paths"]=failures
    output.mkdir(parents=True,exist_ok=True)
    (output/"recovery-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    if not receipt["verified"]:
        print(json.dumps(receipt,indent=2))
        raise SystemExit(f"Verification failed for {len(failures)} path(s); no capsule archive created.")
    (bundle/"PRODUCTION-MANIFEST.json").write_bytes(manifest_bytes)
    (bundle/"RECOVERY-RECEIPT.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    archive=output/"omega-source-capsule.tar.gz"
    with tarfile.open(archive,"w:gz") as tar:
        tar.add(bundle,arcname="omega-source-capsule")
    print(f"VERIFIED: {len(receipt['files'])} files; capsule={archive}; bytes={archive.stat().st_size}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
