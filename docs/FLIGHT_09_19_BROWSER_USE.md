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

## Current CI state
The runtime is not considered accepted until the PR-only job completes with a
green local Chromium smoke test. Until then this option remains PREPARED /
DISABLED and must not be selected by production routing.
