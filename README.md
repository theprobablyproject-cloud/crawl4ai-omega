# Crawl4AI Omega

A deliberately small, manually dispatched crawler running on GitHub Actions standard Linux runners.

## Cost boundary

- This repository must remain **public**.
- The workflow uses only GitHub-hosted standard `ubuntu-latest` runners.
- Workflow trigger is manual only (`workflow_dispatch`); there is no schedule or automatic crawl.
- No larger runners, hosted crawler APIs, paid proxies, external storage, caches, artifacts, package publishing, or deployment.
- The workflow does not use secrets or private repository data.
- Do not change the runner label or add paid services without explicit approval.

GitHub documents standard hosted runner use in public repositories as free and unlimited. This does not make unrelated GitHub products or third-party services free. See [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage).

## Privacy boundary

This is an isolated public repository. Do not add TPP research, unpublished drafts, private correspondence, credentials, permission records, internal workflow definitions, or other non-public information.

## Run

1. Open **Actions** → **Crawl4AI manual crawl**.
2. Choose **Run workflow**.
3. Supply one HTTPS URL on a public host you are authorized to crawl.
4. Keep the run small and respectful. The workflow crawls one page only.

The crawler rejects non-HTTPS URLs, embedded credentials, non-standard ports, localhost/private/reserved IP destinations, and hosts that do not resolve exclusively to globally routable IP addresses. This is a safety preflight, not a complete network egress firewall: only submit trusted public URLs. Do not use it to crawl internal systems, login-protected content, or sites that prohibit automated access.

## Local tests

```bash
python -m unittest discover -s tests -v
```

## Dependencies

Crawl4AI is installed from PyPI at an explicitly pinned version. The project is open source under Apache-2.0; see the [upstream repository](https://github.com/unclecode/crawl4ai) and [installation guide](https://docs.crawl4ai.com/basic/installation/).

## Operational status

The repository is the implementation home. Do not consider the crawler production-ready until the workflow has completed independent tests and the run has been reviewed.
