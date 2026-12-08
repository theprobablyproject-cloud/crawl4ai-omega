# Crawl4AI Omega

A bounded, multi-URL crawler and orchestration layer using Crawl4AI on GitHub Actions standard Linux runners.

## Cost boundary

- This repository must remain **public**.
- Workflows use only GitHub-hosted standard `ubuntu-latest` runners.
- Orchestration supports owner-gated event dispatch through a specially formatted GitHub issue; `workflow_dispatch` remains available as a manual fallback. Pull-request runs validate proposed code changes.
- No larger runners, hosted crawler APIs, paid proxies, external storage, caches, artifacts, package publishing, or deployment.
- No secrets or private repository data are used.
- Do not change the runner label or add paid services without explicit approval.

GitHub documents standard hosted runner use in public repositories as free and unlimited. This does not make unrelated GitHub products or third-party services free. See [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage).

## Architecture

- `crawler.py`: one-page Crawl4AI engine with conservative public-URL preflight checks.
- `orchestrator.py`: accepts a JSON array of up to 10 URLs, deduplicates and validates targets, runs at most three concurrent crawls, isolates per-URL failures, and emits a structured JSON report.
- `issue_request.py`: validates the strict owner-authored issue payload before passing it to the existing URL safety checks.
- `.github/workflows/orchestrator.yml`: owner-gated issue-event dispatch, manual fallback, and pull-request validation.
- `tests/`: URL-safety and orchestrator input/routing tests.

The initial provider policy is **Crawl4AI only**. Tavily, Exa and TinyFish are not called by this workflow. They require separate verified account entitlements and explicitly approved adapter configuration before they can be enabled. No provider credentials belong in this public repository.

## Run a batch

### Event-driven (preferred)

Create an issue in this repository with a title beginning exactly `[OMEGA-JOB]`. The workflow runs only when the issue author is the repository owner (`author_association == OWNER`); other issue events do not start a job. The issue body must be raw JSON with exactly these two keys:

```json
{
  "urls": ["https://example.com", "https://www.iana.org/domains/reserved"],
  "concurrency": 2
}
```

The workflow validates the request, runs the existing URL-safety tests and bounded crawler, and prints the structured result in the GitHub Actions log. Issue bodies are public in this public repository: submit only public URLs and never include credentials, private data, or confidential material. Each issue starts one independent batch; there is no persistent queue or automatic retry.

### Manual fallback

1. Open **Actions** → **Omega crawler orchestrator**.
2. Choose **Run workflow**.
3. Supply `urls_json` as a JSON array, for example `["https://example.com", "https://www.iana.org/domains/reserved"]`.
4. Set concurrency between 1 and 3 (default 2).
5. Submit only public HTTPS pages you are authorized to crawl.

Each page is limited to 8,000 characters in the result report; no artifact or external storage is created. The report appears in the workflow log.

## Safety and limits

The crawler rejects non-HTTPS URLs, embedded credentials, non-standard ports, localhost/private/reserved IP destinations, and hosts that do not resolve exclusively to globally routable IP addresses. This is a safety preflight, not a complete network egress firewall. Only submit trusted public URLs. Do not use it for internal systems, login-protected content, or sites that prohibit automated access.

The orchestrator accepts at most 10 URLs and at most three concurrent crawls. It currently has no persistent queue, scheduled execution, authenticated browser sessions, CAPTCHA bypass, or hosted-provider fallback. It is a persistent codebase with event-triggered, ephemeral workers—not an always-on daemon.

## Local tests

```bash
python -m unittest discover -s tests -v
```

## Dependencies

Crawl4AI is installed from PyPI at an explicitly pinned version. The project is open source under Apache-2.0; see the [upstream repository](https://github.com/unclecode/crawl4ai) and [installation guide](https://docs.crawl4ai.com/basic/installation/).

## Operational status

The original single-page crawler has passed independent public-target acceptance runs. The bounded multi-URL orchestrator is active on `main`. The owner-gated issue-event dispatch was merged in PR #2 and accepted end to end: owner-authored issue #3 automatically triggered Actions run #6, which passed all 24 tests and crawled both public test URLs successfully (2 requested, 2 succeeded, 0 failed) using Crawl4AI only. Manual `workflow_dispatch` remains available as a fallback. The worker is event-triggered and ephemeral; this is not an always-on daemon or persistent queue. Issue bodies are public, so submit only public URLs and non-confidential requests.
