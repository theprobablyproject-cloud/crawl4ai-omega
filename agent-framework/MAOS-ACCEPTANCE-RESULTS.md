# Omega MAOS v1.0 — Acceptance Test Results

- **Mission:** Cloudflare recovery workaround and reusable multi-agent framework
- **Framework source:** `theprobablyproject-cloud/probably-project-website`
- **Source branch:** `omega-agent-framework/reliability-build-20261229`
- **Source commit:** `abc5260a2b6c0cc08260a1c36a102ab9b2981e42`
- **Independent test mirror:** `theprobablyproject-cloud/crawl4ai-omega`, branch `omega/raw-byte-recovery-prototype-20261229`
- **Test workflow run:** [GitHub Actions run 52609621996](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52609621996)
- **Test mirror commit:** `9b1180437326fda11d5025d4fa3281e19f0d9a55`
- **Additional spend:** $0.00
- **Status:** Synthetic multi-context acceptance passed; production source recovery and permanent archive gates remain open.

## 1. Source identity and test isolation

The framework's mission validator, schema, example mission, unit tests, acceptance harness, and MAOS v1.0 document were copied into the isolated recovery repository as an execution mirror. The source and mirror blob SHAs were compared; all six files matched exactly. `agent-framework/SOURCE-LOCK.json` records the canonical source repository, branch, commit, and file blob SHAs.

The source repository's own Actions runner was unavailable during this test. The locked mirror was therefore executed by the independent Actions runner in the recovery repository. This is a separate CI execution context, not a claim that a persistent AI agent runtime exists.

## 2. Automated mission-contract tests

**PASS — 15 tests, 0 failures.**

The run covered:
- Valid mission contract acceptance.
- Invalid permission and missing P3 owner approval rejection.
- Non-zero budget rejection.
- Duplicate task IDs and dependency-cycle rejection.
- Unknown dependency and unknown handoff evidence rejection.
- Overlapping write-path rejection and missing isolated-branch rejection.
- Secret-like field rejection.
- Independent-verifier separation from implementation.
- Completion blocked until verification and archive readback gates pass.
- Source-recovery mission example validation.

## 3. Multi-agent coordination and independent handoff

**PASS — separate producer, independent-QC, and resume jobs.**

- Two independent tasks were assigned disjoint write paths and reconciled successfully.
- A deliberately overlapping write-path variant was rejected.
- The producer emitted a saved handoff packet, evidence references, synthetic source fixture, capsule, and checkpoint.
- A separate QC job received only the saved artifact, inspected the handoff, extracted the capsule, recomputed its file hashes, and explicitly returned `handoff_status=ACCEPTED`.
- The QC job deliberately modified one byte in a fixture file; the verifier detected the mismatch and passed the negative test.

## 4. Synthetic capsule and checkpoint-resume tests

**PASS — synthetic test capsule only.**

- Synthetic capsule archive SHA-256: `b3ac451906e6a1bb87f734d2817b9ce0af881f6677ea5662086d8edd0938afac`.
- A separate QC job extracted the archive and rechecked every fixture file.
- The third job loaded the saved checkpoint and independent QC receipt, then resumed a second mission without relying on hidden conversational context. Resume result: `PASS`.
- CI artifacts were temporary transfer artifacts with one-day retention. They are not permanent backups.

## 5. Production recovery gates — still open

The synthetic harness does **not** certify the Cloudflare production source. The six failing production paths remain:
- `/image-vault.html`
- `/assets/tpp-bright-editorial-image-vault.css`
- `/about.html`
- `/contact.html`
- `/assets/tpp-bright-editorial-about-contact.css`
- `/assets/tpp-bright-editorial-calendar.css`

No complete production source capsule has been created. No partial capsule has been certified or archived. Dropbox upload and independent Dropbox readback have **not** been performed. The Cloudflare Browser Rendering cooldown remains a separate recovery constraint. The immutable production deployment, complete 303-path manifest, and $0.00 ceiling remain unchanged.

## 6. Acceptance disposition

| MAOS v1.0 gate | Result |
| --- | --- |
| Valid mission envelope and fail-closed negative tests | PASS |
| Parallel tasks and disjoint write paths | PASS |
| Handoff accepted by a second execution context | PASS |
| Independent verifier detects seeded mismatch | PASS |
| Synthetic capsule built, extracted, and hash-verified | PASS |
| Production capsule built, independently extracted, and verified | BLOCKED — six exact source files unresolved |
| Capsule saved to Dropbox and independently read back | NOT RUN — production capsule does not exist |
| Second mission resumes from saved checkpoint | PASS |

**Disposition:** Keep MAOS v1.0 at **EXPERIMENTAL implementation / acceptance testing**. Do not promote it to Omega Core Final or claim the full operational acceptance gate is complete until the exact production source capsule is recovered, independently verified, saved to a new Dropbox deployment-ID folder, and independently read back.

No production files, production deployment, public release, merge, credentials, account settings, or provider settings were changed in this test.


## 7. Recovery-verifier integrity regression — 29 December 2026

The separate Cloudflare recovery workflow [run 52611185750](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52611185750) passed the verifier unit tests, including the official 35-case BLAKE3 vector check and a regression test proving that a matching ETag cannot accept a response body whose Pages hash does not match. The recovery verifier now requires exact response-body BLAKE3; ETag remains diagnostic only.

The same run correctly failed the production recovery gate. Six paths remain unresolved: the three HTML pages affected by clean-URL routing and the three page-specific CSS assets whose ETags match the expected Pages keys but whose returned bodies fail the exact hash. Existing GitHub candidates and the Flight 076 archive did not supply matching bytes. The Browser Rendering cooldown remains active.

No production capsule has been created, no partial set has been certified, and no Dropbox capsule upload/readback has occurred. The MAOS implementation and synthetic handoff/capsule/resume harness remain PASS, but full operational acceptance remains BLOCKED until the real production source capsule and independent Dropbox readback gates pass.


## 8. Independent acceptance rerun — 29 December 2026

A later, separate workflow run re-executed the three-context acceptance after the recovery work had expanded. [GitHub Actions run 52612325601](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52612325601) completed successfully:

| Stage | Job ID | Result |
|---|---:|---|
| Producer | 162805494195 | PASS — 15 mission-contract tests; synthetic capsule and checkpoint produced |
| Independent QC | 162805616442 | PASS — separate artifact retrieval, capsule extraction and hash verification; seeded mismatch detected |
| Second-mission resume | 162805758887 | PASS — saved checkpoint and independent QC receipt loaded; second mission resumed |

- Synthetic capsule SHA-256: `93e366327d7176bed7ee706e9a490d85b773243197432a7ce4e7551f5be61094`.
- Producer artifact: `18183371652`; independent-QC artifact: `18183013970`; resume artifact: `18183363062`.
- Independent QC receipt: `handoff_status=ACCEPTED`, `seeded_mismatch_detection=PASS`.
- Resume receipt: `resume_result=PASS`, `budget_usd=0`.

This rerun reconfirms MAOS v1.0 synthetic acceptance. It does not change the production recovery disposition: six Cloudflare paths remain unresolved, no complete source capsule exists, and permanent Dropbox archive/readback remains unperformed.


## 9. Recovery-workflow regression checkpoint — 29 December 2026

[Recovery workflow run 52615461313](https://github.com/theprobablyproject-cloud/crawl4ai-omega/actions/runs/52615461313) also passed the framework and recovery code gates:
- MAOS mission-contract suite: **21 tests passed**.
- Recovery and Browser Run capture/importer suite: **33 tests passed**.
- Browser Run raw-capture JavaScript syntax and six-path input index: PASS.
- Browser Run input import: clean no-op because no live capture was made during the active cooldown.

The production retrieval stage correctly failed closed on the six exact source paths. No source capsule was produced, so independent production-capsule QC and permanent Dropbox archive/readback remain blocked. This run is a code/test regression pass, not production recovery acceptance.
