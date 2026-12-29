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
