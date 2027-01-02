# Omega Armada Runtime Matrix
Updated: 2026-12-10
Policy: $0.00 new spend; additive-only; no deployment; no automatic activation.

## Runtime order

| Order | System | Primary role | Acceptance evidence | Routing state |
|---|---|---|---|---|
| Core 1 | Crawl4AI Omega | Primary bounded public crawler | Existing unit/safety tests and bounded public crawl CI passed | ACTIVE |
| Core 2 | Crawlee adapter | Independent local/self-hosted crawler fallback | Install, mocked contract tests, and one-page public smoke passed in Flight 09.18 and later regression runs | ACCEPTED / DISABLED |
| Option 1 | Browser Use 1.0.12 | Local browser-agent runtime | Pinned package installed; offline tests and real Chromium start/stop passed | RUNTIME-VERIFIED / DISABLED |
| Option 2 | Skyvern 1.0.58 | Self-hostable browser-agent runtime and SDK | Local extra installed; offline tests and real local Chromium navigation/title check passed | RUNTIME-VERIFIED / DISABLED |
| Option 3 | Stagehand 4.5.0 | Local browser-agent SDK | Stagehand initialized against Chrome for Testing; URL guard and live navigation/title check passed | RUNTIME-VERIFIED / DISABLED |
| Emergency 4 | TinyFish | Exceptional browser/agent fallback only | No TinyFish calls or credits used in these flights | EMERGENCY-ONLY |

Tavily and Exa remain hosted search/extract candidates only. Account-level plan,
free balance, billing mode, PAYG/prepaid/auto-recharge state, and remaining
quota were not verifiable; both remain UNKNOWN / DISABLED.

## What “runtime-verified” means

Each option passed package installation, offline adapter contract checks, and a
real local browser start/navigation/cleanup smoke test. These results verify
that the local browser runtime is operational. They do **not** verify model
reasoning, autonomous multi-step task completion, CAPTCHA handling, stealth,
or production reliability.

No hosted LLM, model gateway, Browserbase Cloud, paid proxy, or paid browser
service was used. A local-model integration and task-level evaluation are
separate acceptance gates. No credentials or API keys were stored in the repo.

## Cost and safety controls

- $0.00 new spend; no paid plan, trial, metered dependency, or top-up.
- No TinyFish usage or credit consumption. The user's one-time allowance to
  use remaining TinyFish credits for setup was not needed.
- All smoke navigation was limited to the public test page
  `https://example.com`; no login, form submission, downloads, uploads, or
  state-changing activity.
- Optional dependencies remain outside core production requirements.
- All additions are draft PRs; nothing was merged or deployed.
- No automatic provider routing or fallback selection was enabled.

## Draft implementation branches

- Browser Use: https://github.com/theprobablyproject-cloud/crawl4ai-omega/pull/6
- Skyvern: https://github.com/theprobablyproject-cloud/crawl4ai-omega/pull/7
- Stagehand: https://github.com/theprobablyproject-cloud/crawl4ai-omega/pull/8

## Important licensing note

- Browser Use: MIT.
- Skyvern: AGPL-3.0; review license implications before distributing a combined
  product or modifying/distributing Skyvern.
- Stagehand: MIT.

The runtime status does not authorize merging, deployment, or production
activation. Those remain separate approval gates.
