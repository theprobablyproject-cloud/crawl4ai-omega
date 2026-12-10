# Omega Research Armada Policy
Version: 1.1.0
Flights: 09.17–09.21
Status: runtime-accepted; non-production routing

## Mission and hard boundary

Provide redundant public-web research and crawling capacity while keeping total spend at **$0.00**. This policy is additive to the existing Crawl4AI Omega runner. It does not authorize production deployment, provider calls, paid plans, prepaid credits, top-ups, auto-recharge, or destructive changes.

All provider calls must use only an account entitlement verified from the account's own dashboard or billing/usage records. Public pricing pages establish advertised plan terms, not this account's balance, eligibility, payment state, or remaining quota. Until account-level evidence is captured, a provider is UNKNOWN and disabled for automated routing.

## Routing policy

| Order | Provider | Role | Activation gate | Current policy state |
|---|---|---|---|---|
| Core 1 | Crawl4AI Omega | Primary public-page crawler | Existing bounded URL validation and owner-gated runner | ACTIVE |
| Core 2 | Crawlee Python adapter | Independent local/self-hosted crawler fallback | Runtime acceptance passed; explicit/manual enablement only | ACCEPTED / DISABLED |
| Option 1 | Browser Use 1.0.12 | Local browser-agent runtime | Local Chromium package, contract, and start/stop tests passed; model task tests remain separate | RUNTIME-VERIFIED / DISABLED |
| Option 2 | Skyvern 1.0.58 | Self-hosted browser-agent runtime | Local SDK/browser install, contract, and bounded navigation tests passed; AGPL-3.0 review required | RUNTIME-VERIFIED / DISABLED |
| Option 3 | Stagehand 4.5.0 | Local browser-agent SDK | Local Chrome for Testing, contract, and bounded navigation tests passed; MIT | RUNTIME-VERIFIED / DISABLED |
| 4 — emergency only | TinyFish | Exceptional browser/agent fallback | Use only for a single emergency task; remaining credits may be used for replacement setup only if no working alternative exists and it expedites the setup; verify metering first | EMERGENCY-ONLY |
| Hosted search | Tavily | Search and optional extract/crawl enrichment | Account confirms free plan, free quota, no PAYG/paid billing, and a per-flight credit cap | UNKNOWN / DISABLED |
| Hosted search | Exa | Search/discovery and optional content retrieval | Account confirms free balance, no paid/prepaid/auto-recharge route, and a per-flight credit cap | UNKNOWN / DISABLED |

Native web search may be used as a separately governed research path. It is not represented as a crawler replacement or guaranteed zero-cost provider entitlement.

## Provider entitlement evidence (checked 2026-12-10)

### Tavily

The current public Tavily pricing page advertises a free Researcher plan with 1,000 API credits per month and no credit card required. Tavily's help article, last updated 2026-11-04, says the free plan will not charge unless pay-as-you-go is enabled; it also documents basic search at 1 credit and advanced search at 2 credits. These are advertised plan terms only. The connected account's plan, payment configuration, free balance, remaining credits, key-level limits, and pay-as-you-go state were not accessible through a read-only account inspection in this flight.

No Tavily search, extract, crawl, map, or research request was sent. Do not infer remaining credits from the advertised monthly allowance.

### Exa

The current public Exa pricing page advertises a free Starter plan with $10 in monthly credits, a $10 onboarding bonus, no payment method required, and access to the listed endpoints. This is an advertised plan, not proof that this account has an available balance. The connected account's plan, balance, payment verification, prepaid balance, auto-recharge state, and remaining credits were not accessible through a read-only account inspection in this flight.

Exa Agent runs have usage-based compute/tool pricing and are explicitly excluded from routine routing. Search and content retrieval must also remain disabled until the account's free balance and billing controls are verified.

### TinyFish

TinyFish is retained as an emergency-only reserve. Do not use for routine research, test calls, health checks, or adapter validation. Do not disconnect, top up, enable auto-reload, or spend. The previously observed wallet balance is historical and must not be treated as a current balance.

## Mandatory routing controls

1. Default route remains crawl4ai; do not implicitly call hosted providers.
2. Crawlee is a separate, opt-in fallback. It must not silently replace Crawl4AI or trigger a production workflow.
3. Hosted providers remain disabled unless account-level entitlement evidence is recorded, including plan, free balance/quota, billing mode, and evidence timestamp.
4. Every hosted-provider run must have a bounded per-flight cap, a stop condition, and a no-overage setting verified before execution.
5. Never call Exa Agent for routine work. Never use paid/prepaid credits, PAYG, auto-recharge, or a paid tier. The user's one-time TinyFish-credit allowance is limited to setup of replacement runtimes when no working alternative exists; it does not authorize routine TinyFish use, new spend, top-ups, or auto-reload.
6. If free balance, billing state, or quota is unavailable/ambiguous, route to local Crawl4AI/Crawlee or mark the task BLOCKED/UNKNOWN.
7. Do not include API keys, tokens, account IDs, or private data in this public repository.

## Crawlee adapter contract

- Python package; compatible with the existing Python 3.12 runner.
- Uses Crawlee's BeautifulSoupCrawler for bounded, single-page HTTP crawling.
- Reuses the existing validate_public_https_url safety preflight.
- One requested URL per adapter call; max_requests_per_crawl=1; no link expansion.
- No proxies, hosted storage, third-party API calls, credentials, browser stealth, CAPTCHA bypass, or external billing.
- Crawlee is not added to the production workflow or required dependency set in this change. Install explicitly for local acceptance with: python -m pip install crawlee.
- JavaScript rendering is not enabled in this adapter. A future browser adapter requires separate review and explicit opt-in.
- Unit tests must mock Crawlee; a live public-target acceptance test is a separate, manually authorized step.

## Status vocabulary

- ACTIVE: current behavior is evidenced as operational.
- PREPARED: additive code exists but has not passed all runtime acceptance gates.
- RUNTIME-VERIFIED: the local browser runtime and bounded smoke test passed; this does not certify AI reasoning or production readiness.
- ACCEPTED: runtime acceptance is complete, but routing still requires explicit enablement.
- DISABLED: not eligible for automatic routing.
- UNKNOWN: entitlement or operational evidence is missing.
- BLOCKED: a required prerequisite has failed or cannot be verified.

The three local browser-agent runtimes are runtime-verified only; their LLM reasoning and autonomous multi-step task capabilities remain UNKNOWN until separately tested with a verified zero-cost local model. No status may be upgraded based solely on public marketing/pricing pages or code presence.

See [Omega Armada Runtime Matrix](OMEGA_ARMADA_RUNTIME_MATRIX.md) for the current acceptance evidence, routing states, and draft implementation PRs.
