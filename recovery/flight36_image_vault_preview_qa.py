import base64, hashlib, json
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-image-vault-preview.json").read_text())
base=cfg["preview_url"].rstrip("/")
out={"mission_id":cfg.get("mission_id"),"preview_id":cfg["preview_id"],"preview_url":base,
     "captures":{},"dom":{},"checks":[],"viewports":{},"failed_requests":[],"console_errors":[],"external_origins":[]}
def check(name,ok,details=None):
    out["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})
def sha(data): return hashlib.sha256(data).hexdigest()
with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={"width":1440,"height":1000})
    page=context.new_page()
    requests=[]
    page.on("request",lambda r:requests.append(r.url))
    page.on("requestfailed",lambda r:out["failed_requests"].append({"url":r.url,"failure":r.failure}))
    page.on("console",lambda m:out["console_errors"].append(m.text) if m.type=="error" else None)
    for path in cfg.get("page_paths",["/image-vault.html"]):
        url=base+path
        response=context.request.get(url,timeout=60000)
        body=response.body()
        final=response.url
        raw=body.decode("utf-8",errors="replace")
        capture={"requested_url":url,"final_url":final,"status":response.status,
          "content_type":response.headers.get("content-type"),"response_bytes":len(body),"response_sha256":sha(body),"stylesheets":[]}
        if path in cfg.get("capture_html_paths",[]):
            capture["raw_html_base64"]=base64.b64encode(body).decode("ascii")
        if path in cfg.get("capture_css_paths",[]):
            import re
            links=re.findall(r'<link\b[^>]*\bhref=["\']([^"\']+\.css(?:\?[^"\']*)?)["\'][^>]*>',raw,re.I)
            for href in sorted(set(links)):
                css_url=urljoin(final,href)
                css_response=context.request.get(css_url,timeout=60000)
                css_body=css_response.body()
                capture["stylesheets"].append({"url":css_response.url,"status":css_response.status,
                  "bytes":len(css_body),"sha256":sha(css_body),
                  "raw_css_base64":base64.b64encode(css_body).decode("ascii")})
        out["captures"][path]=capture
        check(path+" HTTP 200",response.status==200,{"status":response.status,"final_url":final})
        if path in cfg.get("metadata_paths",cfg.get("page_paths",[])):
            nav=page.goto(url,wait_until="domcontentloaded",timeout=60000)
            check(path+" browser navigation HTTP 200",nav is not None and nav.status==200,{"status":nav.status if nav else None})
            out["dom"][path]=page.evaluate("""() => {
              const primary=document.querySelector('nav.tpp-desktop-nav, nav[aria-label="Primary navigation"]');
              const footer=document.querySelector('nav.tpp-footer-nav, nav[aria-label="Footer navigation"]');
              const crumb=document.querySelector('nav.breadcrumbs, nav[aria-label="Breadcrumb"]');
              const eyebrow=document.querySelector('.tpp-page-hero .eyebrow, .eyebrow');
              const heading=document.querySelector('#vault-heading');
              return {
                title:document.title,h1:document.querySelector('h1')?.innerText?.trim()||null,
                bodyClass:document.body.className,
                breadcrumb:crumb?[...crumb.querySelectorAll('li')].map(x=>x.innerText.trim()):[],
                headerLinks:primary?[...primary.querySelectorAll('a')].map(x=>x.innerText.trim()):[],
                footerLinks:footer?[...footer.querySelectorAll('a')].map(x=>x.innerText.trim()):[],
                activeNav:primary?.querySelector('a[aria-current="page"]')?.innerText?.trim()||null,
                eyebrow:eyebrow?.innerText?.trim()||null,
                copy:heading?.nextElementSibling?.innerText?.trim()||null,
                bodyBackground:getComputedStyle(document.body).backgroundColor,
                headerBackground:document.querySelector('header')?getComputedStyle(document.querySelector('header')).backgroundColor:null,
                stylesheets:[...document.querySelectorAll('link[rel="stylesheet"]')].map(x=>new URL(x.href).pathname),
                vaultEntries:document.querySelectorAll('#vault-grid .vault-card').length,
                galleries:document.querySelectorAll('#vault-galleries .vault-gallery-card').length,
                rightsNotes:document.querySelectorAll('.vault-rights-note').length,
                rightsText:[...document.querySelectorAll('.vault-rights-note')].map(x=>x.innerText.trim()),
                searchControl:!!document.querySelector('#vault-search'),
                categoryControl:!!document.querySelector('#vault-category'),
                gridHidden:document.querySelector('#vault-grid')?.hidden===true,
                galleriesHidden:document.querySelector('#vault-galleries')?.hidden===true,
                uniqueIds:(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return ids.length===new Set(ids).size})()
              };
            }""")
            if path==cfg.get("screenshot_path"):
                for name,width,height in [("desktop",1440,1000),("tablet",768,1024),("mobile",390,844)]:
                    page.set_viewport_size({"width":width,"height":height})
                    page.wait_for_timeout(150)
                    dims=page.evaluate("() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})")
                    out["viewports"][name]=dims
                    check(name+" no horizontal overflow",dims["scrollWidth"]<=dims["width"]+1,dims)
                    page.screenshot(path=str(ROOT/("recovery/image-vault-"+name+".png")),full_page=False)
    origin=urlparse(base).netloc
    external=sorted(set(urlparse(u).netloc for u in requests if urlparse(u).scheme in ("http","https") and urlparse(u).netloc not in (origin,*cfg.get("allowed_external_origins",["res.cloudinary.com"]))))
    out["external_origins"]=external
    check("no unapproved external origins",not external,{"external_origins":external})
    check("no failed network requests",not out["failed_requests"],out["failed_requests"])
    check("no browser console errors",not out["console_errors"],out["console_errors"])
    if cfg.get("expected_breadcrumb"):
        v=out["dom"]["/image-vault.html"]
        check("breadcrumb is Home / Image Vault",v["breadcrumb"]==cfg["expected_breadcrumb"],v["breadcrumb"])
        check("shared primary navigation matches references",v["headerLinks"]==cfg["expected_header_links"],v["headerLinks"])
        check("shared footer navigation matches references",v["footerLinks"]==cfg["expected_footer_links"],v["footerLinks"])
        check("Image Vault is active in primary navigation",v["activeNav"]=="Image Vault",v["activeNav"])
        check("warm editorial body class retained",all(x in v["bodyClass"].split() for x in cfg["expected_body_classes"]),v["bodyClass"])
        check("hero eyebrow no longer uses Discover",v["eyebrow"]==cfg["expected_eyebrow"],v["eyebrow"])
        check("19-word collection copy is exact",v["copy"]==cfg["expected_copy"],{"actual":v["copy"],"words":len((v["copy"] or "").split())})
        check("legacy 78-entry paragraph removed",cfg["old_copy"] not in v["copy"],None)
        check("bright editorial stylesheets loaded",set(cfg["expected_stylesheet_paths"]).issubset(set(v["stylesheets"])) and not any("omega-noir" in x or "tpp-redesign-system" in x for x in v["stylesheets"]),v["stylesheets"])
        ref=out["dom"]["/archive.html"]
        check("Image Vault background matches Story Archive reference",v["bodyBackground"]==ref["bodyBackground"]==cfg["expected_body_background"],{"image_vault":v["bodyBackground"],"reference":ref["bodyBackground"]})
        check("Image Vault header matches Story Archive reference",v["headerBackground"]==ref["headerBackground"]==cfg["expected_header_background"],{"image_vault":v["headerBackground"],"reference":ref["headerBackground"]})
        check("79 catalogue entries retained",v["vaultEntries"]==cfg["expected_entry_count"],v["vaultEntries"])
        check("two curated galleries retained",v["galleries"]==cfg["expected_gallery_count"],v["galleries"])
        check("item-specific rights disclosure retained",v["rightsNotes"]==1 and any(cfg["expected_rights_phrase"] in x for x in v["rightsText"]),v["rightsText"])
        check("search and category controls retained",v["searchControl"] and v["categoryControl"],{"search":v["searchControl"],"category":v["categoryControl"]})
        check("catalogue and galleries initially hidden",v["gridHidden"] and v["galleriesHidden"],{"gridHidden":v["gridHidden"],"galleriesHidden":v["galleriesHidden"]})
        check("all DOM IDs are unique",v["uniqueIds"],v["uniqueIds"])
        for path in cfg.get("reference_paths",[]):
            refdom=out["dom"].get(path,{})
            check(path+" reference shell links match",refdom.get("headerLinks")==cfg["expected_header_links"] and refdom.get("footerLinks")==cfg["expected_footer_links"],{"header":refdom.get("headerLinks"),"footer":refdom.get("footerLinks")})
    browser.close()
out["passed"]=all(x["status"]=="PASS" for x in out["checks"])
out["check_count"]=len(out["checks"])
(ROOT/"recovery/candidates/flight36/image-vault-preview-qa.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"mission_id":out["mission_id"],"preview_id":out["preview_id"],"passed":out["passed"],"check_count":out["check_count"],"checks":out["checks"],"dom":{k:{x:v for x,v in d.items() if x not in ("headerHtml","footerHtml")} for k,d in out["dom"].items()},"viewports":out["viewports"],"external_origins":out["external_origins"],"failed_requests":out["failed_requests"],"console_errors":out["console_errors"]},indent=2))
if not out["passed"]: raise AssertionError("Image Vault D03 preview QA failed")
