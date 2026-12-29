# Raw-byte recovery prototype

This branch contains a read-only HTTPS GET recovery prototype for the immutable Cloudflare Pages deployment listed in production-manifest-2026-12-29.json. The verifier follows Cloudflare's documented Wrangler-compatible key formula: BLAKE3(base64(file bytes) + extension without the leading dot), first 32 lowercase hex characters.

The initial baseline is scoped to 16 known assets, not the full 303-path deployment. A capsule is emitted only if every requested file matches. GitHub Actions artifacts are temporary transfer objects; Dropbox is the permanent archive target described in the architecture document. No production writes, deployments, or merge are authorized.


## Exact-byte acceptance rules

- `recovery/candidates/` is a staging area for candidate source files retrieved through the connected GitHub/Dropbox/file tools. It is transport only, not an authority declaration.
- Every staged or HTTP-retrieved file is accepted only when its actual bytes pass the Pages key formula above for the path extension. No candidate may be accepted from a matching ETag alone.
- ETag, content type, response length, requested/final URL, and redirect state are recorded as diagnostics. A matching ETag with a mismatched response body remains a failure.
- `GET/no-transform`, range, identity-encoding, and query probes are diagnostic variants. They do not relax the exact body-hash gate.
- Never normalize line endings, re-encode, minify, or otherwise alter source bytes before verification.
- Respect Cloudflare 429/Retry-After cooldowns. Do not switch endpoint aliases or retry early to evade the same service limit.

## Current recovery checkpoint — 29 December 2026

Latest verifier run: [GitHub Actions run 52611185750](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52611185750). The verifier and framework tests pass, but the bounded 16-path production recovery gate still fails on six paths:

1. `/image-vault.html`
2. `/about.html`
3. `/contact.html`
4. `/assets/tpp-bright-editorial-image-vault.css`
5. `/assets/tpp-bright-editorial-about-contact.css`
6. `/assets/tpp-bright-editorial-calendar.css`

The three CSS responses expose ETags equal to the expected Pages asset keys, but their downloaded bodies do not pass the exact Pages BLAKE3 calculation. The three HTML requests are affected by clean-URL routing and do not return exact matching bodies. The staged GitHub candidates, the private/public mirror branches, and the Flight 076 213-file staging archive did not provide exact bytes for these six paths. The recorded Browser Rendering 429 cooldown remains active.

**No production capsule has been created.** No partial set is certified. The full 303-path deployment inventory has not yet been recovered; this branch currently tests a 16-path subset. Dropbox capsule upload and independent Dropbox readback are not complete.

## Multi-agent framework test result

The separate MAOS v1.0 acceptance workflow passed on [run 52609621996](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52609621996): 15 mission-contract tests, parallel disjoint-write checks, a saved handoff accepted by a separate QC context, synthetic capsule extraction and hash verification, seeded mismatch detection, and second-mission checkpoint resume. This validates the framework mechanics only; it does not certify the Cloudflare production source.

## Closeout gate

Do not mark this recovery complete until all 16 baseline paths pass exact byte verification, the production capsule is created and independently extracted/rehash-verified, the capsule is stored in a new Dropbox folder keyed by deployment ID, and an independent readback verifies the stored bytes. Then expand the manifest from the bounded 16-path subset to all 303 deployed assets. No production write, merge, deployment, or public release is authorized by this prototype.


## Flight 29 integrity hardening

- The verifier accepts a source only when the exact downloaded response-body bytes match the expected Cloudflare Pages asset key: BLAKE3(Base64(file bytes) + UTF-8 filename extension without the leading dot), first 32 lowercase hexadecimal characters.
- ETag is recorded as diagnostic metadata only. It is never substituted for a locally calculated response-body hash.
- Candidate files are searched recursively by extension and are accepted only after the same exact Pages-hash check. GitHub commit/blob identity is provenance, not acceptance.
- The immutable capsule's internal file bytes are independently checked with per-file SHA-256; the archive also receives a SHA-256 sidecar.
- `browser_run_capture.py` is a local, network-free verifier for a saved Cloudflare Browser Run `/content` response. For HTML it checks the exact UTF-8 result string; for a directly navigated text resource it can extract the browser's `<pre>` plain-text viewer. It accepts only when API success, HTTP 200, the immutable deployment host, allowed request/final paths, and the manifest Pages hash all match. A wrapped or transformed response is rejected unless the extracted bytes independently match. It does not retry or evade Retry-After.
- `browser_run_batch.py` processes a saved `index.json` plus response envelopes, writes only hash-matching candidate bytes, and records rejected captures without allowing them into the source bundle. The workflow runs this batch before ordinary source retrieval.
- `test_browser_run_capture.py` and `test_browser_run_batch.py` cover clean-URL HTML, raw and preformatted CSS text, hash mismatch, unsuccessful response, non-200 status, host change, unexpected final path, and fail-closed batch behavior.
- Browser Run use remains gated by the recorded cooldown and the $0.00 included-free-usage ceiling.

## Current bounded incident status

The 16-path pilot still has six unresolved source-byte mismatches (three HTML and three CSS). Historical GitHub candidates and prior production deployment URLs have not produced exact matching bytes. No source capsule has been created; no production write, merge, preview deployment, or production deployment has occurred.


## Preferred Browser Run raw-byte candidate route

Cloudflare's documented Browser Run `/script` endpoint supports a custom Playwright script. `browser_run_script_payload.js` uses `page.request.get` to issue read-only GETs directly to the immutable deployment host, requests identity encoding and no-cache behavior, reads each actual response body as bytes, and returns Base64 plus status, final URL, content type, and byte length.

`browser_run_script_capture.py` decodes the saved `/script` result and accepts a candidate only when:
- the requested and final URLs remain on the immutable deployment host;
- the requested path matches the manifest path (only the documented clean-URL equivalent is allowed for `.html`);
- the HTTP status is 200 and content encoding is absent or identity;
- Base64 decoding and byte length agree; and
- the decoded response body independently reproduces the exact Pages BLAKE3 value.

The recovery workflow runs this importer when `recovery/browser-run-inputs/script.json` is present. A response can be readable and still be rejected. This route is a candidate until a real response passes the manifest hash; it does not bypass the Browser Run cooldown or free-usage ceiling.


## Flight 29C — Browser Run raw-response capture

The preferred Browser Run fallback is now the documented `POST /accounts/{account_id}/browser-run/script` endpoint with Playwright `APIRequestContext`, not rendered HTML serialization. The payload in `browser_run_script_payload.js` makes one bounded session and performs read-only GETs for the six unresolved paths against the immutable deployment host. It captures the exact response body as Base64 plus requested/final URL, HTTP status, content type, content encoding, and byte length.

After the cooldown expires, submit the function expression in `browser_run_script_payload.js` as the JSON `code` value with `library: "playwright"`. Save the complete JSON response as `recovery/browser-run-inputs/script.json`. The workflow will run `browser_run_script_capture.py` automatically when that file exists.

The importer accepts only Base64-decoded bytes that pass the exact Pages BLAKE3 for their manifest path, with HTTP 200, identity/no content encoding, exact deployment host and allowed path, and a matching decoded byte length. ETag is diagnostic only. Accepted bytes are written to `recovery/candidates/`; rejected responses are not promoted. Synthetic tests cover HTML/CSS acceptance, hash mismatch, host/path validation, content-encoding rejection, byte-length validation, and invalid Base64.

**Cooldown:** Do not invoke Browser Run before `2026-12-30T00:01:00Z`. This is a conservative retry boundary, not a capacity guarantee. Use only included free usage, one bounded session, no paid overage, and stop on any new 429. Do not switch accounts, aliases, or routes to evade a rate limit.

The diagnostic artifact now preserves mismatched response bodies with per-attempt metadata for independent inspection. These rejected bytes are evidence only and are never included in the source capsule.


The Browser Run `/script` payload uses the documented Playwright `request` context directly. It stops the batch immediately on HTTP 429 (preserving `Retry-After`), HTTP 5xx, a transport error, or a cross-host redirect. Remaining paths are left pending and are not retried in that session.

## Flight 29D progress — 29 December 2026

The pilot recovery has advanced from 10/16 to **11/16 exact-body verified**. Five unresolved production assets remain:

1. `/image-vault.html`
2. `/about.html`
3. `/contact.html`
4. `/assets/tpp-bright-editorial-image-vault.css`
5. `/assets/tpp-bright-editorial-about-contact.css`

The calendar stylesheet is now accepted using an explicit per-file `blake3_raw_bytes_legacy` mode. Its exact 5,018-byte response body produces the immutable deployment manifest key under BLAKE3(raw bytes); the ETag corroborates the key but is not used as the acceptance hash. The default Cloudflare Pages formula remains unchanged. Both the 16-path pilot and full 303-path manifest declare the same single legacy-mode exception.

The complete immutable 303-path manifest is available at `production-manifest-303-2026-12-29.json`; the 16-path pilot is an exact subset. The recovery workflow now has an explicit pilot/full manifest selector. Do not launch the 303-path recovery until the five pilot failures are resolved.

Browser Run /script capture is prepared for only the five unresolved paths. It uses Playwright APIRequestContext, identity encoding, same-host-only redirects, literal and percent-encoded path probes, unique probe IDs, and a fail-closed importer that stages only exact hash matches. The importer preserves each probe separately and validates probe IDs before writing candidates. The payload stops on 429/403/5xx and preserves Retry-After. **Do not invoke Browser Run before `2026-12-30T00:01:00Z`**; this is a conservative retry boundary, not a capacity guarantee.

Latest bounded recovery CI run: [52617500444](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52617500444). The MAOS framework's 21 tests and recovery suite's 45 tests passed; the recovery stage correctly failed closed on the five unresolved assets and created no capsule. The separate three-context MAOS synthetic acceptance remains PASS on [run 52610008122](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52610008122), including independent artifact verification, seeded-corruption detection, and second-mission resume.

**Current disposition:** 11/16 pilot files verified; five unresolved; no Cloudflare source capsule; no independent source-capsule QC; no permanent Dropbox capsule archive. No production write, merge, preview deployment, production deployment, or provider change. Spend remains **$0.00**.

## Flight 29E test confirmation — 29 December 2026

[Recovery run 52618301979](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52618301979) passed 21 MAOS framework tests and 46 recovery tests. The pilot remains 11/16 exact-body verified and correctly fails closed on the five unresolved assets. No source capsule or independent recovery QC artifact was created.

The Browser Run content batch verifier now honors the per-file hash mode declared in the manifest, including the legacy raw-byte mode. The script-capture path is restricted to the five unresolved files, probes literal and percent-encoded routes separately, validates probe identifiers, preserves individual candidate receipts, and closes its browser session. The Browser Run request remains on cooldown until the previously recorded retry boundary; no request has been made early.
