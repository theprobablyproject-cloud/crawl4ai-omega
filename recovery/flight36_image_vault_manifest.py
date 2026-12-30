#!/usr/bin/env python3
import base64, hashlib, json, os, subprocess
from pathlib import Path
from blake3 import blake3
ROOT=Path(__file__).resolve().parents[1]
candidate=ROOT/"recovery/candidates/flight36/image-vault.html"
receipt_path=ROOT/"recovery/candidates/flight36/image-vault-copy-receipt.json"
manifest_path=ROOT/"recovery/flight36-image-vault-production-manifest.json"
data=candidate.read_bytes()
text=data.decode("utf-8",errors="strict")
old="Browse 79 individual image entries, including original project artwork, published node visuals and official TPP brand materials. Development variants and prototypes remain clearly labeled; original Dropbox masters are preserved. Search by title, subject, creator or descriptive text, or filter the artwork by one of five subcategories. The artwork collection brings original TPP creations, published Node visuals and Constellation Registry artwork together. Official logos and business materials remain in a separate Brand &amp; Business collection. Original Dropbox masters remain preserved; this page uses Cloudinary and Cloudflare Pages delivery copies for display."
new="Browse TPP artwork, published Node visuals, Constellation images and brand assets. Each entry retains its credits, rights and provenance."
assert old not in text, "Original paragraph unexpectedly remains"
assert text.count(new)==1, "Replacement must occur exactly once"
def pages_key(content,path):
    ext=path.rsplit(".",1)[1] if "." in path.rsplit("/",1)[-1] else ""
    return blake3((base64.b64encode(content).decode("ascii")+ext).encode("ascii")).hexdigest()[:32]
key=pages_key(data,"/image-vault.html")
manifest=json.loads(manifest_path.read_text())
files=manifest["files"]\nbaseline_files=dict(files)
assert manifest["deployment_id"]=="a7918ca7-d42d-4bb9-9e45-b35f236c9f01"
assert manifest["path_count"]==303 and len(files)==303
old_key=files["/image-vault.html"]
files["/image-vault.html"]=key
changed=[p for p in files if files[p]!=baseline_files.get(p)]
assert changed==["/image-vault.html"],changed
out={**manifest,"record_type":"complete candidate manifest for one-path Image Vault copy correction","base_deployment_id":manifest["deployment_id"],"changed_paths":["/image-vault.html"],"files":files}
out_path=ROOT/"recovery/candidates/flight36/image-vault-copy-manifest.json"
out_path.write_text(json.dumps(out,indent=2)+"\n")
receipt=json.loads(receipt_path.read_text())
receipt.update({"candidate_bytes":len(data),"candidate_sha256":hashlib.sha256(data).hexdigest(),"candidate_pages_blake3":key,"previous_pages_blake3":old_key,"manifest_path_count":len(files),"manifest_unique_hashes":len(set(files.values())),"manifest_changed_paths":["/image-vault.html"],"preview_ready":True})
receipt_path.write_text(json.dumps(receipt,indent=2)+"\n")
subprocess.run(["git","config","user.name","Project Omega Recovery"],cwd=ROOT,check=True)
subprocess.run(["git","config","user.email","theprobablyproject@gmail.com"],cwd=ROOT,check=True)
subprocess.run(["git","add",str(out_path.relative_to(ROOT)),str(receipt_path.relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run(["git","commit","-m","Build full-manifest Image Vault copy candidate [skip ci]"],cwd=ROOT,check=True)
subprocess.run(["git","push","origin","HEAD:"+os.environ["GITHUB_REF_NAME"]],cwd=ROOT,check=True)
print(json.dumps({"candidate_bytes":len(data),"candidate_sha256":hashlib.sha256(data).hexdigest(),"pages_blake3":key,"previous_pages_blake3":old_key,"manifest_paths":len(files),"unique_hashes":len(set(files.values())),"changed_paths":["/image-vault.html"]},indent=2))
