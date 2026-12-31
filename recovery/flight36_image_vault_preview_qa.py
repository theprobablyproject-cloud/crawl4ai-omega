import base64, hashlib, json, re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-image-vault-preview.json").read_text())
base=cfg["preview_url"].rstrip("/")
out={
 "mission_id":cfg.get("mission_id"),
 "preview_id":cfg["preview_id"],
 "preview_url":base,
 "captures":{},
 "checks":[],
 "viewports":{},
 "failed_requests":[],
 "console_errors":[]
}
def check(name,ok,details=None):
    out["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})
def digest(data):
    return hashlib.sha256(data).hexdigest()
with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={"width":1440,"height":1000})
    page=context.new_page()
    page.on("requestfailed",lambda r:out["failed_requests"].append({"url":r.url,"failure":r.failure}))
    page.on("console",lambda m:out["console_errors"].append(m.text) if m.type=="error" else None)
    for path in cfg["page_paths"]:
        url=base+path
        response=context.request.get(url,timeout=60000)
        body=response.body()
        final=response.url
        headers=response.headers
        raw=body.decode("utf-8",errors="replace")
        capture={
          "requested_url":url,"final_url":final,"status":response.status,
          "content_type":headers.get("content-type"),
          "content_encoding":headers.get("content-encoding","identity"),
          "response_bytes":len(body),"response_sha256":digest(body),
          "raw_html_base64":base64.b64encode(body).decode("ascii"),
          "stylesheets":[]
        }
        links=re.findall(r'<link\b[^>]*\bhref=["\']([^"\']+\.css(?:\?[^"\']*)?)["\'][^>]*>',raw,re.I)
        if cfg.get("capture_linked_css"):
            for href in sorted(set(links)):
                css_url=urljoin(final,href)
                css_response=context.request.get(css_url,timeout=60000)
                css_body=css_response.body()
                capture["stylesheets"].append({
                  "requested_url":css_url,"final_url":css_response.url,
                  "status":css_response.status,
                  "content_type":css_response.headers.get("content-type"),
                  "response_bytes":len(css_body),
                  "response_sha256":digest(css_body),
                  "raw_css_base64":base64.b64encode(css_body).decode("ascii")
                })
        out["captures"][path]=capture
        check(path+" returns HTTP 200",response.status==200,{"status":response.status,"final_url":final})
        if path==cfg.get("screenshot_path"):
            nav=page.goto(url,wait_until="domcontentloaded",timeout=60000)
            check("redesign preview browser navigation returns HTTP 200",nav is not None and nav.status==200,{"status":nav.status if nav else None})
            out["preview_dom"]=page.evaluate("""() => ({
              title:document.title,
              h1:document.querySelector('h1')?.innerText?.trim() || null,
              breadcrumb:[...document.querySelectorAll('nav.breadcrumbs li, nav[aria-label="Breadcrumb"] li')].map(x=>x.innerText.trim()),
              headerLinks:[...document.querySelectorAll('header nav a, .omega-nav a, nav.primary-nav a')].map(x=>x.innerText.trim()),
              bodyBackground:getComputedStyle(document.body).backgroundColor,
              headerBackground:document.querySelector('header') ? getComputedStyle(document.querySelector('header')).backgroundColor : null,
              vaultEntries:document.querySelectorAll('#vault-grid .vault-card').length,
              galleries:document.querySelectorAll('#vault-galleries .vault-gallery-card').length,
              rightsNotes:document.querySelectorAll('.vault-rights-note').length,
              stylesheets:[...document.querySelectorAll('link[rel="stylesheet"]')].map(x=>x.href)
            })""")
            for name,width,height in [("desktop",1440,1000),("tablet",768,1024),("mobile",390,844)]:
                page.set_viewport_size({"width":width,"height":height})
                page.wait_for_timeout(100)
                dims=page.evaluate("() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})")
                out["viewports"][name]=dims
                check(name+" no horizontal overflow",dims["scrollWidth"]<=dims["width"]+1,dims)
                page.screenshot(path=str(ROOT/("recovery/image-vault-"+name+".png")),full_page=False)
    check("no failed network requests",not out["failed_requests"],out["failed_requests"])
    check("no browser console errors",not out["console_errors"],out["console_errors"])
    browser.close()
out["passed"]=all(x["status"]=="PASS" for x in out["checks"])
out["check_count"]=len(out["checks"])
(ROOT/"recovery/candidates/flight36/image-vault-preview-qa.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({k:v for k,v in out.items() if k not in ("captures",)},indent=2))
if not out["passed"]:
    raise AssertionError("Image Vault D03 preview capture/QA failed")
