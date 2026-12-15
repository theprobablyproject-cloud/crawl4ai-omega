#!/usr/bin/env python3
"""Recover two named Illuminerdi pages from free Common Crawl WARC captures.

Plaintext is held only in memory and sealed to the archive recipient public key.
Only encrypted packages and non-sensitive verification metadata are written.
"""
from __future__ import annotations
import argparse, base64, gzip, hashlib, json, os, re, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from html.parser import HTMLParser
from urllib.request import Request, urlopen

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from shazam_warc_recovery import parse_warc_record, extract_html

class VisibleBylineParser(HTMLParser):
    """Collect human-visible author/byline element text; ignore meta/social metadata."""
    MARKERS = {"author", "byline", "post-author", "entry-author", "author-name", "post-meta-author"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.capture_tag = None
        self.capture_parts = []
        self.values = []
        self.nested = []
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        classes = set(a.get("class", "").lower().split())
        rel = set(a.get("rel", "").lower().split())
        itemprop = set(a.get("itemprop", "").lower().split())
        candidate = ("author" in rel or "author" in itemprop or bool(classes & self.MARKERS))
        if self.capture_tag is None and candidate and tag != "meta":
            self.capture_tag = tag
            self.capture_parts = []
            self.nested = []
        elif self.capture_tag is not None and tag not in self.VOID:
            self.nested.append(tag)
    def handle_endtag(self, tag):
        if self.capture_tag is None:
            return
        if self.nested:
            for i in range(len(self.nested)-1, -1, -1):
                if self.nested[i] == tag:
                    del self.nested[i:]
                    return
        if tag == self.capture_tag:
            value = re.sub(r"\s+", " ", " ".join(self.capture_parts)).strip()
            if value:
                self.values.append(value)
            self.capture_tag = None
            self.capture_parts = []
            self.nested = []
    def handle_data(self, data):
        if self.capture_tag is not None and data.strip():
            self.capture_parts.append(data.strip())

def visible_byline_candidates(html):
    parser = VisibleBylineParser()
    parser.feed(html.decode("utf-8", "replace"))
    parser.close()
    return sorted(set(parser.values))


class ArticleBodyParser(HTMLParser):
    """Extract only the publisher's article-body container, excluding title/byline/sidebar."""
    SELECTED_CLASSES = {
        "entry-content", "post-content", "article-content", "article-body",
        "content-body", "single-post-content", "elementor-widget-theme-post-content",
    }
    IGNORED_TAGS = {"script", "style", "noscript", "nav", "footer", "aside", "form"}
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    BLOCK_TAGS = {"p", "h2", "h3", "h4", "li", "blockquote"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.capture_depth = 0
        self.ignore_depth = 0
        self.parts = []
        self.matched_classes = set()
        self.paragraph_count = 0
    def handle_starttag(self, tag, attrs):
        values = {k.lower(): (v or "") for k, v in attrs}
        classes = set(values.get("class", "").lower().split())
        selected = classes.intersection(self.SELECTED_CLASSES)
        if tag in self.IGNORED_TAGS:
            self.ignore_depth += 1
        if self.ignore_depth:
            return
        if selected:
            self.capture_depth += 1
            self.matched_classes.update(selected)
        elif self.capture_depth and tag not in self.VOID_TAGS:
            self.capture_depth += 1
        if self.capture_depth and tag in self.BLOCK_TAGS:
            self.parts.append("\n")
            if tag == "p":
                self.paragraph_count += 1
    def handle_endtag(self, tag):
        if tag in self.IGNORED_TAGS and self.ignore_depth:
            self.ignore_depth -= 1
            return
        if self.ignore_depth:
            return
        if self.capture_depth and tag in self.BLOCK_TAGS:
            self.parts.append("\n")
        if self.capture_depth and tag not in self.VOID_TAGS:
            self.capture_depth -= 1
    def handle_data(self, data):
        if self.capture_depth and not self.ignore_depth and data.strip():
            self.parts.append(data.strip())

def extract_article_body(html, content_type):
    charset_match = re.search(r"charset=([^;\s]+)", content_type, re.I)
    charset = charset_match.group(1).strip("\"'") if charset_match else "utf-8"
    parser = ArticleBodyParser()
    parser.feed(html.decode(charset, "replace"))
    parser.close()
    raw = " ".join(parser.parts)
    body = re.sub(r"[ \t]+", " ", raw)
    body = re.sub(r" *\n+ *", "\n", body).strip()
    return {
        "article_text": body,
        "article_container_seen": bool(parser.matched_classes and body),
        "matched_classes": sorted(parser.matched_classes),
        "paragraph_count": parser.paragraph_count,
    }

def canonical_target_match(expected, archived):
    a = urlsplit(expected)
    b = urlsplit(archived)
    return (a.path.rstrip("/") == b.path.rstrip("/")
            and (a.hostname or "").removeprefix("www.") == (b.hostname or "").removeprefix("www."))


TARGETS = [
  {
    "id": "ILLUM-2022-11-15-WELCOME-TO-DERRY",
    "title": "Welcome To Derry: Exclusive Look At Casting & Shooting Of Pennywise Prequel",
    "url": "https://theilluminerdi.com/2022/11/15/welcome-to-derry-details/",
    "index_urls": ["theilluminerdi.com/2022/11/15/welcome-to-derry-details/","www.theilluminerdi.com/2022/11/15/welcome-to-derry-details/"],
    "collections": ["CC-MAIN-2022-49","CC-MAIN-2022-40","CC-MAIN-2023-06","CC-MAIN-2023-14"]
  },
  {
    "id": "ILLUM-2024-03-13-HALLOWEEN-1978",
    "title": "HALLOWEEN: 1978 Film Is The Foundation For Exciting New Horror TV Series",
    "url": "https://theilluminerdi.com/2024/03/13/halloween-1978-film-upcoming-tv-show/",
    "index_urls": ["theilluminerdi.com/2024/03/13/halloween-1978-film-upcoming-tv-show/","www.theilluminerdi.com/2024/03/13/halloween-1978-film-upcoming-tv-show/"],
    "collections": ["CC-MAIN-2024-14","CC-MAIN-2024-10","CC-MAIN-2024-18","CC-MAIN-2024-22"],
    "fallback_capture": {
      "collection": "CC-MAIN-2024-22",
      "timestamp": "20240524132347",
      "url": "https://www.theilluminerdi.com/2024/03/13/halloween-1978-film-upcoming-tv-show/",
      "filename": "crawl-data/CC-MAIN-2024-22/segments/1715971058719.70/warc/CC-MAIN-20240524121828-20240524151828-00868.warc.gz",
      "offset": 491321427,
      "length": 32608,
      "digest": "DL37GLMOCR5JDBTQW63XE7U3VHZD6OIY",
      "status": "200",
      "index_source": "Previously verified Common Crawl CDX capture metadata"
    }
  }
]
MAGIC=b"OMEGA-ARCHIVE-ENC-1\n"
INFO=b"omega-illuminerdi-flight-05.4-two-article-recovery-v1"

def sha(b): return hashlib.sha256(b).hexdigest()
def request_bytes(url, headers=None, timeout=45):
    req=Request(url,headers={"User-Agent":"Omega-Illuminerdi-Recovery/1.0 (archive research)","Accept-Encoding":"identity",**(headers or {})})
    with urlopen(req,timeout=timeout) as r: return r.status, dict(r.headers.items()), r.read()

def find_capture(target):
    # Use a previously verified CDX locator when the index endpoint is rate-limiting.
    # This locator was returned by Common Crawl's exact-URL index and independently
    # verified in the prior Flight 05.4 encrypted artifact.
    if target.get("fallback_capture"):
        row=dict(target["fallback_capture"])
        collection=row.pop("collection")
        return row, collection
    errors=[]
    for collection in target["collections"]:
      for hostpath in target["index_urls"]:
        params={"url":hostpath,"output":"json","matchType":"exact","filter":"status:200","fl":"url,timestamp,filename,offset,length,digest,status"}
        try:
          status,headers,body=request_bytes("https://index.commoncrawl.org/"+collection+"-index?"+urlencode(params),timeout=35)
          if status != 200: errors.append(f"{collection}:{status}"); continue
          rows=[]
          for line in body.decode("utf-8","replace").splitlines():
            try:
              row=json.loads(line)
              if row.get("status")=="200" and row.get("filename") and row.get("offset") and row.get("length"): rows.append(row)
            except json.JSONDecodeError: pass
          if rows:
            rows.sort(key=lambda x:x.get("timestamp",""),reverse=True)
            return rows[0], collection
        except (HTTPError,URLError,TimeoutError,ValueError) as e:
          errors.append(f"{collection}:{type(e).__name__}")
        time.sleep(1.25)
    raise RuntimeError("No exact 200 Common Crawl capture found; tried "+",".join(errors[-8:]))

def encrypt(data, public_b64):
    recipient=X25519PublicKey.from_public_bytes(base64.b64decode(public_b64.strip(),validate=True))
    ephemeral=X25519PrivateKey.generate()
    shared=ephemeral.exchange(recipient)
    salt=os.urandom(16); nonce=os.urandom(12)
    key=HKDF(algorithm=hashes.SHA256(),length=32,salt=salt,info=INFO).derive(shared)
    eph=ephemeral.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
    header={"version":1,"algorithm":"X25519-HKDF-SHA256-AES-256-GCM","ephemeral_public_key_b64":base64.b64encode(eph).decode(),"salt_b64":base64.b64encode(salt).decode(),"nonce_b64":base64.b64encode(nonce).decode(),"context":"illuminerdi-flight-05.4"}
    aad=json.dumps(header,sort_keys=True,separators=(",",":")).encode()
    return MAGIC+aad+b"\n"+AESGCM(key).encrypt(nonce,data,aad)

def recover(target,public_b64,outdir):
    capture,collection=find_capture(target)
    filename=capture["filename"]; offset=int(capture["offset"]); length=int(capture["length"])
    url="https://data.commoncrawl.org/"+filename
    status,headers,compressed=request_bytes(url,{"Range":f"bytes={offset}-{offset+length-1}"},timeout=60)
    content_range=headers.get("Content-Range","")
    if status!=206 or not content_range.startswith(f"bytes {offset}-{offset+length-1}/") or len(compressed)!=length:
      raise ValueError("WARC byte-range response failed integrity checks")
    parsed=parse_warc_record(compressed)
    extracted=extract_html(parsed["html"],parsed["http_headers"].get("content-type",""))
    body_info=extract_article_body(parsed["html"],parsed["http_headers"].get("content-type",""))
    body=body_info["article_text"]
    title_source=(extracted["page_title"]+" "+extracted["h1"]).casefold()
    title_ok=target["title"].casefold() in title_source
    visible_byline=visible_byline_candidates(parsed["html"])
    byline_ok=any("corbin shanklin" in re.sub(r"\s+"," ",v).strip().casefold() for v in visible_byline)
    warc_headers=parsed["warc_headers"]
    target_ok=canonical_target_match(target["url"],warc_headers.get("warc-target-uri",""))
    complete=all([warc_headers.get("warc-type","").lower()=="response",parsed["http_status"]==200,not warc_headers.get("warc-truncated"),parsed["http_length_matches"],title_ok,byline_ok,target_ok,body_info["article_container_seen"],len(body.split())>=100])
    payload={
      "schema_version":1,"record_id":target["id"],"target_url":target["url"],
      "capture":{"collection":collection,"index_source":capture.get("index_source","Common Crawl CDX index"),"timestamp":capture.get("timestamp"),"index_url":capture.get("url"),"warc_filename":filename,"offset":offset,"length":length,"index_digest":capture.get("digest"),"http_status":parsed["http_status"],"content_range":content_range},
      "source":{"warc_record_base64":base64.b64encode(parsed["warc_raw"]).decode(),"compressed_range_base64":base64.b64encode(compressed).decode(),"original_html_base64":base64.b64encode(parsed["html"]).decode()},
      "article_text":body,
      "verification":{"expected_title":target["title"],"page_title":extracted["page_title"],"h1":extracted["h1"],"visible_author_candidates":visible_byline,"title_verified":title_ok,"visible_byline_verified":byline_ok,"target_url_verified":target_ok,"article_container_seen":body_info["article_container_seen"],"body_container_classes":body_info["matched_classes"],"paragraph_count":body_info["paragraph_count"],"warc_not_truncated":not bool(warc_headers.get("warc-truncated")),"http_content_length_matches":parsed["http_length_matches"],"word_count_whitespace":len(body.split()),"article_text_sha256":sha(body.encode("utf-8")),"original_html_sha256":sha(parsed["html"]),"warc_record_sha256":sha(parsed["warc_raw"]),"compressed_range_sha256":sha(compressed),"warc_payload_digest":warc_headers.get("warc-payload-digest"),"complete":complete}
    }
    sealed=encrypt(json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode(),public_b64)
    outdir.mkdir(parents=True,exist_ok=True)
    name=target["id"].lower()+".omega.enc"
    (outdir/name).write_bytes(sealed)
    meta={"record_id":target["id"],"title":target["title"],"url":target["url"],"status":"RECOVERED — COMPLETE" if complete else "RECOVERED — REVIEW REQUIRED","capture":payload["capture"],"verification":payload["verification"],"encrypted_file":name,"encrypted_file_sha256":sha(sealed),"plaintext_written_to_disk":False,"plaintext_in_logs":False}
    return meta

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True); p.add_argument("--recipient-public-key",required=True)
    a=p.parse_args(); public=Path(a.recipient_public_key).read_text().strip()
    results=[]
    for target in TARGETS:
      try: results.append(recover(target,public,Path(a.output_dir)))
      except Exception as e: results.append({"record_id":target["id"],"status":"BLOCKED","error_type":type(e).__name__,"error":str(e)[:300],"plaintext_written_to_disk":False})
    Path(a.output_dir).mkdir(parents=True,exist_ok=True)
    manifest={"mission":"Illuminerdi Flight 05.4 — Derry & Halloween","results":results,"spend_usd":0,"full_text_republication_rights":"NOT CLEARED"}
    (Path(a.output_dir)/"flight-05-4-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({"mission":manifest["mission"],"results":[{k:v for k,v in x.items() if k not in ("verification","capture")} for x in results],"spend_usd":0},indent=2))
    return 0 if all(x.get("status")=="RECOVERED — COMPLETE" for x in results) else 1
if __name__=="__main__": raise SystemExit(main())
