import base64, hashlib, json, re
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-image-vault-preview.json").read_text())
base=cfg["preview_url"].rstrip("/")
out={"mission_id":cfg.get("mission_id"),"preview_id":cfg["preview_id"],"preview_url":base,
     "captures":{},"dom":{},"checks":[],"viewports":{},"failed_requests":[],"console_errors":[]}
def check(name,ok,details=None):
    out["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})
def sha(data): return hashlib.sha256(data).hexdigest()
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
        capture={"requested_url":url,"final_url":final,"status":response.status,
          "content_type":headers.get("content-type"),"content_encoding":headers.get("content-encoding","identity"),
          "response_bytes":len(body),"response_sha256":sha(body)}
        if path in cfg.get("capture_html_paths",[]):
            capture["raw_html_base64"]=base64.b64encode(body).decode("ascii")
        capture["stylesheets"]=[]
        if path in cfg.get("capture_css_paths",[]):
            links=re.findall(r'<link\b[^>]*\bhref=["\']([^"\']+\.css(?:\?[^"\']*)?)["\'][^>]*>',raw,re.I)
            for href in sorted(set(links)):
                css_url=urljoin(final,href)
                css_response=context.request.get(css_url,timeout=60000)
                css_body=css_response.body()
                css={"requested_url":css_url,"final_url":css_response.url,"status":css_response.status,
                     "content_type":css_response.headers.get("content-type"),"response_bytes":len(css_body),
                     "response_sha256":sha(css_body)}
                css["raw_css_base64"]=base64.b64encode(css_body).decode("ascii")
                capture["stylesheets"].append(css)
        out["captures"][path]=capture
        check(path+" returns HTTP 200",response.status==200,{"status":response.status,"final_url":final})
        if path in cfg.get("metadata_paths",[]):
            nav=page.goto(url,wait_until="domcontentloaded",timeout=60000)
            check(path+" browser navigation returns HTTP 200",nav is not None and nav.status==200,{"status":nav.status if nav else None})
            out["dom"][path]=page.evaluate("""() => {
              const primary=document.querySelector('nav[aria-label="Primary navigation"], nav.tpp-desktop-nav, header nav');
              const footer=document.querySelector('nav[aria-label="Footer navigation"], nav.tpp-footer-nav');
              return {
                title:document.title,h1:document.querySelector('h1')?.innerText?.trim()||null,
                breadcrumb:[...document.querySelectorAll('nav.breadcrumbs li, nav[aria-label="Breadcrumb"] li')].map(x=>x.innerText.trim()),
                headerLinks:primary?[...primary.querySelectorAll('a')].map(x=>x.innerText.trim()):[],
                footerLinks:footer?[...footer.querySelectorAll('a')].map(x=>x.innerText.trim()):[],
                headerHtml:primary?.outerHTML||null,footerHtml:footer?.outerHTML||null,
                bodyBackground:getComputedStyle(document.body).backgroundColor,
                headerBackground:document.querySelector('header')?getComputedStyle(document.querySelector('header')).backgroundColor:null,
                vaultEntries:document.querySelectorAll('#vault-grid .vault-card').length,
                galleries:document.querySelectorAll('#vault-galleries .vault-gallery-card').length,
                rightsNotes:document.querySelectorAll('.vault-rights-note').length,
                stylesheets:[...document.querySelectorAll('link[rel="stylesheet"]')].map(x=>x.href)
              }
            }""")
            if path==cfg.get("screenshot_path"):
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
print(json.dumps({"mission_id":out["mission_id"],"preview_id":out["preview_id"],"passed":out["passed"],"check_count":out["check_count"],"dom":{k:{x:v for x,v in d.items() if x not in ("headerHtml","footerHtml")} for k,d in out["dom"].items()},"viewports":out["viewports"],"failed_requests":out["failed_requests"],"console_errors":out["console_errors"]},indent=2))
if not out["passed"]: raise AssertionError("Image Vault D03 reference capture/QA failed")
