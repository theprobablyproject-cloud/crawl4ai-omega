# Flight 09.22 — Agent-level acceptance gate

A PR is accepted only when all three task markers appear in the same workflow run:

- `OMEGA_BROWSER_USE_AGENT_TASK_OK`
- `OMEGA_SKYVERN_AGENT_TASK_OK`
- `OMEGA_STAGEHAND_AGENT_TASK_OK`

The job must also show the local Ollama model health check passed and no hosted
model or browser credentials were provided. A startup-only test, a mocked LLM,
or a deterministic Playwright-only extraction does not satisfy this gate.

The agent must derive both expected values from the live local fixture page. For the heading field, it must read the first actual HTML h1 element and must not substitute paragraph text, StaticText, or body text. The test
runner independently checks the returned structured output against the
allowlisted fixture's expected title and H1. No agent may follow links or
perform state-changing actions.

Until the combined job is green, all three agents remain
`RUNTIME-VERIFIED / MODEL-TASK-PENDING / DISABLED`.
