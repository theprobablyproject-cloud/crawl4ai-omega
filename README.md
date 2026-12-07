# Crawl4AI Omega

A bounded, multi-URL crawler and orchestration layer using Crawl4AI on GitHub Actions standard Linux runners.

## Cost boundary

- This repository must remain **public**.
- Workflows use only GitHub-hosted standard `ubuntu-latest` runners.
- Orchestration is manual via `workflow_dispatch`; pull-request runs are limited to validating proposed code changes.
- No larger runners, hosted crawler APIs, paid proxies, external storage, caches, artifacts, package publishing, or deployment.
- No secrets or private repository data are used.
- Do not change the runner label or add paid services without explicit approval.

GitHub documents standard hosted runner use in public repositories as free and unlimited. This does not make unrelated GitHub products or third-party services free. See [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage).

## Architecture

- `crawler.py`: one-page Crawl4AI engine with conservative public-URL preflight checks.
- `orchestrator.py`: accepts a JSON array of up to 10 URLs, deduplicates and validates targets, runs at most three concurrent crawls, isolates per-URL failures, and emits a structured JSON report.
- `.github/workflows/orchestrator.yml`: manual batch execution plus pull-request validation.
- `tests/`: URL-safety and orchestrator input/routing tests.

The initial provider policy is **Crawl4AI only**. Tavily, Exa and TinyFish are not called by this workflow. They require separate verified account entitlements and explicitly approved adapter configuration before they can be enabled. No provider credentials belong in this public repository.

## Run a batch

1. Open **Actions** → **Omega crawler orchestrator**.
2. Choose **Run workflow**.
3. Supply `urls_json` as a JSON array, for example:
   ```json
   ["https://example.com", "https://www.iana.org/domains/reserved"]
   ```
4. Set concurrency between 1 and 3 (default 3).
5. Submit only public HTTPS pages you are authorized to crawl.

Each page is limited to 8,000 characters in the result report; no artifact or external storage is created. The report appears in the workflow log.

## Safety and limits

The crawler rejects non-HTTPS URLs, embedded credentials, non-standard ports, localhost/private/reserved IP destinations, and hosts that do not resolve exclusively to globally routable IP addresses. This is a safety preflight, not a complete network egress firewall. Only submit trusted public URLs. Do not use it for internal systems, login-protected content, or sites that prohibit automated access.

The orchestrator accepts at most 10 URLs and at most three concurrent crawls. It currently has no persistent queue, scheduled execution, authenticated browser sessions, CAPTCHA bypass, or hosted-provider fallback. It is a persistent codebase with manually launched, ephemeral workers—not an always-on daemon.

## Local tests

```bash
python -m unittest discover -s tests -v
```

## Dependencies

Crawl4AI is installed from PyPI at an explicitly pinned version. The project is open source under Apache-2.0; see the [upstream repository](https://github.com/unclecode/crawl4ai) and [installation guide](https://docs.crawl4ai.com/basic/installation/).

## Operational status

The original single-page crawler has passed independent public-target acceptance runs. The orchestrator has been merged to `main` in PR #1 and its local unit suite passed 17 tests. A hosted live batch acceptance run remains outstanding; do not treat the orchestrator as fully operational until that hosted run succeeds.
