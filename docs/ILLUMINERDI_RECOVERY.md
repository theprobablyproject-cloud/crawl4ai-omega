# The Illuminerdi Historical Recovery Engine

This additive, standard-library-only recovery layer targets theilluminerdi.com and the author identity Corbin Shanklin.

## Independent author-index evidence

Muck Rack's public profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and reports 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

The first four public article-index pages were inspected. Page 5 and later returned a login redirect or empty crawl response. The 347 figure is a profile-reported total-article count, not a fully enumerated or independently reconciled Illuminerdi-only target. Muck Rack notes that its total count can include articles that are not publicly displayed because of licensing restrictions: https://help.muckrack.com/en/articles/8233204-manage-a-journalist-profile

Treat Muck Rack as a discovery index, not the sole authority for authorship or completeness. Preserve co-byline names exactly. Confirm individual bylines against publisher pages or archived captures before marking an entry fully verified.

## Portfolio state — Flight 04

- Current seed: 62 distinct canonical publisher URLs.
- Deduplication key: normalized canonical URL.
- Year distribution: 2020 (17), 2021 (14), 2022 (16), 2023 (4), 2024 (11).
- Muck Rack reports 347 total articles on the journalist profile. Muck Rack's own help explains that the total may include articles not publicly displayable because of licensing, and it is not established here that 347 is an Illuminerdi-only denominator. The arithmetic 62/347 = 17.87% is only a scale comparison against the profile-reported total, not an Illuminerdi portfolio completeness percentage.
- Co-bylines preserved where independently surfaced in Muck Rack: Texas Chainsaw Massacre (Kim Henkel), White Tiger (Aaron Moorhead; Justin Benson), and Daredevil: Born Again / Bullseye vs. Punisher (Aaron Moorhead; Justin Benson).
- LinkedIn profile About section describes two portfolio collections (2020–2023 and 2024), but the exact embedded destination URLs were not exposed by the public retrieval route. Do not substitute guessed URLs. Profile: https://www.linkedin.com/in/corbin-shanklin-writes/
- One original publisher article page (Halloween, March 13, 2024) was retrieved with title/date/byline/body through indexed retrieval. Two additional sample bodies (Welcome To Derry, Nov. 15, 2022; Shazam 2, Aug. 11, 2020) were retrieved through indexed page extraction. These are retrieval observations, not proof that all pages are live at origin.
- Full 347-credit enumeration remains open.

## CDX discovery engine

- Partitions domain discovery by calendar year.
- Separately queries generic author archives and the /author/corbin-shanklin/ path on both root and www hostnames.
- Uses CDX continuation keys and deduplicates captures.
- Writes checkpoint and inventory JSON atomically after every returned page.
- Limits each invocation to a bounded number of pages.
- Uses only Python's standard library; no paid provider or API key.

## Cross-run checkpoint persistence

The orchestrator workflow now attempts one bounded CDX page on same-repository pull-request synchronize events, then commits the checkpoint and inventory back to the same feature branch using the repository's GitHub Actions token. This avoids losing progress when GitHub-hosted runners are destroyed. Fork pull requests are excluded from the write-back. A network/DNS failure is still recorded and committed so the next run can retry.

This write-back is additive to the PR branch only. It does not merge PR #13, deploy, or modify production. The first run using the new workflow completed successfully (run 54). It wrote the checkpoint to the feature branch at commit 3a558eb69e22acd7395898f17fe132685eac4370. The CDX request itself timed out and produced zero archive records, but the timeout state survived the runner and was committed for retry.

## Independent preservation snapshots

Flight 04 created independent dated copies from the current branch snapshot:

- Google Drive — portfolio seed JSON, evidence manifest JSON, and recovery documentation in the existing Project Omega OS archive.
- Dropbox Paper — a master snapshot containing the full 62-record JSON seed and evidence manifest.

These are point-in-time backups of the current snapshot. Automatic synchronization of future checkpoint changes to Drive/Dropbox from GitHub Actions is not configured; the branch-committed checkpoint is the automatic cross-run recovery mechanism.

## Current blockers and evidence

- Muck Rack pages 1–4 were inspected; page 5+ login wall prevents full listing pagination.
- Crawl4AI was blocked by Cloudflare JavaScript challenge on the Muck Rack index.
- Internet Archive CDX runner requests failed at DNS preflight for web.archive.org. This is not evidence that no captures exist.
- LinkedIn profile retrieval through the public browser route was inaccessible; the two embedded portfolio destination URLs remain unresolved.
- Publisher article pages are discoverable through indexed page content; direct live availability varies and has not been confirmed for every record.

## Files

- `data/illuminerdi_article_index_seed.json` — 62-record discovery seed.
- `data/illuminerdi_article_index_seed.csv` — tabular seed.
- `data/illuminerdi_seed_manifest.json` — source/evidence manifest.
- `data/illuminerdi_master_portfolio.json` — consolidated master snapshot with status and coverage metadata.
- `archive_discovery.py` — bounded CDX discovery engine.
- `illuminerdi_checkpoint.json` — cross-run checkpoint committed by the workflow.
- `illuminerdi_inventory.json` — deduplicated CDX capture inventory.

## Boundaries

- Read-only requests to Internet Archive CDX.
- No writes to The Illuminerdi.
- No paid crawler providers or API keys.
- No merge, deployment, or production workflow changes.
- Preserve uncertainty explicitly; discovery records are not equivalent to complete article-body recovery or final byline verification.
