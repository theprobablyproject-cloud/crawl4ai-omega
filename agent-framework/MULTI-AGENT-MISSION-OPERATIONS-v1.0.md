# Omega Multi-Agent Mission Operations Standard v1.0

- **Document ID:** OMEGA-MAOS-001
- **Status:** Experimental implementation / acceptance testing
- **Date:** 2026-12-29
- **Authority:** OMEGA CORE FINAL v0.1; owner-approved mission scope; applicable CMOP and CommandForge protocol
- **Cost ceiling:** USD $0.00
- **Core impact:** None. This standard does not amend Omega Core Final.

## 1. Purpose

Provide one repeatable mission contract for Omega Command and any specialist agents working across multiple Project Omega missions. The standard is designed for phone-first use, low-friction delegation, parallel work where safe, clean handoffs, evidence-backed verification, and durable recovery.

This standard defines how agents are coordinated. It does not claim that named specialists are persistent background processes or that separate agent instances are currently deployed. A role profile is not proof of a running agent. Use only runtimes and tools actually available in the current session.

## 2. Authority and permission model

Every mission has one owner, one mission ID, one bounded scope, one cost ceiling, one designated workspace, one permission ceiling, and one observable definition of done.

- **P0 — Observe:** read, inspect, diagnose, compare, and report.
- **P1 — Prepare:** create drafts, plans, tests, and proposed patches in an isolated workspace.
- **P2 — Modify isolated work:** make only the specifically approved, reversible changes on the named branch/workspace.
- **P3 — External / production:** publish, deploy, send, change live systems, alter access or credentials, or affect external users. Requires a fresh, exact, action-specific owner approval immediately before execution.
- **Prohibited:** any paid/metered operation, credential exposure, access-control bypass, destructive unapproved change, or action outside the owner's stated scope.

Permission is task-scoped and expires with the task. Tool availability is not authorization. A coordinator cannot grant permission to another agent. Every delegated task inherits the mission's restrictions and may be assigned a lower permission level, never a higher one.

## 3. Standard mission envelope

Use `mission-contract.schema.json` as the portable data shape and `mission_contract.py` as the dependency-free validator. A mission envelope must identify:

- Mission ID, title, owner, objective, status, creation timestamp, and schema version.
- Included and excluded scope.
- Budget fixed at exactly $0.00.
- Maximum permission level and the owner-approval receipt when P2/P3 is authorized.
- Exact repository/workspace, branch, and permitted paths.
- Named agent/task assignments, role, inputs, deliverables, permission level, write paths, and dependencies.
- Acceptance checks, independent verifier, and evidence register.
- Current checkpoint and structured handoff records.

Do not place secrets, API keys, access tokens, passwords, private credentials, or sensitive personal data in mission envelopes, handoffs, logs, or public repositories.

## 4. Coordinator and specialist responsibilities

**Omega Command / Agent 001**
- Compile the owner instruction into one mission envelope.
- Read current authority, source-of-truth records, prior precedent, and actual connected-tool capabilities.
- Decompose work into bounded tasks and select only relevant specialists.
- Assign dependencies and disjoint write paths.
- Track status, evidence, blockers, and approval gates.
- Reconcile specialist outputs and provide one consolidated owner report.
- Never self-approve an owner-only decision or imply independent execution where none exists.

**Specialists**
- Accept only the assigned task ID and scope.
- Read the mission envelope and inherited Core/Operating Rules before acting.
- Return findings and deliverables with exact paths, source references, test evidence, and unresolved limitations.
- Do not expand scope, alter another task's files, change permissions, or perform P3 actions.

**Quality Control**
- Independently verifies high-impact outputs against the acceptance criteria and source evidence.
- Must not be the same agent identity that performed the implementation being verified.
- If no separate agent/runtime is available, state that independent-agent verification is unavailable and use a clearly labelled independent tool/source check or owner review. Never relabel self-review as independent verification.

## 5. Decomposition and safe parallelism

Split a mission into small tasks with stable task IDs. Each task states its inputs, outputs, acceptance checks, permission ceiling, allowed tools, workspace, read paths, write paths, dependencies, and handoff destination.

Tasks may run in parallel only when:
1. Their required inputs are available.
2. Neither task depends on the other's output.
3. Their write paths do not overlap.
4. They do not compete for a single external side effect or shared mutable record.
5. The same mission budget, approval boundary, and source baseline apply.

When write paths overlap, serialize the tasks with an explicit dependency or assign one writer. Do not have two agents edit the same file or record concurrently. Shared read-only sources are permitted.

## 6. Required handoff packet

Every delegated task returns a structured handoff containing:

- Mission ID and task ID.
- Sending agent and receiving agent.
- Status: READY, ACCEPTED, IN_PROGRESS, BLOCKED, or COMPLETE.
- Exact inputs inspected and their source/version identifiers.
- Work performed and files/records changed.
- Evidence IDs, URLs, checksums, test output, or readback references.
- Known limitations, unresolved questions, and risks.
- Next action and whether owner approval is required.
- Timestamp and checkpoint ID.

A handoff is not accepted merely because a message was sent. The receiving agent must confirm the mission/task identity, inspect the referenced evidence, and explicitly accept or reject the handoff.

## 7. Mission state machine

Allowed mission states are PLANNED, AUTHORIZED, IN_PROGRESS, VERIFICATION, BLOCKED, NEEDS_OWNER_DECISION, and COMPLETE.

- PLANNED → AUTHORIZED only after the owner authorization and scope are recorded.
- AUTHORIZED → IN_PROGRESS when the assigned work starts.
- IN_PROGRESS → VERIFICATION when deliverables are ready.
- Any active state may move to BLOCKED or NEEDS_OWNER_DECISION with a reason and evidence.
- BLOCKED resumes only after the blocker is resolved or the owner changes scope.
- VERIFICATION → COMPLETE only when required checks pass, evidence is recorded, archive/readback requirements are satisfied, and no required owner decision remains.
- Never mark a mission COMPLETE when a test failed, an asset is missing, an archive cannot be restored, or a required check was not run.

The validator enforces dependency integrity, unique task/agent IDs, permission ceilings, approval receipts, write-path conflict rules, independent-verifier separation, and completion gates.

## 8. Evidence, checkpoints, and durable memory

Create a checkpoint at mission entry, after material decisions, after each meaningful execution phase, before any approval gate, and at closeout. Each checkpoint records the mission ID, timestamp, current state, completed tasks, pending tasks, evidence references, risks, next action, and authorization boundary.

Evidence must be inspectable. Prefer exact source URLs, repository paths and commit SHAs, native system readbacks, hashes, test output, and document revisions. Preserve the raw evidence where feasible. Distinguish:
- **PASS:** exact acceptance test succeeded with evidence.
- **FAIL:** test ran and failed.
- **NOT RUN:** no test was performed.
- **NOT VERIFIED:** evidence is insufficient or unavailable.
- **BLOCKED:** the check cannot proceed under current permissions/resources.

Save durable decisions and reusable procedures to the approved Notion governance layer and link them from the Omega Pouch. Keep source files and immutable deployment capsules in the designated archive layer. Do not treat a temporary CI artifact as a permanent backup.

## 9. Immutable source-capsule and recovery contract

For every future website deployment, the release owner must create a unique, immutable capsule before deployment. It must include:
1. Exact build/source bytes for every deployed path.
2. Complete deployment manifest and Pages BLAKE3 for every path.
3. Independent SHA-256 inventory and file byte lengths.
4. Project, deployment ID, immutable deployment URL, environment, and creation time.
5. Repository, branch, clean commit SHA, and clean-tree assertion.
6. Per-file verification receipt, source URL, response metadata, and provenance.
7. Archive SHA-256, successful extraction/self-check, and recovery instructions.

Refuse capsule certification if the commit SHA is absent, the tree is dirty, the manifest is incomplete, any file hash differs, or archive self-check fails. Archive to a new Dropbox deployment-ID folder; never overwrite an earlier capsule. Independently read back the Dropbox archive and recompute its hashes before a separately authorized deployment proceeds.

Recovery is read-only. Retrieve from one or more independent sources, but accept bytes only when their Pages BLAKE3 exactly matches the authoritative deployment manifest. Record all failed sources and attempts. Do not substitute a semantically similar file, an ETag alone, or a repository candidate that does not hash-match. Do not create or archive a partial capsule as a complete source recovery.

## 10. Failure and retry rules

- Retry only transient failures, with bounded attempts and recorded backoff.
- Do not repeat an unknown write outcome blindly; read the target state first.
- On hash mismatch, stop capsule creation for that mission and preserve the mismatch evidence.
- On permission, quota, rate-limit, or cost uncertainty, stop before crossing the boundary.
- On conflicting agent outputs, preserve both, compare their evidence, and assign an independent adjudication task.
- Never hide a failed run by replacing its record with a later successful attempt; append the new attempt and link the predecessor.

## 11. Owner-facing closeout

Omega Command reports, in plain English:
- What was requested and the mission ID.
- What each specialist completed.
- What passed, failed, was not run, or remains unverified.
- Exact files/records/branches affected.
- Current mission state and archive/readback status.
- Cost status (must remain $0.00).
- The one next action that genuinely needs the owner.

Use the CommandForge presentation lock: clickable action labels and submitted payloads begin exactly `Enter CyberStream`; provide a copyable handoff where a reusable instruction is needed. A clickable is a handoff, not evidence that its action ran.

## 12. Acceptance gates for operational status

This standard remains EXPERIMENTAL until all of the following are demonstrated:
- Valid mission envelope passes automated validation.
- Invalid permission, cost, dependency, collision, secret, and completion cases fail closed.
- Two or more tasks can be assigned and reconciled without overlapping writes.
- A task handoff is accepted by a second agent/context using only the saved packet and evidence.
- Independent verification detects a deliberately seeded mismatch.
- A recovery capsule is built, independently extracted, and hash-verified.
- The capsule is saved to Dropbox and independently read back.
- A second mission resumes from the saved checkpoint without relying on hidden conversational context.

Passing documentation or unit tests alone does not prove a separate multi-agent runtime exists. Do not promote this standard into Omega Core Final until repeatable field tests justify it.

## 13. Acceptance-test checkpoint — 2026-12-29

The synthetic multi-context acceptance harness passed on GitHub Actions run [52609621996](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52609621996). Fifteen mission-contract tests passed; parallel disjoint-write checks passed; a separate QC job accepted a saved handoff packet, independently extracted and verified a synthetic capsule, and detected a deliberately seeded byte mismatch; a third job resumed a second mission from the saved checkpoint.

Full evidence and gate-by-gate disposition: [MAOS-ACCEPTANCE-RESULTS.md](./MAOS-ACCEPTANCE-RESULTS.md).

**Important boundary:** these results validate the mission contract and synthetic multi-context harness only. They do not certify the Cloudflare production source. Six exact production files remain unresolved; no complete production capsule exists; Dropbox archive/readback is not run. Keep this standard **EXPERIMENTAL**. Do not promote it to Omega Core Final or claim full operational acceptance until the production capsule and independent Dropbox readback gates pass.


## 14. Workspace path allowlists and evidence identity — 2026-12-29

Every mission must declare `workspace.allowed_paths`, even when the list is empty. Every agent `read_paths` and `write_paths` entry must be a safe repository-relative path and must be contained within one of those allowed roots. Absolute paths, parent traversal (`..`), backslashes, and paths outside the allowlist fail closed. Write paths still require P2 or higher and a named isolated branch; parallel write-path overlap still requires serialization or a single writer.

Evidence IDs and handoff IDs must be unique within each mission. This prevents ambiguous references when a mission is resumed or handed to a separate QC context.

The validator, schema, and tests now enforce these boundaries. Acceptance run [52615443764](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52615443764) passed 21 mission-contract tests and the three separate producer, independent-QC, and second-mission-resume jobs. The run remains synthetic acceptance only; the production Cloudflare capsule and independent Dropbox readback gates remain open. The standard remains **EXPERIMENTAL** and is not promoted to Omega Core Final.
