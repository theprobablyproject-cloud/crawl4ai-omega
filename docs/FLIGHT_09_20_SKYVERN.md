# Flight 09.20 — Skyvern local agent runtime (Option 2)

## Decision
Skyvern is Option 2: a self-hostable browser automation platform with a Python
SDK and local browser runtime. Its local mode supports local model providers
such as Ollama, but the acceptance job deliberately does not invoke a model.

## License and isolation
- Pin: `skyvern[local]==1.0.58`.
- Skyvern is AGPL-3.0. Keep it optional and isolated from core Omega code.
- Review license implications before distributing a combined product or making
  modifications to Skyvern.
- This adapter does not copy Skyvern source code into Omega.

## Cost and activation boundary
- Local-only `Skyvern.local()` mode; no Skyvern Cloud credentials or requests.
- No hosted LLM, Browserbase, paid proxy, CAPTCHA service, or remote browser.
- Telemetry disabled in CI with `SKYVERN_TELEMETRY=false`.
- No model inference in acceptance; local Ollama integration is a separate gate.
- Optional dependency is not added to the core production requirements.
- No secrets or account credentials are stored in this repository.

## Safety
- Fresh headless local Chromium.
- Live smoke test is hard-limited to `https://example.com`.
- One page navigation and title assertion; no login, forms, writes, uploads,
  downloads, or state-changing actions.
- Browser and local client are closed in a `finally` path.
- PR-only acceptance; no deployment or automatic routing.

## Acceptance meaning
A green live smoke test proves the pinned local SDK can launch Chromium,
navigate one bounded public page, read its title, and cleanly close the browser.
It does not prove autonomous AI reasoning, multi-step workflows, CAPTCHA
handling, stealth, or production-grade reliability.

## Routing state
Until CI passes, Skyvern remains PREPARED / DISABLED. Even after acceptance,
it remains excluded from production routing until separately approved.
