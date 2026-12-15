# The Illuminerdi Historical Recovery Engine

This additive recovery layer targets theilluminerdi.com and author identity Corbin Shanklin. No paid crawler or provider has been used.

## Discovery sources and scope

Muck Rack's public author profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and displays a profile-reported total of 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

Muck Rack's help documentation distinguishes licensed/displayed article count from total article count attributed to a journalist profile. The 347 total is therefore profile-wide and is not confirmed as The Illuminerdi-only. It is not a valid denominator for a publication-specific recovery percentage.

## Portfolio state — Flight 04

- Expanded seed: 136 unique canonical The Illuminerdi URLs.
- Year distribution: 2020 (17), 2021 (14), 2022 (79), 2023 (15), 2024 (11).
- Muck Rack pages 1–4 inspected. Page 5 redirects to login; complete pagination remains blocked.
- New unique records added beyond the original 62-record seed: 74 (page 2: 23; page 3: 10; page 4: 41).
- Eight records preserve multi-author bylines. Five page-4 records explicitly list Corbin Shanklin with Kevin Fenix, Krishna Manoj and Caitlin Tyrrell.
- Two new page-3 records (Deadpool 3, Sept. 30, 2022; Hellraiser: Jamie Clayton's Horrific New Look, Sept. 8, 2022) were retrieved from the publisher with explicit Corbin Shanklin byline text. Other new records are marked as Muck Rack listing-level verified when publisher-origin confirmation is unavailable.
- Agents of Fandom author archive separately lists three 2023 Corbin Shanklin stories. They are preserved as other-publication credits and not mixed into the Illuminerdi URL seed: https://agentsoffandom.com/author/corbin-shanklin/
- LinkedIn About describes two portfolio collections (2020–2023 and 2024), but exact embedded URLs remain unresolved; public profile retrieval is inaccessible and no links were guessed.
- An Illuminerdi Koala Man interview URL was found linked from an Agents of Fandom article, but the author byline could not be confirmed. It remains an unverified candidate, not a seed record.
- No defensible The Illuminerdi-only recovery percentage is currently calculable.

## Original publisher retrieval

- Halloween, March 13, 2024: publisher page retrieved with title/date/byline/body through indexed retrieval.
- The Last of Us Episode 2, Jan. 29, 2023: publisher page retrieved with explicit "Written By Corbin Shanklin".
- Deadpool 3, Sept. 30, 2022, and Hellraiser: Jamie Clayton's Horrific New Look, Sept. 8, 2022: publisher pages retrieved with explicit "Written By Corbin Shanklin".
- Welcome To Derry (Nov. 15, 2022) and Shazam 2 (Aug. 11, 2020): bodies retrieved through indexed page extraction.
- Many click-through publisher pages return internal errors or cached/indexed content rather than a live-origin response. Listing-level evidence remains separate from publisher-live verification.

## Internet Archive CDX discovery

- Standard-library CDX engine partitions by capture year, separately queries author archive paths, uses continuation keys and deduplicates capture rows.
- Cross-run checkpoint and inventory persistence are implemented on the PR branch.
- A successful CDX request returned 1,000 unique capture rows in the domain-2020 capture-time partition. These are URL/capture records, not 1,000 Corbin-authored articles; some original URLs predate 2020 but were captured in 2020.
- The next continuation request returned HTTP 503. The checkpoint retains the continuation key and all 1,000 records, so the next attempt can resume rather than restart.
- A later persistence race was diagnosed: the runner had local checkpoint changes when attempting to switch to the latest remote branch. A reset-before-checkout was added to the retry loop. Run #78 is currently validating this fix; do not mark the retry fix as verified until it finishes.
- Earlier run #71 also retrieved 1,000 capture rows but failed persistence due to the branch moving during the run. Run #75 later successfully persisted the 1,000-row checkpoint. The current persisted checkpoint contains 1,000 unique URLs and a resume key.
- Wayback browser CDX/timemap requests remain access-blocked; runner-side API retrieval has worked intermittently.
- Common Crawl's public collection catalogue is accessible, but its index query endpoint did not return data through the current browser route.

## Independent preservation

- Google Drive has dated snapshots of the 136-record master portfolio, JSON and CSV index, and interim status.
- Dropbox Paper has a 136-record snapshot split into seven record batches; read-back verification confirmed 1,652 lines and 136 canonical article records plus separate cross-publication credits and candidate lead.
- These are point-in-time backups. Automatic sync of future GitHub checkpoint changes to Drive/Dropbox from Actions is not configured; the GitHub branch checkpoint is the cross-run recovery path.

## Files

- `data/illuminerdi_article_index_seed.json` — 136-record canonical URL seed.
- `data/illuminerdi_article_index_seed.csv` — tabular seed.
- `data/illuminerdi_seed_manifest.json` — evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot, other-publication credits and unverified candidates.
- `archive_discovery.py` — bounded CDX discovery engine.
- `illuminerdi_checkpoint.json` and `illuminerdi_inventory.json` — persisted archive checkpoint and capture inventory.

## Boundaries

- Public, read-only retrieval only.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
