# The Illuminerdi Historical Recovery Engine

This additive recovery layer targets theilluminerdi.com and author identity Corbin Shanklin. No paid crawler or provider has been used.

## Discovery sources and scope

Muck Rack's public author profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and displays a profile-reported total of 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

Muck Rack's help documentation distinguishes licensed/displayed article count from total article count attributed to a journalist profile. The 347 total is profile-wide and is not confirmed as The Illuminerdi-only. It is not a valid denominator for a publication-specific recovery percentage.

## Portfolio state — Flight 04

- Expanded seed: 136 unique canonical The Illuminerdi URLs.
- Year distribution: 2020 (17), 2021 (14), 2022 (79), 2023 (15), 2024 (11).
- Muck Rack pages 1–4 inspected. Page 5 redirects to login; complete pagination remains blocked.
- New unique records beyond the original 62-record seed: 74 (page 2: 23; page 3: 10; page 4: 41).
- Eight records preserve multi-author bylines. Five page-4 records explicitly list Corbin Shanklin with Kevin Fenix, Krishna Manoj and Caitlin Tyrrell.
- Two new page-3 records (Deadpool 3, Sept. 30, 2022; Hellraiser: Jamie Clayton's Horrific New Look, Sept. 8, 2022) were retrieved from the publisher with explicit Corbin Shanklin byline text. Other new records are marked as Muck Rack listing-level verified where publisher-origin confirmation is unavailable.
- Agents of Fandom author archive separately lists three 2023 Corbin Shanklin stories. They are stored as other-publication credits and not mixed into the Illuminerdi URL seed: https://agentsoffandom.com/author/corbin-shanklin/
- LinkedIn About describes two portfolio collections (2020–2023 and 2024), but exact embedded URLs remain unresolved; public profile retrieval is inaccessible and no links were guessed.
- An Illuminerdi Koala Man interview URL was found linked from an Agents of Fandom article, but the author byline could not be confirmed. It remains an unverified candidate.
- No defensible The Illuminerdi-only recovery percentage is currently calculable.

## Original publisher retrieval

- Halloween, March 13, 2024: publisher page retrieved with title/date/byline/body through indexed retrieval.
- The Last of Us Episode 2, Jan. 29, 2023: publisher page retrieved with explicit "Written By Corbin Shanklin".
- Deadpool 3, Sept. 30, 2022, and Hellraiser: Jamie Clayton's Horrific New Look, Sept. 8, 2022: publisher pages retrieved with explicit "Written By Corbin Shanklin".
- Welcome To Derry (Nov. 15, 2022) and Shazam 2 (Aug. 11, 2020): bodies retrieved through indexed page extraction.
- Many publisher click-throughs return internal errors or cached/indexed content rather than live-origin responses. Listing-level evidence remains separate from publisher-live verification.

## Internet Archive CDX discovery and durable checkpoints

- Standard-library CDX engine partitions by capture year, separately queries author archive paths, uses continuation keys and deduplicates capture rows.
- Current checkpoint and inventory contain 2,000 unique CDX capture rows from the domain-2020 capture-time partition, with a continuation key retained and no last_error.
- These are archive URL/capture records, not 2,000 Corbin-authored articles. Some original URLs predate 2020 but were captured during 2020.
- Run #78 completed successfully: 28 tests passed; the CDX continuation returned another 1,000 unique rows; checkpoint and inventory persisted to the branch; bounded smoke test succeeded.
- A reset-before-checkout retry fix is in the workflow. It was exercised while the branch advanced during run #78; persistence completed successfully.
- The workflow now increases each bounded run to three CDX pages, subject to HTTP 503 and timeout behavior.
- Earlier Wayback continuation attempts returned HTTP 503; the continuation key preserves progress. Browser CDX/timemap routes remain access-blocked.
- Common Crawl's public collection catalogue is accessible, but its index query endpoint did not return data through the current browser route.

## Independent preservation

- Google Drive contains dated snapshots of the 136-record master portfolio, JSON and CSV index, recovery notes, full 2,000-row Wayback inventory and resumable checkpoint.
- Dropbox Paper contains the 136-record master snapshot, split into seven record batches, with read-back verification (1,669 lines) and Drive links for the full inventory and checkpoint.
- These are point-in-time snapshots. Automatic sync of future GitHub checkpoint changes to Drive/Dropbox from Actions is not configured; the GitHub branch checkpoint is the cross-run recovery path.

## Files

- `data/illuminerdi_article_index_seed.json` — 136-record canonical URL seed.
- `data/illuminerdi_article_index_seed.csv` — tabular seed.
- `data/illuminerdi_seed_manifest.json` — evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot, other-publication credits and unverified candidates.
- `archive_discovery.py` — bounded CDX discovery engine.
- `illuminerdi_checkpoint.json` and `illuminerdi_inventory.json` — persisted 2,000-row archive checkpoint and inventory.

## Boundaries

- Public, read-only retrieval only.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
