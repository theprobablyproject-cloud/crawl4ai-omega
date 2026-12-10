# OmegaPath local-model agent acceptance

This harness moves beyond browser startup tests. Each runtime must call the
same local Ollama model, inspect one bounded public page, return the same
structured evidence, and close its browser.

## Shared task contract
- Model: `qwen2.5:3b-instruct` served by a local Ollama process.
- Target: `https://example.com` only.
- Expected evidence: document title and primary H1 are both `Example Domain`.
- No links, clicks, forms, uploads, downloads, logins, or writes.
- No Browser Use Cloud, Browserbase Cloud, Skyvern Cloud, hosted model, or API key.
- Ollama telemetry and product telemetry are disabled where supported.
- Each agent has a bounded timeout and step count.

## Runtime roles
- Browser Use: full local browser agent using Pydantic AI's OpenAI-compatible
  client against the Ollama local endpoint.
- Skyvern: embedded local server, in-memory SQLite, local browser, and
  LiteLLM's Ollama Chat provider.
- Stagehand: local Chrome for Testing and a client-side model callback to
  Ollama's native structured-output chat endpoint.
- Crawl4AI remains the bounded fetch/extract crawler; the agent harness is
  the orchestration/interaction layer. The components are complementary,
  not interchangeable.

## Acceptance meaning
A passing task proves that the named runtime used the local model to complete
one deterministic extraction task. It does not prove general-purpose
autonomous reliability, CAPTCHA handling, logged-in workflows, or production
readiness. The same task should be repeated across a larger safe test suite
before considering any routing change.

## Cost and activation
No paid service, paid API, hosted inference, TinyFish, or credentials are used.
The Ollama model is downloaded into the ephemeral CI runner. These tests do
not enable production routing or deploy anything.
