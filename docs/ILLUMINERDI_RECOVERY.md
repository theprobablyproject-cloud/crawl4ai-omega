# The Illuminerdi Historical Recovery Engine

This is an additive, standard-library-only CDX discovery layer for the existing
Crawl4AI Omega repository. It targets **theilluminerdi.com** and seeds the
author identity **Corbin Shanklin**.

## External author index seed\n\nMuck Rack maintains a public author profile and article index for Corbin Shanklin:\n\n- https://muckrack.com/corbin-shanklin\n- https://muckrack.com/corbin-shanklin/articles\n\nTreat this as a discovery seed, not the sole authority for authorship or completeness. Preserve each article's listed publication, date, byline and canonical URL, then reconcile it against the publisher page and Wayback captures. The profile currently displays 347 articles in its broader article archive; do not assume all 347 are The Illuminerdi items until publication-filtered.\n\n## What it does

- Partitions the historical domain index by calendar year.
- Separately queries both root and `www` author archive paths.
- Uses the Internet Archive CDX resumption-key protocol instead of offset-only
  pagination.
- Deduplicates captures and writes a checkpoint plus URL/capture inventory
  atomically after every page.
- Limits each invocation to a bounded number of CDX pages. Rerunning with the
  same checkpoint and inventory paths resumes from the saved job and resume key.
- Uses only Python's standard library. No API key or paid crawler is required.

## Run

```bash
python archive_discovery.py --start-year 2020 --end-year 2026 --max-pages 10
```

To continue, rerun the same command in the same working directory. Keep both
`illuminerdy_checkpoint.json` and `illuminerdy_inventory.json`; the checkpoint
contains the current job index, CDX resume key, completed jobs and deduplication
state. Do not delete or reset it between batches.

## Output

- `illuminerdy_checkpoint.json`: resumable crawl state and accumulated CDX records.
- `illuminerdy_inventory.json`: deduplicated historical URL/capture inventory.

The output is a discovery index, not a verified author portfolio. Article
bylines must be checked on individual captures or independent copies before
being marked as confirmed credits.

## Boundaries

- Read-only requests to the Internet Archive CDX API.
- No writes to The Illuminerdi.
- No deployment or production changes.
- A 503/429/network failure is checkpointed; rerun to retry.
- Article-body retrieval and external backup synchronization are separate
  follow-on stages and are not claimed as complete by this script.
