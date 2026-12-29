# Phone-First Runtime — Omega Agent Framework

Version: 0.1  
Status: Owner-required operating standard  
Date: 2026-12-21

## Requirement
The complete agent-building and operating workflow must be usable from the owner's phone. No required step may depend on a desktop computer, local terminal, desktop-only setup, or physical keyboard.

## Supported execution routes

### Route 1 — Codex Mobile Cloud
Use the Codex surface in the ChatGPT mobile app and choose a Cloud environment. Connect the private GitHub repository and select the approved feature branch. Confirm that the environment and current usage are available at $0.00 before running. Do not use the connected-computer route because it requires a separately configured Mac or Windows host.

Cloud availability and plan limits are subject to the user's account and product rollout. Never assume access, unlimited usage, or free compute. If the Cloud environment is unavailable or would incur a charge, stop.

### Route 2 — ChatGPT mobile conversation with connected tools
When Codex Cloud is unavailable, ChatGPT can act as the task runtime within the mobile conversation using the connected services/tools available to that session. The agent's instructions, task boundaries, project context, and evidence requirements remain the same.

Only use tools that are actually available and authorized in the current session. A read-only mission must not call write actions, even if the connector technically exposes them. For later write missions, require explicit scope-specific owner approval and keep changes on an isolated branch.

## Runtime independence
The agent's identity and operating contract are stored in repository files, not in a particular product's hidden configuration. A runtime adapter translates the same mission into the capabilities of Codex, ChatGPT, or another approved engine. Switching runtimes must not silently widen permissions.

## Cost gate
Before every run, confirm:
- No paid API key is used.
- No subscription, trial, metered service, paid cloud environment, or automatic billing is activated.
- The user's incremental spend remains $0.00.
- Usage limits and availability are understood well enough to proceed.

If any item is uncertain, pause before incurring cost.

## Owner experience
- The owner can start, guide, approve, and review work from the phone.
- Use short plain-English status updates.
- Use Omega Forge checkpoints for decisions.
- Do not ask the owner to copy large command blocks when a connected tool can perform the work.
- Do not claim a task is running independently or in the background unless the runtime confirms it.

## Current first-mission runtime
OMEGA-001-MISSION-001 is being performed in the current ChatGPT mobile conversation using connected GitHub read operations only. This is a task execution of the portable agent profile, not proof of a permanently running autonomous service.
