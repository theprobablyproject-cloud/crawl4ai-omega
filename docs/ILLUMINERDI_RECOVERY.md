# The Illuminerdi Historical Recovery Engine

This additive recovery layer targets theilluminerdi.com and author identity Corbin Shanklin. No paid crawler or provider has been used.

## Discovery sources and scope

Muck Rack's public author profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and displays a profile-reported total of 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

Muck Rack's help documentation distinguishes licensed/displayed article count from total article count attributed to a journalist profile. The 347 total is profile-wide and is not confirmed as The Illuminerdi-only. It is not a valid denominator for a publication-specific recovery percentage.

## Portfolio state — Flight 04

- Expanded seed: 136 distinct exact The Illuminerdi URLs; year distribution 2020 (17), 2021 (14), 2022 (79), 2023 (15), 2024 (11).
- Expansion from the original 62-record seed: page 2 added 23, page 3 added 10, and page 4 added 41 unique URLs. Muck Rack pages 1–4 have been inspected; page 5+ remains blocked by public login-wall retrieval.
- All 136 seed records contain title, date and byline fields. Current status labels classify 71 as Muck Rack listing-level byline records, 62 as other indexed byline evidence, and 3 as publisher-page byline verification records. The Halloween record also carries indexed publisher-page byline/body evidence, bringing publisher-page content byline confirmations to 4. These are not all current live-origin confirmations.
- Eight records preserve co-bylines. Co-authors remain intact.
- Exact URL duplicates: 0. Host-normalized duplicate groups: 1. The Penguin (2022-11-25) exists under both www and non-www hosts with matching title/date/byline; both source URLs remain preserved pending canonical redirect/tag verification. Host-normalized path groups: 135.
- Three distinct full article bodies have been retrieved: Shazam 2 (2020), Welcome To Derry (2022), and Halloween (2024). Full article text is not copied into this repository.
- Common Crawl now provides an independent WARC body recovery for Shazam 2; this is an additional source for an existing body, not a fourth unique article.
- Three Agents of Fandom credits remain separately classified as other-publication credits. One Koala Man-related Illuminerdi URL remains an unverified candidate and is excluded from the verified seed.
- LinkedIn About still describes two portfolio collections (2020–2023 and 2024), but exact embedded hrefs remain unresolved.
- The 347 Muck Rack profile-reported total is not confirmed to be Illuminerdi-only. No publication-specific completion percentage is valid.

## Original publisher retrieval

- Publisher-page content byline evidence is recorded for four records: Hellraiser (Sept. 8, 2022), Deadpool 3 (Sept. 30, 2022), The Last of Us Episode 2 (Jan. 29, 2023), and Halloween (Mar. 13, 2024). The first two are recorded as publisher-page content retrievals; the latter two use indexed publisher-page content. Current live-origin availability remains a separate status.
- Full article bodies retrieved: Shazam 2 (Aug. 11, 2020), Welcome To Derry (Nov. 15, 2022), and Halloween (Mar. 13, 2024). The Last of Us, Deadpool 3 and Hellraiser byline evidence does not by itself establish full-body recovery.
- Shazam 2 now has a second, independent retrieval route: Common Crawl CC-MAIN-2020-50. Its WARC capture timestamp is 20201129013114; the archived HTTP response is 200 OK; the recovered article body contains the Corbin Shanklin byline and 408 words. The body hash and WARC byte-range provenance are stored in `data/illuminerdi_commoncrawl_evidence.json`.
- The full body text is not copied into the repository. The evidence file preserves retrieval metadata and a text hash, not the copyrighted article text.
- Indexed retrieval, archived WARC retrieval, publisher-page content retrieval, and current live-origin verification remain distinct evidence classes.

## Internet Archive CDX discovery and durable checkpoints

- The branch checkpoint and inventory currently contain 3,000 unique capture rows from the domain-2020 capture-time partition. The checkpoint is at job index 0 of 11, has zero completed jobs, retains its continuation key, and currently records a retryable `URLError: Connection refused` for domain-2020.
- Run 78 and run 80 completed successfully; run 83 completed with 28 tests and checkpoint persistence, while its archive request ended with connection refused under `continue-on-error`. Run 85 completed overall with 28 tests and checkpoint persistence and added 1,000 capture rows, but `archive_discovery.py` then exited 1 with `URLError: Connection refused`; the step is marked `continue-on-error`, so the workflow conclusion is success even though archive discovery itself was partial.
- Run 65 previously failed checkpoint write-back because the branch ref advanced during push. Later runs 78, 80, 83 and 85 demonstrate successful persistence after the retry fix.
- Run 84 is `action_required` with no jobs exposed. No approval or merge action has been taken.
- Internet Archive failures (earlier HTTP 503/DNS errors and the latest connection refusal) are infrastructure outcomes, not proof that captures do not exist.

## Common Crawl — bounded public archive recovery

- The public Common Crawl collection catalogue returned HTTP 200. The index endpoint is free and public; requests were kept sequential and bounded.
- Exact URL checks for Halloween (2024), Welcome To Derry (2022), and The Last of Us (2023) returned no-capture results or HTTP 504 gateway timeouts in the tested collections. These results are collection-specific and inconclusive.
- Shazam 2 (Aug. 11, 2020) was found in CC-MAIN-2020-50. A 23,037-byte WARC range was retrieved (HTTP 206); the decompressed record contains an archived publisher response of HTTP 200 OK, title, Corbin Shanklin byline and 408-word article body.
- This is the first successful Common Crawl body recovery in this project. Full provenance and hash: `data/illuminerdi_commoncrawl_evidence.json`.

## Independent preservation

- Google Drive's five current snapshot files were downloaded and read back successfully (HTTP 200): the 136-record master portfolio, 136-record evidence manifest, recovery notes, 3,000-row Wayback inventory, and 3,000-row checkpoint. Metadata and content counts were checked.
- Dropbox Paper's 136-URL master snapshot was re-read at revision 4: 1,669 lines and 137 unique Illuminerdi URLs (136 seed records plus the one unverified Koala Man candidate). The six sections and record batches were present.
- Google Drive and Dropbox are independent dated snapshots, not live synchronization. GitHub branch checkpoint persistence remains the automated cross-run path; new evidence requires fresh snapshots.

## Files

- `data/illuminerdi_article_index_seed.json` — 136-record canonical URL seed with body-retrieval and byline evidence fields.
- `data/illuminerdi_article_index_seed.csv` — matching 136-record CSV with aligned evidence columns.
- `data/illuminerdi_seed_manifest.json` — enumeration and evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot, other-publication credits and unverified candidates.
- `data/illuminerdi_commoncrawl_evidence.json` — Common Crawl query results and Shazam 2 WARC provenance; no article text.
- `archive_discovery.py` — bounded Wayback CDX discovery engine.
- `illuminerdi_checkpoint.json` and `illuminerdi_inventory.json` — persisted 3,000-row archive checkpoint and inventory.

## Boundaries

- Public, read-only retrieval only.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
