# Agent 001 — Usability-First Architecture Direction

- **Decision ID:** OMEGA-ADR-A001
- **Status:** Approved; priority clarified by owner
- **Original approval date:** 2026-12-21
- **Priority clarification date:** 2026-12-21
- **Authority:** Explicit owner direction through Omega Forge
- **Scope:** Agent 001 and the proposed specialist-agent team
- **Core impact:** None. OMEGA CORE FINAL v0.1 remains unchanged and authoritative.

## 1. Primary objective: a usable digital staff

The immediate goal is to reduce the owner's maintenance burden by building a coordinated team of useful, specialized AI agents for The Probably Project.

The owner should be able to give a plain-English instruction from a phone, such as asking Omega Command to assemble the relevant team, inspect assigned areas, identify and complete authorized work, verify results, and return a concise team report with only necessary owner decisions.

**Usability and dependable task completion take priority over portability and runtime independence.**

The system should be designed around practical recurring work, clear specialist responsibilities, coordination, safe execution, verification, and an easy owner experience. Do not delay useful team capabilities merely to achieve a portable package or independent runtime first.

## 2. Proposed team structure

Names and assignments below are the initial proposed roster. They are role definitions, not claims that separate autonomous agents already exist.

- **Omega Command — Coordinator:** receives the owner's request, selects specialists, divides work, tracks dependencies, consolidates findings, escalates decisions, and reports completion.
- **Timmy — Editorial Web Steward:** checks Editorial Web pages, presentation, navigation, links, content consistency, and quality issues.
- **John — Constellation Registry Steward:** checks records, aliases, relationships, metadata, duplicates, and consistency.
- **Billy — Image Vault Steward:** checks asset organization, image quality, metadata, provenance, rights notes, and presentation.
- **Ella — Editorial Research and Writing:** reviews project notes and research, identifies worthwhile article opportunities, prepares sourced outlines and drafts, and flags factual gaps.
- **Kimberly — Social Publishing Steward:** adapts approved editorial material for social channels, prepares platform-specific posts, tracks scheduling/publication status, and publishes only with the required authorization.
- **Quality Control — Cross-team verification:** independently checks important outputs, source accuracy, links, formatting, scope, and completion evidence. This may initially be a shared duty rather than a separate agent.

Specialists must have clear boundaries and must not silently take over one another's responsibilities. Omega Command coordinates; it does not bypass the owner's authority.

## 3. How the team should work

The target operating cycle is:

1. **Owner gives one plain-English assignment** from the phone.
2. **Command selects the relevant specialists** and gives each a bounded mission.
3. **Specialists inspect current sources and precedent** before proposing or making changes.
4. **Work proceeds in parallel only when tasks are genuinely independent**; dependent tasks run in the correct order.
5. **Authorized changes are made in the correct isolated workspace** with source and history preserved.
6. **Quality Control or an independent check verifies the result** against the requested outcome.
7. **Command consolidates the results** into one short report: completed, needs owner decision, blocked, and not verified.
8. **Owner handles only meaningful editorial, rights, publication, or other approval decisions.**

Routine read-only checks and explicitly pre-approved low-risk tasks should require minimal interruptions. Publication, external communications, rights-sensitive use, destructive changes, production deployment, spending, and permission expansion retain their required approval gates.

## 4. Honest current-state definition

Today, Agent 001 is a defined framework operated through ChatGPT and connected tools. The successful missions so far prove that this environment can perform real, bounded actions and verify their results.

The proposed Timmy, John, Billy, Ella, and Kimberly are **not yet five separately running autonomous workers**. No persistent background work, independent scheduling, or automatic between-session activity should be implied unless a runtime actually provides and verifies it.

The near-term practical implementation can use role-specific profiles and mission procedures coordinated by Omega Command inside the available phone-first environment. This is useful orchestration, but it is not the same as independently running agents.

Build toward increasing separation and persistence only where it improves usability and can be done safely within the $0.00 ceiling.

## 5. Priority order

1. **Usability:** owner can delegate real recurring work in plain English with minimal friction.
2. **Reliability:** agents perform bounded tasks, verify outcomes, preserve records, and report honestly.
3. **Coordination:** specialists can work together, share approved context, avoid duplicated effort, and escalate dependencies.
4. **Reduced maintenance:** recurring checks and safe routine work become easier to initiate and manage, without pretending unsupported background autonomy exists.
5. **Portability:** role definitions, knowledge, workflows, and evidence should remain organized and exportable where practical.
6. **Runtime and model independence:** pursue when useful, but do not make these prerequisites for delivering a usable team.

The owner has stated that portability and independence remain long-term goals, but are lower priority than usability. This clarification supersedes the earlier equal-priority wording in this document.

## 6. Long-term portability and independence goals

When they become useful and feasible, continue toward:
- Exportable agent profiles, instructions, knowledge, workflows, and mission records.
- An independent runtime outside ChatGPT.
- Ability to move between compatible devices and storage.
- Ability to switch underlying AI models without rebuilding specialist roles.

These are future goals, not current capabilities. Exporting agent instructions does not export or train the underlying AI model. A local runtime may still rely on a hosted model; fully local/offline operation is a separate capability.

## 7. Phone-first and cost constraints

- Routine planning, delegation, review, repository operations, and approvals must be possible from the owner's phone.
- Do not require a desktop, local terminal, or desktop-only setup.
- Additional spend ceiling: **$0.00**.
- No paid services, paid trials, subscriptions, metered dependencies, chargeable fallback, or automatic billing.
- No TinyFish.
- Preserve IDs, source, provenance, snapshots, history, and recoverability.
- Do not modify production websites or approved Core authority as part of this architecture decision.
- Use isolated branches and reversible changes.
- If a task cannot safely or honestly be completed with currently available phone-first tools, report the exact blocker and propose a practical alternative.

## 8. Immediate implementation sequence

1. Define the first useful specialist roster and clear job boundaries.
2. Inventory existing project workflows, source records, and recurring maintenance needs.
3. Create concise role profiles and reusable mission checklists for the first specialists.
4. Establish Omega Command's delegation, coordination, and consolidated reporting procedure.
5. Run one small, useful team assignment that produces a reviewable result.
6. Improve the workflow based on measured time saved, quality, missed issues, and owner effort.
7. Add scheduling, persistence, and independent runtime only when supported, useful, and free.

## 9. Authority boundary

This is an Agent 001/team architecture decision only. It does not amend, supersede, or reinterpret OMEGA CORE FINAL v0.1. All existing cost, safety, permission, preservation, and verification rules remain in force.
