#!/usr/bin/env python3
"""Flight 11.5 — private recovery of the March 2024 Texas Chainsaw theories article."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from flight_05_4_recovery import recover

TARGET = {
 "id":"ILLUM-2024-03-14-TEXAS-CHAINSAW-THEORIES",
 "title":"TEXAS CHAINSAW MASSACRE - 4 Theories About The Rumored Sequel",
 "url":"https://theilluminerdi.com/2024/03/14/texas-chainsaw-massacre-theories/",
 "index_urls":[
  "theilluminerdi.com/2024/03/14/texas-chainsaw-massacre-theories/",
  "www.theilluminerdi.com/2024/03/14/texas-chainsaw-massacre-theories/"
 ],
 "collections":[
  "CC-MAIN-2024-22","CC-MAIN-2024-26","CC-MAIN-2024-18","CC-MAIN-2024-30",
  "CC-MAIN-2024-14","CC-MAIN-2024-33","CC-MAIN-2024-38","CC-MAIN-2024-42",
  "CC-MAIN-2024-10","CC-MAIN-2024-06","CC-MAIN-2024-03","CC-MAIN-2024-46",
  "CC-MAIN-2024-51","CC-MAIN-2025-05","CC-MAIN-2025-08","CC-MAIN-2025-13",
  "CC-MAIN-2025-18","CC-MAIN-2025-21"
 ]
}
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--output-dir",required=True); p.add_argument("--recipient-public-key",required=True)
 a=p.parse_args(); out=Path(a.output_dir); key=Path(a.recipient_public_key).read_text().strip()
 try: result=recover(TARGET,key,out)
 except Exception as e:
  result={"record_id":TARGET["id"],"title":TARGET["title"],"url":TARGET["url"],
   "status":"OPEN — NO VERIFIED CAPTURE","error_type":type(e).__name__,
   "error":str(e)[:300],"plaintext_written_to_disk":False,"plaintext_in_logs":False}
 manifest={"mission":"Illuminerdi Flight 11.5 — Texas Chainsaw sequel theories",
  "publication_date":"2024-03-14","byline":"Corbin Shanklin and Kim Henkel",
  "source_of_identity":"Muck Rack article listing; exact title/date/co-byline/URL confirmed",
  "results":[result],"spend_usd":0,"full_text_republication_rights":"NOT CLEARED"}
 out.mkdir(parents=True,exist_ok=True)
 (out/"flight-11-5-texas-chainsaw-manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print(json.dumps({"mission":manifest["mission"],"results":[{"status":result.get("status"),
  "word_count":result.get("verification",{}).get("word_count_whitespace"),
  "article_text_sha256":result.get("verification",{}).get("article_text_sha256"),
  "encrypted_file":result.get("encrypted_file"),"error_type":result.get("error_type"),
  "error":result.get("error")}],"spend_usd":0},indent=2))
 return 0 if result.get("status")=="RECOVERED — COMPLETE" else 1
if __name__=="__main__": raise SystemExit(main())
