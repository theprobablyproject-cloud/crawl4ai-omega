import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-preview.json").read_text())
deployment_id=cfg.get("deployment_id",cfg.get("preview_id"))
target_url=cfg.get("target_url",cfg.get("preview_url"))
base=target_url.rstrip("/")
shot_dir=ROOT/"recovery/flight36-preview-qa"
shot_dir.mkdir(parents=True,exist_ok=True)
results={"deployment_id":deployment_id,"target_type":cfg.get("target_type","preview"),"target_url":base,"source_type":cfg.get("source_type"),"checks":[],"route_statuses":{}}

def check(name,ok,details=None):
    results["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})

def external_urls(urls,origin):
    return sorted(set(u for u in urls if urlparse(u).scheme in ("http","https") and urlparse(u).netloc!=origin))

with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":900})
    requests=[]
    failed_requests=[]
    console_errors=[]
    page.on("request",lambda req: requests.append(req.url))
    page.on("requestfailed",lambda req: failed_requests.append({"url":req.url,"failure":req.failure}))
    page.on("console",lambda msg: console_errors.append(msg.text) if msg.type=="error" else None)

    r=page.goto(base+"/archive",wait_until="domcontentloaded",timeout=60000)
    check("archive HTTP 200",r is not None and r.status==200,{"status":r.status if r else None})
    page.locator("#archive-search-form").wait_for(state="visible")
    check("archive initial results hidden",page.locator("#archive-search-results").is_hidden())
    body_start=page.locator("body").inner_text().lstrip()[:80]
    check("archive has no stray literal backslash-n",not body_start.startswith("\\n"),{"body_start":body_start})

    form=page.locator("#archive-search-form").bounding_box()
    inp=page.locator("#archive-search").bounding_box()
    ratio=(inp["width"]/form["width"]) if form and inp else 0
    check("archive desktop search width approximately half",0.34<=ratio<=0.49,{"input_to_form_ratio":round(ratio,3),"input_width":inp["width"] if inp else None,"form_width":form["width"] if form else None})
    desktop=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    check("archive desktop no horizontal overflow",desktop["scroll"]<=desktop["width"]+1,desktop)
    page.screenshot(path=str(shot_dir/"archive-desktop.png"),full_page=False)
    page.locator("#archive-search-form").scroll_into_view_if_needed()
    page.locator("#archive-search-form").screenshot(path=str(shot_dir/"archive-search-form-desktop.png"))

    page.set_viewport_size({"width":768,"height":1024})
    page.wait_for_timeout(150)
    tablet=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    tform=page.locator("#archive-search-form").bounding_box()
    tinput=page.locator("#archive-search").bounding_box()
    tratio=tinput["width"]/tform["width"] if tinput and tform else 0
    check("archive tablet no horizontal overflow",tablet["scroll"]<=tablet["width"]+1,tablet)
    check("archive tablet field responsive",0.34<=tratio<=0.49,{"input_to_form_ratio":round(tratio,3)})
    page.locator("#archive-search-form").scroll_into_view_if_needed()
    page.locator("#archive-search-form").screenshot(path=str(shot_dir/"archive-search-form-tablet.png"))

    page.set_viewport_size({"width":1440,"height":900})
    page.locator("#archive-search").fill("Wonders of the Sea")
    page.locator("#archive-search-form button[type='submit']").click()
    try:
        page.wait_for_function("document.querySelector('#archive-search-results') && document.querySelector('#archive-search-results').children.length > 0",timeout=30000)
        count=page.locator("#archive-search-results").locator("*").count()
        result_text=page.locator("#archive-search-results").inner_text()
        check("archive Search reveals the known story",count>0 and "Wonders of the Sea" in result_text,{"result_descendant_count":count,"result_text":result_text[:1200],"status":page.locator("#archive-search-status").inner_text()})
    except Exception as e:
        check("archive Search reveals the known story",False,{"error":str(e),"status":page.locator("#archive-search-status").inner_text()})

    page.locator("#archive-clear").click()
    try:
        page.wait_for_function("document.querySelector('#archive-search-results').hidden",timeout=10000)
    except Exception as e:
        check("archive Clear restores empty state",False,{"error":str(e)})
    check("archive Clear restores empty state",page.locator("#archive-search").input_value()=="" and page.locator("#archive-search-results").is_hidden())

    page.set_viewport_size({"width":390,"height":844})
    page.reload(wait_until="domcontentloaded")
    mobile=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    mform=page.locator("#archive-search-form").bounding_box()
    minput=page.locator("#archive-search").bounding_box()
    mratio=minput["width"]/mform["width"] if minput and mform else 0
    check("archive mobile no horizontal overflow",mobile["scroll"]<=mobile["width"]+1,mobile)
    check("archive mobile field responsive",0.40<=mratio<=0.60,{"input_to_form_ratio":round(mratio,3)})
    page.locator("#archive-search-form").scroll_into_view_if_needed()
    page.locator("#archive-search-form").screenshot(path=str(shot_dir/"archive-search-form-mobile.png"))
    page.screenshot(path=str(shot_dir/"archive-mobile.png"),full_page=False)

    archive_request_count=len(requests)
    archive_origin=urlparse(base).netloc
    archive_external=external_urls(requests[:archive_request_count],archive_origin)
    archive_approved=["https://res.cloudinary.com/c0ovhqie/image/upload/v1797459572/omega-noir-raven-library-01.png"]
    archive_unexpected=[u for u in archive_external if u not in archive_approved]
    check("archive no unintended third-party network requests",not archive_unexpected,{"observed_external":archive_external,"approved_external":archive_approved,"unexpected_external":archive_unexpected,"request_count":archive_request_count})
    check("archive no failed network requests",not failed_requests,{"failed_requests":failed_requests})
    check("archive no browser console errors",not console_errors,{"console_errors":console_errors})

    page.set_viewport_size({"width":1440,"height":900})
    editorial_request_start=len(requests)
    editorial_failed_start=len(failed_requests)
    editorial_console_start=len(console_errors)
    r=page.goto(base+"/editorial-web",wait_until="domcontentloaded",timeout=60000)
    check("Editorial Web HTTP 200",r is not None and r.status==200,{"status":r.status if r else None})
    page.wait_for_timeout(300)
    body=page.locator("body").inner_text()
    check("Marvel 2027–2029 feature note removed","MARVEL 2027–2029 COVERAGE:" not in body)
    counts=page.evaluate("""() => { const t=document.querySelector('#editorial-record-source'); const cards=t?.content?.querySelectorAll('article.path-card')||[]; const marvel=[...cards].filter(x=>(x.getAttribute('data-categories')||'').split(/\\s+/).includes('marvel-projects')); return {cards:cards.length,marvel:marvel.length,option:!!document.querySelector('#editorial-category option[value="marvel-projects"]'),resultsHidden:document.querySelector('#editorial-grid').hidden}; }""")
    check("Editorial Web preserves 72 records and 13 Marvel cards",counts["cards"]==72 and counts["marvel"]==13 and counts["option"],counts)
    check("Editorial Web initial results hidden",counts["resultsHidden"])
    editorial_desktop=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    check("Editorial Web desktop no horizontal overflow",editorial_desktop["scroll"]<=editorial_desktop["width"]+1,editorial_desktop)
    page.screenshot(path=str(shot_dir/"editorial-web-desktop.png"),full_page=False)

    page.set_viewport_size({"width":768,"height":1024})
    page.wait_for_timeout(150)
    editorial_tablet=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    check("Editorial Web tablet no horizontal overflow",editorial_tablet["scroll"]<=editorial_tablet["width"]+1,editorial_tablet)
    page.screenshot(path=str(shot_dir/"editorial-web-tablet.png"),full_page=False)

    page.set_viewport_size({"width":390,"height":844})
    page.wait_for_timeout(150)
    editorial_mobile=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    check("Editorial Web mobile no horizontal overflow",editorial_mobile["scroll"]<=editorial_mobile["width"]+1,editorial_mobile)
    page.screenshot(path=str(shot_dir/"editorial-web-mobile.png"),full_page=False)

    page.set_viewport_size({"width":1440,"height":900})
    page.locator("#editorial-category").select_option("marvel-projects")
    page.wait_for_function("!document.querySelector('#editorial-grid').hidden",timeout=15000)
    visible_count=page.locator("#editorial-grid .path-card").count()
    check("Editorial Web Marvel filter remains functional",visible_count==13,{"visible_marvel_cards":visible_count})
    page.screenshot(path=str(shot_dir/"editorial-web-marvel-filter.png"),full_page=False)

    editorial_external=external_urls(requests[editorial_request_start:],urlparse(base).netloc)
    editorial_approved=["https://res.cloudinary.com/c0ovhqie/image/upload/v1797552242/omega-noir-creator-spotlight-01.png"]
    editorial_unexpected=[u for u in editorial_external if u not in editorial_approved]
    check("Editorial Web external requests limited to approved artwork",not editorial_unexpected,{"observed_external":editorial_external,"approved_external":editorial_approved,"unexpected_external":editorial_unexpected})
    check("Editorial Web no failed network requests",len(failed_requests)==editorial_failed_start,{"new_failed_requests":failed_requests[editorial_failed_start:]})
    check("Editorial Web no browser console errors",len(console_errors)==editorial_console_start,{"new_console_errors":console_errors[editorial_console_start:]})

    routes=list(dict.fromkeys(cfg["flight131_routes"]+cfg["marvel_related_node_routes"]+cfg["regression_routes"]))
    for path in routes:
        rr=page.request.get(base+path,timeout=30000)
        results["route_statuses"][path]=rr.status
    failed={k:v for k,v in results["route_statuses"].items() if v!=200}
    check("protected and connected routes remain HTTP 200",not failed,{"tested":len(routes),"failed":failed})
    browser.close()

results["route_count"]=len(results["route_statuses"])
results["passed"]=all(x["status"]=="PASS" for x in results["checks"])
(ROOT/"recovery/flight36-preview-qa.json").write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
if not results["passed"]:
    raise AssertionError("Flight 36 preview QA failed; inspect recovery/flight36-preview-qa.json and screenshots")
