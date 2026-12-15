# The Illuminerdi Historical Recovery Engine

This additive, standard-library-only recovery layer targets theilluminerdi.com and the author identity Corbin Shanklin.

## Discovery sources and scope

Muck Rack's public author profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and reports a total of 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

Important denominator qualification: Muck Rack's 347 is a profile-reported total, not confirmed as a The Illuminerdi-only count. Muck Rack's help documentation distinguishes licensed/displayed articles from total articles attributed in its database; not all articles may be displayed. Do not use 347 as the denominator for a The Illuminerdi-only completion percentage.

The first three public Muck Rack article-index pages have now been inspected in the current retrieval session. Page 2 yielded 23 additional unique The Illuminerdi records beyond the initial 62-record seed. Page 5+ previously redirected to a login wall; full pagination remains incomplete.

## Portfolio state — Flight 04

- Current expanded seed: 85 distinct canonical The Illuminerdi URLs.
- Deduplication key: normalized canonical URL.
- Year distribution: 2020 (17), 2021 (14), 2022 (28), 2023 (15), 2024 (11).
- No valid The Illuminerdi-only completion percentage is calculated because the 347 profile total is not confirmed to be publication-specific.
- Page 2 addition: 23 unique records. Muck Rack page listing provides title/date/byline; click-through resolves the canonical publisher URL. One new article, The Last of Us Episode 2 (Jan. 29, 2023), was also retrieved with the publisher's explicit "Written By Corbin Shanklin" byline.
- Co-bylines remain preserved from Muck Rack listings, including Texas Chainsaw Massacre (Kim Henkel), White Tiger (Aaron Moorhead; Justin Benson), Daredevil: Born Again / Bullseye vs. Punisher (Aaron Moorhead; Justin Benson), and other existing seed records where listed.
- The Agents of Fandom author archive separately lists three Corbin Shanklin stories (2023); those are other-publication portfolio credits and are not mixed into the The Illuminerdi URL seed. Author archive: https://agentsoffandom.com/author/corbin-shanklin/
- LinkedIn About describes two portfolio collections (2020–2023 and 2024), but the exact embedded destination URLs remain unresolved. Public retrieval of the LinkedIn profile was inaccessible; no links guessed.
- Full 347-credit enumeration remains open.

## Original publisher and article retrieval

- One original publisher article page (Halloween, March 13, 2024) was retrieved with title/date/byline/body through indexed retrieval.
- The Last of Us Episode 2, Jan. 29, 2023, was retrieved and explicitly displays "Written By Corbin Shanklin".
- Two additional sample bodies (Welcome To Derry, Nov. 15, 2022; Shazam 2, Aug. 11, 2020) were retrieved through indexed page extraction.
- Many Muck Rack click-through publisher pages return internal errors or cached/indexed content rather than a live-origin response. Listing-level byline/date evidence is kept distinct from publisher-live verification.

## CDX discovery engine

- Partitions domain discovery by calendar year.
- Separately queries generic author archives and the /author/corbin-shanklin/ path on both root and www hostnames.
- Uses CDX continuation keys and deduplicates captures.
- Writes checkpoint and inventory JSON atomically after every returned page.
- Limits each invocation to a bounded number of pages.
- Uses only Python's standard library; no paid provider or API key.

## Cross-run checkpoint persistence

The orchestrator workflow attempts one bounded CDX page on same-repository pull-request synchronize events, then commits checkpoint and inventory back to the same feature branch using the repository's GitHub Actions token. Run 54 verified the path: checkpoint and inventory were committed to the feature branch despite the CDX request timing out. The persisted state is retryable and records job_index 0/11, zero capture records, and a TimeoutError. This proves cross-run state persistence, not successful archive retrieval.

The write-back is additive to the PR branch only. It does not merge PR #13, deploy, or modify production. The first later workflow runs are being monitored.

## Internet Archive status and free alternatives

- Internet Archive CDX runner requests have failed at DNS preflight or timed out for web.archive.org. A direct browser request to CDX also returned an access error. This is not evidence that no captures exist.
- Next free fallback is alternate public archive/index retrieval (including Common Crawl indexes) while preserving the Wayback failure as an infrastructure limitation. No paid crawler provider has been invoked.

## Independent preservation snapshots

- Google Drive dated snapshots exist in the Project Omega OS archive (master portfolio, manifest, recovery notes).
- Dropbox Paper contains the full portfolio snapshot and manifest; it was re-read after insertion and revision 2 verified.
- These are point-in-time snapshots. Automatic sync of future GitHub checkpoint changes to Drive/Dropbox from Actions is not configured. The branch-committed checkpoint is the automatic cross-run recovery path.

## Files

- `data/illuminerdi_article_index_seed.json` — 85-record canonical URL seed.
- `data/illuminerdi_article_index_seed.csv` — tabular seed.
- `data/illuminerdi_seed_manifest.json` — source/evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot with status and coverage metadata.
- `archive_discovery.py` — bounded CDX discovery engine.
- `illuminerdi_checkpoint.json` — cross-run checkpoint committed by the workflow.
- `illuminerdi_inventory.json` — deduplicated CDX capture inventory.

## Boundaries

- Read-only requests to Internet Archive CDX and public indexes.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production workflow changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
