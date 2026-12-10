# Flight 09.19 — Browser Use local agent runtime

## Decision
Browser Use is Option 1 in the three-alternative TinyFish replacement stack. The
MIT-licensed Python library can drive local Chromium and can use a local model.
It is kept separate from its hosted Browser Use Cloud service.

## Cost and activation boundary
- Package: `browser-use==1.0.12`, pinned exactly.
- Local Chromium only: adapter explicitly constructs `Browser("chromium")`.
- No Browser Use Cloud key, cloud browser, hosted agent, web-search endpoint,
  stealth service, proxy, or CAPTCHA solver is used by this acceptance workflow.
- No LLM inference is invoked in CI. Full agent reasoning requires a separately
  configured model. Prefer a local Ollama-compatible model to preserve $0.00;
  hosted model APIs are disabled until their account/billing entitlements are
  independently verified and expressly approved.
- The package is optional and is not added to production requirements or the
  existing Crawl4AI/Crawlee orchestrator route.

## Safety
- Fresh temporary Chromium profile.
- Browser Use domain allowlist restricted to `example.com`.
- IP-address blocking enabled.
- One browser process start/stop per smoke test; no crawling, form submission,
  login, file upload/download, or state-changing website action.
- PR-only CI acceptance; no deployment and no production activation.

## Acceptance meaning
A green live smoke test proves the pinned library installs and its local Chromium
runtime starts and stops in CI. It does not prove model reasoning, CAPTCHA
handling, stealth, or production-grade multi-step task success. Those remain
unverified until a zero-cost local model integration is separately tested.

## Acceptance result — 2026-12-10

<badge>LOCAL BROWSER RUNTIME VERIFIED</badge>

- GitHub Actions run: https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/48583615655
- Pinned Browser Use and Playwright packages installed successfully.
- Offline adapter contract tests passed.
- Real local Chromium start/stop smoke test passed on the Ubuntu 24.04 runner.
- The existing Crawl4AI bounded public crawl and Crawlee acceptance jobs also passed in the same run.

This verifies the local browser runtime only. It does **not** verify LLM reasoning,
multi-step autonomous task success, web search, CAPTCHA handling, stealth, or
production routing. A zero-cost local model integration remains a separate gate.

## Routing state
Browser Use is now an **accepted optional local runtime**, but remains
**DISABLED from production routing**. It may be invoked only through an explicit
operator-approved test or local workflow. No merge, deployment, or automatic
activation occurred.
