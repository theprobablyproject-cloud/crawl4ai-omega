# The Illuminerdi Historical Recovery Engine

This additive, standard-library-only CDX discovery layer targets theilluminerdi.com and the author identity Corbin Shanklin.

## Independent author-index evidence

Muck Rack's public profile identifies Corbin Shanklin as a Freelance Reporter for The Illuminerdi and links to an article index reporting 347 articles:

- https://muckrack.com/corbin-shanklin
- https://muckrack.com/corbin-shanklin/articles

The first four public article-index pages have been inspected. Their visible listings consistently identify theilluminerdi.com as the publication and show article titles, dates, and bylines. Page 5 and later currently return a login redirect or empty crawl response, so 347 is a profile-reported total, not yet a fully enumerated or independently reconciled portfolio count.

Treat Muck Rack as a discovery index, not the sole authority for authorship or completeness. Preserve co-byline names exactly as listed. Confirm individual bylines against publisher pages or archived captures before marking an entry fully verified.

## CDX discovery engine

- Partitions domain discovery by calendar year.
- Separately queries generic author archives and the /author/corbin-shanklin/ path on both root and www hostnames.
- Uses CDX continuation keys and deduplicates captures.
- Writes checkpoint and inventory JSON atomically after every returned page.
- Limits each invocation to a bounded number of pages.
- Uses only Python's standard library; no paid provider or API key.

## Run locally

    python archive_discovery.py --start-year 2020 --end-year 2026 --max-pages 10

Rerun with the same checkpoint and inventory files to resume. The files must remain in the same working directory or be restored from a persistent backup.

Important persistence limitation: GitHub-hosted runners are ephemeral. The current repository workflow does not yet restore or upload these checkpoint files between runs, and Dropbox/Drive synchronization is not yet implemented. Therefore the script is locally resumable, but cross-run durable recovery is not yet verified.

## Outputs

- illuminerdi_checkpoint.json: current job, CDX resume key, completed jobs, deduplication state and records.
- illuminerdi_inventory.json: deduplicated historical URL/capture records.

This is an archive discovery index, not a verified author portfolio. Article-body retrieval and author-byline verification are separate stages.

## Boundaries and current blockers

- Read-only requests to the Internet Archive CDX API.
- No writes to The Illuminerdi.
- No merge, deployment, or production workflow changes.
- HTTP 503, 429, DNS and network failures are checkpointed for retry.
- The current GitHub Actions runner has returned Hostname could not be resolved for web.archive.org. This is a DNS/preflight failure before an HTTP response; it does not establish absence of archive records.

## Current portfolio seed (Flight 03)

A partial evidence-backed seed has been added:

- `data/illuminerdi_article_index_seed.json`
- `data/illuminerdi_article_index_seed.csv`

The seed currently contains 62 distinct canonical publisher URLs with title, publication date, exact byline evidence from indexed original publisher content, and verification status. It is not the complete portfolio and does not represent all 347 records reported by Muck Rack. The Muck Rack listing crawler was tested through the existing Crawl4AI orchestrator but Cloudflare's JavaScript challenge blocked all four public page requests. Exa's indexed original publisher content provided an independent route to the 62-record seed.

Three sample publisher articles have also had their full text extracted successfully through the indexed page retrieval route: the March 13, 2024 Halloween article, the November 15, 2022 Welcome To Derry article, and the August 11, 2020 Shazam 2 article. Their full texts are not copied into this repository; the index preserves canonical URLs, title, date, byline and retrieval status.
