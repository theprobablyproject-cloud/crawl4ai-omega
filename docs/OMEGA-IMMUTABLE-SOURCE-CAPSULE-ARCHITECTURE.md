# Omega immutable production source-capsule architecture

Status: approved design / experimental implementation. No production deployment authority.

## Goals and invariants

- $0.00 operating ceiling. Use free public GitHub-hosted runners only for raw-byte retrieval. No paid actions, services, trials, subscriptions, metered APIs, automatic reloads, or secrets are required by the prototype.
- Production retrieval is read-only HTTPS GET against an immutable Cloudflare Pages deployment URL.
- A capsule is immutable and append-only. Never overwrite an existing deployment capsule or silently replace a prior manifest.
- A recovery capsule is valid only when every included production asset matches its expected Cloudflare Pages BLAKE3 value.
- The prototype branch is experimental. Do not merge it, deploy it, or change either public site without separate Command Forge authorization.
- Temporary GitHub Actions artifacts are transfer objects only (90-day retention), not the permanent archive.

## Capsule contents

Each deployment capsule must contain:
1. Exact source bytes for every deployed path, preserving original relative paths and byte content.
2. Production asset manifest with Cloudflare Pages hash for every path.
3. Deployment metadata: project, deployment ID, immutable URL, creation timestamp, environment, and Functions presence.
4. Source provenance: repository, branch, immutable commit SHA, and clean-tree assertion (commit_dirty=false).
5. Verification receipt: expected and observed Pages BLAKE3, SHA-256, byte length, HTTP status, and per-file outcome.
6. Top-level capsule index and recovery instructions.

## Required pre-deployment sequence

1. Freeze the exact candidate source tree and record its commit SHA.
2. Refuse capsule creation if source is dirty, commit SHA is absent, or source inventory is incomplete.
3. Build the complete deployment bundle from that exact commit, including all static assets and data.
4. Generate the complete Pages-compatible asset manifest and independent SHA-256 inventory.
5. Package the source bundle and receipts into a unique capsule named deployment-ID + commit-SHA + UTC timestamp.
6. Verify the archive by extracting it into a clean temporary directory and recomputing every hash.
7. Archive the capsule in Dropbox before deployment, under:
   /OMEGA DROPBOX/05 — OPERATIONS & RECOVERY/02 — Website & Deployment Source/Source Capsules/YYYY/MM/DD/<deployment-id>/
   Use a new deployment-ID directory; never overwrite.
8. Only after the Dropbox copy is independently read back and its hashes match may a separately authorized deployment proceed.
9. After deployment, record Cloudflare deployment ID, immutable URL, deployment metadata, and post-deploy manifest comparison in a new append-only receipt.

## Permanent archive policy

- Dropbox is the durable source-capsule archive.
- Use one folder per deployment ID. Keep capsule archive, manifest, receipt, and human-readable index together.
- Do not treat the 90-day GitHub Actions artifact as permanent.
- A Dropbox API token or automated Dropbox upload secret is deliberately not introduced by this prototype. Automated upload requires a separate credential/security review and explicit approval. Until then, archive the downloaded verified capsule through the connected Dropbox workflow and perform independent readback.
- Preserve older capsules indefinitely unless the owner separately authorizes a retention policy.

## Recovery procedure

1. Select exact deployment ID and immutable Pages URL from capsule index.
2. Download capsule from Dropbox and verify archive checksum.
3. Extract to a new recovery directory; never overwrite a working source tree.
4. Recompute all Pages BLAKE3 and SHA-256 values against archived manifest.
5. Compare capsule commit and deployment IDs with Cloudflare deployment metadata.
6. Only after separate Command Forge approval may recovered source be used to prepare a new deployment. Recovery itself never deploys.

## Current implementation scope and known limits

- recovery/raw_byte_recovery.py retrieves raw production bytes and validates a scoped 16-file manifest.
- .github/workflows/omega-raw-byte-recovery.yml is manual-only, read-only, and uploads a verified archive as a temporary Actions artifact.
- recovery/production-manifest-2026-12-29.json covers 16 known paths, not all 303 production paths. A complete authoritative 303-path manifest must be acquired before calling this a full-site recovery.
- The first live run is still required to validate Cloudflare edge access and the hash formula end-to-end. A failed or partial run must not be described as successful.
- Permanent Dropbox archiving is specified but not automated. No Dropbox credentials or provider settings are changed.

## Release gates

- [ ] Expand and independently verify the complete production manifest (303 paths).
- [ ] Run the prototype against immutable deployment URL; all paths must match.
- [ ] Confirm capsule archive extracts cleanly and hashes recompute.
- [ ] Archive to a new Dropbox deployment-ID folder and read it back.
- [ ] Add a pre-deployment source-capsule gate to normal build/release process.
- [ ] Require commit_dirty=false, non-empty commit SHA, and archive readback before any future deployment.
- [ ] Obtain separate authorization before merging, changing production workflows, or deploying.
