#!/usr/bin/env python3
"""Build two tightly scoped Flight 36 page reconstructions from current live HTML responses.
The response bytes are not treated as exact Pages source: Cloudflare clean-URL routing changes
the final route and the Pages BLAKE3 does not match. This is explicitly a reconstruction basis.
"""
from __future__ import annotations
import base64, hashlib, json, os, re, subprocess, sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from blake3 import blake3

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://0a063ff8.theprobablyproject.pages.dev"
MANIFEST = json.loads((ROOT / "recovery/flight36-production-baseline-20261230.json").read_text())
OUT = ROOT / "recovery/candidates/flight36"
OUT.mkdir(parents=True, exist_ok=True)

def get_live(path: str, expected_final: str) -> tuple[str, dict]:
    url = BASE + path
    req = Request(url, headers={"User-Agent": "Omega-ReadOnly-Recovery/2.0", "Accept": "*/*", "Accept-Encoding": "identity", "Cache-Control": "no-cache", "Pragma": "no-cache"})
    with urlopen(req, timeout=30) as response:
        body = response.read()
        final = response.geturl()
        headers = response.headers
        status = response.status
    parsed = urlparse(final)
    assert status == 200, (path, status)
    assert parsed.hostname == "0a063ff8.theprobablyproject.pages.dev", (path, final)
    assert parsed.path == expected_final, (path, final)
    assert (headers.get("Content-Encoding") or "identity").lower() == "identity", (path, headers.get("Content-Encoding"))
    assert (headers.get("Content-Type") or "").lower().startswith("text/html"), (path, headers.get("Content-Type"))
    text = body.decode("utf-8", errors="strict")
    return text, {"requested_url": url, "final_url": final, "status": status, "content_type": headers.get("Content-Type"), "content_encoding": headers.get("Content-Encoding") or "identity", "response_bytes": len(body), "response_sha256": hashlib.sha256(body).hexdigest()}

archive, a_meta = get_live("/archive.html", "/archive")
assert archive.count('id="archive-search-form"') == 1
assert archive.count('id="archive-search"') == 1
assert archive.count('id="archive-clear"') == 1
assert 'id="archive-search-results" hidden' in archive
assert "engaged=false" in archive
assert "archive-directory-source" in archive
assert 'id="flight36-archive-search-sizing"' not in archive
style = """<style id="flight36-archive-search-sizing">
#archive-search-form input#archive-search {
  flex: 0 1 42%;
  width: 42%;
  max-width: 28rem;
}
@media (max-width: 640px) {
  #archive-search-form input#archive-search {
    flex-basis: 50%;
    width: 50%;
    max-width: none;
  }
}
</style>"""
assert archive.count("</head>") == 1
archive_candidate = archive.replace("</head>", style + "\\n</head>", 1)
assert archive_candidate.count('id="archive-search-form"') == 1
assert archive_candidate.count('id="archive-search"') == 1
assert 'id="archive-search-results" hidden' in archive_candidate
assert "engaged=false" in archive_candidate

editorial, e_meta = get_live("/editorial-web.html", "/editorial-web")
feature = re.compile(r'<p class="editorial-note">MARVEL 2027–2029 COVERAGE:.*?</p>', re.S)
editorial_candidate, removed = feature.subn("", editorial)
assert removed == 1, f"Expected one Marvel coverage feature, removed {removed}"
assert editorial.count('<article class="path-card"') == 72
assert editorial_candidate.count('<article class="path-card"') == 72
marvel_pattern = re.compile(r'data-categories="[^"]*marvel-projects[^"]*"')
assert len(marvel_pattern.findall(editorial)) == 13
assert len(marvel_pattern.findall(editorial_candidate)) == 13
assert 'value="marvel-projects"' in editorial_candidate
assert 'id="editorial-record-source"' in editorial_candidate
assert "MARVEL 2027–2029 COVERAGE:" not in editorial_candidate
assert editorial[:feature.search(editorial).start()] + editorial[feature.search(editorial).end():] == editorial_candidate

def pages_key(content: bytes, path: str) -> str:
    extension = path.rsplit(".", 1)[1] if "." in path.rsplit("/",1)[-1] else ""
    value = base64.b64encode(content).decode("ascii") + extension
    return blake3(value.encode("ascii")).hexdigest()[:32]

archive_bytes = archive_candidate.encode("utf-8")
editorial_bytes = editorial_candidate.encode("utf-8")
a_key = pages_key(archive_bytes, "/archive.html")
e_key = pages_key(editorial_bytes, "/editorial-web.html")
full = dict(MANIFEST["files"])
full["/archive.html"] = a_key
full["/editorial-web.html"] = e_key
assert len(full) == MANIFEST["path_count"] == 303
assert set(full) == set(MANIFEST["files"])
for protected in ["/index.html", "/constellation.html", "/image-vault.html", "/research.html",
                  "/data/editorial-web/v1/nodes.json", "/data/editorial-web/v1/aliases.json",
                  "/data/editorial-web/v1/connections.json", "/data/editorial-web/v1/evidence.json"]:
    assert full[protected] == MANIFEST["files"][protected], protected

(OUT / "archive.html").write_bytes(archive_bytes)
(OUT / "editorial-web.html").write_bytes(editorial_bytes)
receipt = {
  "flight":"36",
  "source_type":"approved reconstruction from current Cloudflare production HTTP page responses",
  "exact_source_recovery":False,
  "deployment_id":MANIFEST["deployment_id"],
  "baseline_path_count":MANIFEST["path_count"],
  "changed_paths":["/archive.html","/editorial-web.html"],
  "archive":{"source":a_meta,"candidate_bytes":len(archive_bytes),"pages_blake3":a_key,"sha256":hashlib.sha256(archive_bytes).hexdigest(),"change":"one page-scoped inline search-width style block; existing form, filter controls, empty initial results and script preserved"},
  "editorial_web":{"source":e_meta,"candidate_bytes":len(editorial_bytes),"pages_blake3":e_key,"sha256":hashlib.sha256(editorial_bytes).hexdigest(),"change":"remove exactly one Marvel 2027–2029 editorial-note paragraph; preserve all 72 record cards, 13 Marvel category cards, category filter and detail links"},
  "protected_paths_unchanged":[p for p in full if p not in ["/archive.html","/editorial-web.html"]],
  "protected_data_hashes_unchanged":True,
  "full_manifest":full
}
(OUT / "flight36-reconstruction-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
# Preserve the reconstruction candidates and receipt in the isolated recovery branch as a transfer checkpoint.
subprocess.run(["git","config","user.name","Project Omega Recovery"],cwd=ROOT,check=True)
subprocess.run(["git","config","user.email","theprobablyproject@gmail.com"],cwd=ROOT,check=True)
subprocess.run(["git","add",str(OUT.relative_to(ROOT))],cwd=ROOT,check=True)
diff = subprocess.run(["git","diff","--cached","--quiet"], cwd=ROOT, check=False)
if diff.returncode == 1:
    subprocess.run(["git","commit","-m","Flight 36 reconstructed page candidates [skip ci]"],cwd=ROOT,check=True)
    subprocess.run(["git","push","origin", "HEAD:" + os.environ["GITHUB_REF_NAME"]],cwd=ROOT,check=True)
elif diff.returncode == 0:
    print("Candidate files are unchanged; no recovery-branch commit required.")
else:
    raise RuntimeError("Unable to inspect staged candidate changes")
print(json.dumps({"candidate_files":[str(OUT/"archive.html"),str(OUT/"editorial-web.html")],"receipt":str(OUT/"flight36-reconstruction-receipt.json"),"archive_key":a_key,"editorial_key":e_key,"manifest_count":len(full),"exact_source_recovery":False},indent=2))
