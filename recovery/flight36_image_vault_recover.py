#!/usr/bin/env python3
import base64, hashlib, json, os, subprocess
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from blake3 import blake3

ROOT=Path(__file__).resolve().parents[1]
BASE="https://a7918ca7.theprobablyproject.pages.dev"
PATH="/image-vault.html"
EXPECTED="d9ff4cc58797acdf8c0e411d28a8cb93"
req=Request(BASE+PATH,headers={"User-Agent":"Omega-ReadOnly-Recovery/2.1","Accept":"*/*","Accept-Encoding":"identity","Cache-Control":"no-cache","Pragma":"no-cache"})
with urlopen(req,timeout=40) as r:
    body=r.read()
    final=r.geturl()
    status=r.status
    headers=r.headers
parsed=urlparse(final)
assert status==200,(status,final)
assert parsed.hostname=="a7918ca7.theprobablyproject.pages.dev",(final,)
assert parsed.path in ("/image-vault","/image-vault.html"),(final,)
assert (headers.get("Content-Encoding") or "identity").lower()=="identity",headers.get("Content-Encoding")
assert (headers.get("Content-Type") or "").lower().startswith("text/html"),headers.get("Content-Type")
body.decode("utf-8",errors="strict")
def pages_key(data,path):
    ext=path.rsplit(".",1)[1] if "." in path.rsplit("/",1)[-1] else ""
    return blake3((base64.b64encode(data).decode("ascii")+ext).encode("ascii")).hexdigest()[:32]
actual=pages_key(body,PATH)
out=ROOT/"recovery/candidates/flight36/image-vault.html"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes(body)
receipt={
 "mission":"Flight 36 Image Vault concise-copy correction",
 "source_type":"deployment-specific current-production HTTP response",
 "exact_source_recovery":actual==EXPECTED,
 "source_deployment":"a7918ca7-d42d-4bb9-9e45-b35f236c9f01",
 "requested_url":BASE+PATH,"final_url":final,"status":status,
 "content_type":headers.get("Content-Type"),
 "content_encoding":headers.get("Content-Encoding") or "identity",
 "response_bytes":len(body),
 "response_sha256":hashlib.sha256(body).hexdigest(),
 "expected_pages_blake3":EXPECTED,
 "response_pages_blake3":actual,
 "pages_hash_match":actual==EXPECTED,
 "classification":"exact source bytes" if actual==EXPECTED else "approved page reconstruction from current production HTTP response"
}
(ROOT/"recovery/candidates/flight36/image-vault-recovery-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
subprocess.run(["git","config","user.name","Project Omega Recovery"],cwd=ROOT,check=True)
subprocess.run(["git","config","user.email","theprobablyproject@gmail.com"],cwd=ROOT,check=True)
subprocess.run(["git","add",str(out.relative_to(ROOT)),str((ROOT/"recovery/candidates/flight36/image-vault-recovery-receipt.json").relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run(["git","commit","-m","Flight 36 recover current Image Vault page source [skip ci]"],cwd=ROOT,check=True)
subprocess.run(["git","push","origin","HEAD:"+os.environ["GITHUB_REF_NAME"]],cwd=ROOT,check=True)
print(json.dumps(receipt,indent=2))
