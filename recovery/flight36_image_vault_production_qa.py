import json, os, subprocess
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-image-vault-production.json").read_text())
base=cfg["production_url"].rstrip("/")
out={"production_deployment_id":cfg["production_deployment_id"],"production_url":base,"versioned_url":cfg["versioned_url"],"checks":[],"viewports":{},"failed_requests":[],"console_errors":[]}
def check(name,ok,details=None):
    out["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":1000})
    requests=[]
    page.on("request",lambda r:requests.append(r.url))
    page.on("requestfailed",lambda r:out["failed_requests"].append({"url":r.url,"failure":r.failure}))
    page.on("console",lambda m:out["console_errors"].append(m.text) if m.type=="error" else None)
    resp=page.goto(base+"/image-vault",wait_until="domcontentloaded",timeout=60000)
    check("Live production Image Vault returns HTTP 200",resp is not None and resp.status==200,{"status":resp.status if resp else None})
    check("existing Explore the collection heading retained",page.locator("#vault-heading").inner_text()=="Explore the collection")
    copy=page.locator("#vault-heading").locator("xpath=following-sibling::p[1]").inner_text()
    check("new concise copy is exact",copy==cfg["expected_copy"],{"actual":copy,"words":len(copy.split())})
    check("original long paragraph removed",cfg["old_copy"] not in page.locator("body").inner_text())
    rights=page.locator(".vault-rights-note")
    check("item-specific rights disclosure retained",rights.count()==1 and "Use rights are item-specific" in rights.inner_text())
    check("search and category controls retained",page.locator("#vault-search").count()==1 and page.locator("#vault-category").count()==1)
    entries=page.locator("#vault-grid .vault-card").count()
    galleries=page.locator("#vault-galleries .vault-gallery-card").count()
    check("catalogue entries retained",entries==cfg["expected_entry_count"],{"count":entries})
    check("curated galleries retained",galleries==cfg["expected_gallery_count"],{"count":galleries})
    check("initial catalogue and gallery states remain hidden",page.locator("#vault-grid").is_hidden() and page.locator("#vault-galleries").is_hidden())
    check("all existing DOM IDs are unique",page.evaluate("() => {const a=[...document.querySelectorAll('[id]')].map(x=>x.id);return a.length===new Set(a).size}"))
    for name,width,height in [("desktop",1440,1000),("tablet",768,1024),("mobile",390,844)]:
        page.set_viewport_size({"width":width,"height":height})
        page.wait_for_timeout(100)
        dims=page.evaluate("() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})")
        out["viewports"][name]=dims
        check(name+" no horizontal overflow",dims["scrollWidth"]<=dims["width"]+1,dims)
        page.screenshot(path=str(ROOT/("recovery/image-vault-production-"+name+".png")),full_page=False)
    origin=urlparse(base).netloc
    external=sorted(set(urlparse(u).netloc for u in requests if urlparse(u).scheme in ("http","https") and urlparse(u).netloc not in (origin,"res.cloudinary.com")))
    check("no unapproved external origins",not external,{"external_origins":external})
    check("no failed network requests",not out["failed_requests"],out["failed_requests"])
    check("no browser console errors",not out["console_errors"],out["console_errors"])
    browser.close()
out["passed"]=all(x["status"]=="PASS" for x in out["checks"])
out["check_count"]=len(out["checks"])
path=ROOT/"recovery/candidates/flight36/image-vault-production-qa.json"
path.write_text(json.dumps(out,indent=2)+"\n")
subprocess.run(["git","config","user.name","Project Omega QA"],cwd=ROOT,check=True)
subprocess.run(["git","config","user.email","theprobablyproject@gmail.com"],cwd=ROOT,check=True)
subprocess.run(["git","add",str(path.relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run(["git","commit","-m","Record Image Vault production browser QA [skip ci]"],cwd=ROOT,check=True)
subprocess.run(["git","push","origin","HEAD:"+os.environ["GITHUB_REF_NAME"]],cwd=ROOT,check=True)
print(json.dumps(out,indent=2))
if not out["passed"]:
    raise AssertionError("Image Vault preview QA failed")
