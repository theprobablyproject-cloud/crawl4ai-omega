# The Illuminerdi Historical Recovery Engine

This additive recovery layer targets theilluminerdi.com and author identity Corbin Shanklin. No paid crawler or provider has been used.

## Discovery sources and scope

Muck Rack's public author profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and displays a profile-reported total of 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

Muck Rack's help documentation clarifies that the profile displays separate licensed and total article counts; the total is the full number of articles attributed to the profile, including items that cannot be displayed due to licensing. Therefore, 347 is not confirmed as a The Illuminerdi-only count and is not a valid denominator for a The Illuminerdi-only recovery percentage.

## Portfolio state — Flight 04

- Expanded canonical The Illuminerdi seed: 95 unique URLs.
- Year distribution: 2020 (17), 2021 (14), 2022 (38), 2023 (15), 2024 (11).
- Muck Rack pages 1–3 inspected in the current retrieval session.
- Page 2 added 23 unique URLs; page 3 added 10 unique URLs.
- Most new entries are verified against Muck Rack listing title/date/byline and resolved publisher click-through URL. Two page-3 entries (Deadpool 3, Sept. 30, 2022; Hellraiser: Jamie Clayton’s Horrific New Look, Sept. 8, 2022) were retrieved with explicit original-publisher "Written By Corbin Shanklin" text.
- Page 5+ pagination has previously redirected to a login wall; the 347 total is not fully enumerated.
- Co-bylines are preserved in the source records where displayed, including Kim Henkel; Aaron Moorhead and Justin Benson; Takuto Yamada and Hijiri Kuwano; and others.
- Agents of Fandom author archive separately lists three 2023 Corbin Shanklin stories; these are stored as other-publication credits and are not mixed into the Illuminerdi URL seed: https://agentsoffandom.com/author/corbin-shanklin/
- LinkedIn About describes two portfolio collections (2020–2023 and 2024), but the exact embedded destination URLs remain unresolved because the public profile is inaccessible through current retrieval routes. No links guessed.
- One unresolved candidate The Illuminerdi Koala Man interview URL was discovered via a third-party article link; it is not included in the verified seed because its byline could not be confirmed.
- No defensible The Illuminerdi-only recovery percentage is currently calculable.

## Original publisher retrieval

- Halloween, March 13, 2024: original publisher page retrieved with title/date/byline/body through indexed retrieval.
- The Last of Us Episode 2, Jan. 29, 2023: publisher page retrieved and explicitly displays "Written By Corbin Shanklin".
- Deadpool 3, Sept. 30, 2022, and Hellraiser: Jamie Clayton's Horrific New Look, Sept. 8, 2022: publisher pages retrieved with explicit "Written By Corbin Shanklin".
- Welcome To Derry (Nov. 15, 2022) and Shazam 2 (Aug. 11, 2020): bodies retrieved through indexed page extraction.
- Many publisher click-throughs return internal errors or cached/indexed content rather than a live-origin response. Listing-level evidence is kept separate from publisher-live verification.

## CDX discovery and cross-run persistence

- The standard-library CDX engine partitions by calendar year, separately queries author archives, uses continuation keys and deduplicates captures.
- Checkpoint and inventory writes are atomic and bounded per run.
- Cross-run checkpoint persistence is verified by GitHub Actions runs 54 and 60: checkpoint and inventory were committed to the feature branch after the archive step.
- Latest persisted checkpoint: job_index 0/11, zero captures, last error HTTP 503 Service Unavailable. Persistence works; Wayback retrieval has not succeeded.
- Direct browser access to Wayback CDX and timemap endpoints returned access errors. This is not evidence that no captures exist.
- Common Crawl's public collection catalogue is accessible, but its index query endpoint did not return data through the current browser retrieval route. It remains a free fallback for a later runner-side test.

## Independent preservation

- Google Drive has dated snapshots of the master portfolio, article index JSON/CSV, evidence manifest and recovery notes in the existing Project Omega OS archive.
- Dropbox Paper has a dated full portfolio snapshot and manifest; read-back verification confirmed the document and its revision.
- These are point-in-time backups. Automatic future GitHub checkpoint changes are not synchronized to Drive/Dropbox from Actions; the GitHub branch checkpoint is the automatic cross-run recovery mechanism.

## Files

- `data/illuminerdi_article_index_seed.json` — 95-record canonical URL seed.
- `data/illuminerdi_article_index_seed.csv` — tabular seed.
- `data/illuminerdi_seed_manifest.json` — evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot with other-publication credits and unresolved candidates.
- `archive_discovery.py` — bounded CDX discovery engine.
- `illuminerdi_checkpoint.json` and `illuminerdi_inventory.json` — persisted archive checkpoint and inventory.

## Boundaries

- Public, read-only retrieval only.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
