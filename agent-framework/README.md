# Omega Multi-Agent Operating System (MAOS) v1.0

This directory contains the reusable, provider-neutral mission operating framework for Project Omega. It is designed for multi-agent, multi-mission work with explicit authority, bounded permissions, isolated workspaces, independent verification, evidence-linked handoffs, durable checkpoints, and safe resume.

## Core components

- `MULTI-AGENT-MISSION-OPERATIONS-v1.0.md` — end-to-end mission lifecycle and operating standard.
- `TEAM-OPERATING-MODEL.md` — role separation, delegation, and independent-QC model.
- `OPERATING-RULES.md` — permission ceilings, write boundaries, and fail-closed rules.
- `mission-contract.schema.json` — machine-readable mission contract.
- `mission_contract.py` — validator for mission authority, tasks, dependencies, paths, evidence, and handoffs.
- `examples/source-recovery-mission.json` — reusable mission example.
- `acceptance_harness.py` — synthetic producer → independent QC → checkpoint resume acceptance harness.
- `ACCEPTANCE-RESULTS-2026-12-29.md` — inspectable evidence for the first bounded three-context acceptance pass.

## Basic use

1. Define the mission, authority, budget, workspace, agent roles, task dependencies, write-path partitions, evidence requirements, and acceptance gates in a mission JSON file.
2. Declare `workspace.allowed_paths`, keep every read/write path inside that allowlist, and validate the mission against the schema and `mission_contract.py` before delegation.
3. Assign disjoint write paths to implementation agents; any overlapping write set fails closed.
4. Require each agent to return its deliverable, evidence references, and a durable checkpoint.
5. Transfer a manifest-bound artifact to a separate QC context. QC independently extracts and verifies it, and must detect seeded corruption.
6. Resume only from the saved checkpoint after an explicit accepted handoff. A new mission receives a new mission ID.

## Safety defaults

- $0.00 budget ceiling unless the mission owner explicitly authorizes otherwise.
- No production writes, merges, deployments, permission changes, or provider changes by default.
- Experimental work remains on an explicitly named isolated branch.
- No self-approval: the implementation context cannot be its own independent verifier.
- Missing evidence, unknown dependencies, permission escalation, path traversal, out-of-allowlist reads/writes, overlapping writes, duplicate evidence/handoff IDs, or failed integrity checks block acceptance.
- A synthetic acceptance pass is not production certification.

## Validation

Run:

```bash
python -m json.tool agent-framework/mission-contract.schema.json
python -m json.tool agent-framework/examples/source-recovery-mission.json
cd agent-framework
python -m unittest discover -s tests -p 'test_*.py' -v
python acceptance_harness.py produce --output omega-producer
python acceptance_harness.py verify --input omega-producer --output omega-qc
python acceptance_harness.py resume --input omega-producer --qc omega-qc --output omega-resume
```

The CI workflow `.github/workflows/omega-agent-framework-acceptance.yml` runs these stages in three separate jobs and passes artifacts between them.
