# Flight 09.21 — Stagehand local browser-agent SDK (Option 3)

## Decision
Stagehand is Option 3: an MIT-licensed browser-agent SDK with local Chromium support. Its local browser does not require a Browserbase account. Hosted Browserbase browsers and model services are separate products and are not used by this acceptance workflow.

## Cost and activation boundary
- Pin: `@browserbasehq/stagehand==4.5.0`.
- Local Chrome for Testing only via `localBrowser.launch()`.
- No Browserbase API key, Browserbase Cloud browser, proxy, hosted model, or Model Gateway.
- No LLM inference in CI. AI primitives such as observe/act/extract require a separately configured model; prefer a local model endpoint to preserve $0.00.
- Optional dependency only; not added to core production routing.
- No credentials or API keys stored in the repository.

## Safety
- Fresh headless local Chrome for Testing browser.
- Smoke adapter rejects all URLs except `https://example.com`.
- One navigation and title assertion; no login, forms, writes, uploads, downloads, or state-changing actions.
- Stagehand client and browser are closed in cleanup paths.
- PR-only acceptance; no deployment or automatic activation.

## Acceptance meaning
A green live smoke test proves Stagehand initializes against a local Chromium browser, navigates one bounded public page, reads its title, and closes cleanly. It does not prove model reasoning, autonomous multi-step tasks, CAPTCHA handling, stealth, or production-grade reliability.

## Routing state
Until CI passes, Stagehand remains PREPARED / DISABLED. Even after acceptance, it remains excluded from production routing until separately approved.
