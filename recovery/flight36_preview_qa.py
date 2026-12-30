import json, sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"recovery/flight36-production.json").read_text())
base=cfg["deployment_url"].rstrip("/")
shot_dir=ROOT/"recovery/flight36-production-qa"
shot_dir.mkdir(parents=True,exist_ok=True)
results={"deployment_id":cfg["deployment_id"],"checks":[],"route_statuses":{}}

def check(name,ok,details=None):
    results["checks"].append({"name":name,"status":"PASS" if ok else "FAIL","details":details})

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

    form=page.locator("#archive-search-form").bounding_box()
    inp=page.locator("#archive-search").bounding_box()
    ratio=(inp["width"]/form["width"]) if form and inp else 0
    check("archive desktop search width approximately half",0.34<=ratio<=0.49,{"input_to_form_ratio":round(ratio,3),"input_width":inp["width"] if inp else None,"form_width":form["width"] if form else None})
    desktop=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    check("archive desktop no horizontal overflow",desktop["scroll"]<=desktop["width"]+1,desktop)
    page.screenshot(path=str(shot_dir/"archive-desktop.png"),full_page=False)

    page.set_viewport_size({"width":768,"height":1024})
    page.wait_for_timeout(150)
    tablet=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
    tform=page.locator("#archive-search-form").bounding_box()
    tinput=page.locator("#archive-search").bounding_box()
    tratio=tinput["width"]/tform["width"] if tinput and tform else 0
    check("archive tablet no horizontal overflow",tablet["scroll"]<=tablet["width"]+1,tablet)
    check("archive tablet field responsive",0.34<=tratio<=0.49,{"input_to_form_ratio":round(tratio,3)})
    page.screenshot(path=str(shot_dir/"archive-tablet.png"),full_page=False)

    page.set_viewport_size({"width":1440,"height":900})
    origin=urlparse(base).netloc
    known_external={"https://res.cloudinary.com/c0ovhqie/image/upload/v1797459572/omega-noir-raven-library-01.png"}
    external_before={u for u in requests if urlparse(u).scheme in ("http","https") and urlparse(u).netloc!=origin}
    page.locator("#archive-search").fill("Wonders of the Sea")
    page.locator("#archive-search-form button[type='submit']").click()
    try:
        page.wait_for_function("document.querySelector('#archive-search-results') && document.querySelector('#archive-search-results').children.length > 0",timeout=30000)
        count=page.locator("#archive-search-results").locator("*").count()
        check("archive Search reveals matching results",count>0,{"result_descendant_count":count,"status":page.locator("#archive-search-status").inner_text()})
    except Exception as e:
        check("archive Search reveals matching results",False,{"error":str(e),"status":page.locator("#archive-search-status").inner_text()})

    external_after={u for u in requests if urlparse(u).scheme in ("http","https") and urlparse(u).netloc!=origin}
    new_external=sorted(external_after-external_before)
    check("archive search introduces no external requests",not new_external,{"new_external_requests":new_external})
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
    page.screenshot(path=str(shot_dir/"archive-mobile.png"),full_page=False)

    archive_origin=urlparse(base).netloc
    external=sorted(set(u for u in requests if urlparse(u).scheme in ("http","https") and urlparse(u).netloc!=archive_origin))
    unexpected=[u for u in external if u not in known_external]
    check("archive only approved existing Cloudinary asset loads externally",not unexpected,{"approved_external_requests":[u for u in external if u in known_external],"unexpected_external_requests":unexpected,"request_count":len(requests)})
    check("archive no failed network requests",not failed_requests,{"failed_requests":failed_requests})
    check("archive no browser console errors",not console_errors,{"console_errors":console_errors})

    r=page.goto(base+"/editorial-web",wait_until="domcontentloaded",timeout=60000)
    check("Editorial Web HTTP 200",r is not None and r.status==200,{"status":r.status if r else None})
    body=page.locator("body").inner_text()
    check("Marvel 2027–2029 feature note removed","MARVEL 2027–2029 COVERAGE:" not in body)
    counts=page.evaluate("""() => { const t=document.querySelector('#editorial-record-source'); const cards=t?.content?.querySelectorAll('article.path-card')||[]; const marvel=[...cards].filter(x=>(x.getAttribute('data-categories')||'').split(/\\s+/).includes('marvel-projects')); return {cards:cards.length,marvel:marvel.length,option:!!document.querySelector('#editorial-category option[value="marvel-projects"]'),resultsHidden:document.querySelector('#editorial-grid').hidden}; }""")
    check("Editorial Web preserves 72 records and 13 Marvel cards",counts["cards"]==72 and counts["marvel"]==13 and counts["option"],counts)
    check("Editorial Web initial results hidden",counts["resultsHidden"])
    page.screenshot(path=str(shot_dir/"editorial-web-desktop.png"),full_page=False)
    page.locator("#editorial-category").select_option("marvel-projects")
    page.wait_for_function("!document.querySelector('#editorial-grid').hidden",timeout=15000)
    visible_count=page.locator("#editorial-grid .path-card").count()
    check("Editorial Web Marvel filter remains functional",visible_count==13,{"visible_marvel_cards":visible_count})

    routes=list(dict.fromkeys(cfg["flight131_routes"]+cfg["marvel_related_node_routes"]+cfg["regression_routes"]))
    for path in routes:
        rr=page.request.get(base+path,timeout=30000)
        results["route_statuses"][path]=rr.status
    failed={k:v for k,v in results["route_statuses"].items() if v!=200}
    check("protected and connected routes remain HTTP 200",not failed,{"tested":len(routes),"failed":failed})
    browser.close()

results["route_count"]=len(results["route_statuses"])
results["passed"]=all(x["status"]=="PASS" for x in results["checks"])
(ROOT/"recovery/flight36-production-qa.json").write_text(json.dumps(results,indent=2)+"\\n")
print(json.dumps(results,indent=2))
if not results["passed"]:
    raise AssertionError("Flight 36 production QA failed; inspect recovery/flight36-production-qa.json and screenshots")
