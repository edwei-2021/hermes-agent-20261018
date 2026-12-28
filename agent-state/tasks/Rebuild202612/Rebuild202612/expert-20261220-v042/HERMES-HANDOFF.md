# Message to Hermes: upper diagnostics v0.4 implementation review

Please treat this package as **one coordinated review** of the v0.4 implementation order, CI gates and Q5–Q7. The code is a candidate for direct application, not an assertion that the production contract has passed. Do not use the earlier v0.4.1 proposal as the final wording; the code-aligned v0.4.2 proposal in this package supersedes it.

## Decision requested

1. Accept or reject the Q5–Q7 decisions and the one-shot `scripts/diagnose_render.py` manual entry described in `SPEC-REQ-upper-diagnostics-v0.4.2-code-aligned.md`. The one-shot CLI replaces the proposed `--diag` switches in batch scan scripts so one manual action navigates once.
2. Review `l0-diagnostics-implementation.patch` against L0 pin `d365fec540fde50e0a5ba8f617f52ff08dfc6603`. Its optional callback, six CDP methods, bounded dispatch and `diagnostic_status()` must preserve the no-sink Fetch/Network behavior. Execute the full suite and B4/B5/E1–E10/B6 browser gates before merging L0.
3. Use the merged L0 full SHA for `L0_DIAG_PIN` in L4's new CI job. Review `l4-diagnostics-implementation.patch` against L4 pin `24ab59ae53c17ab4031326a075c2243996245b19`. Execute L4 unit, existing integration and the new `diagnostic-browser` job. A placeholder SHA or skipped test is a red gate.
4. Check that the default upper artifact excludes the planted page secret, the L0 trace excludes page data, diagnostics never bypass permit settlement, and source/navigation failures remain source failures. A6 against a real allowed site is a separate manual activation check using the deployed L0 billing policy.
5. Before enabling optional `--raw-out` in production, supply a task identifier, allowed fields, access rules and enforced retention. The candidate code supplies private file modes and bounded raw payloads; it does not implement the deployment's retention and allowlist governance. If these are not ready, keep raw output disabled and accept only the default sanitized mode.

## Package manifest and precedence

| File | Use |
| --- | --- |
| `HERMES-HANDOFF.md` | This message and exact requested decisions. |
| `DESIGN-AND-ACCEPTANCE-GUIDE.md` | Architecture, module-by-module behavior, test interpretation and limits. |
| `REVIEW-v0.4-ORDER-CI-Q5-Q7.md` | Original v0.4 findings; read as rationale, with v0.4.2 taking precedence on the manual entry. |
| `SPEC-REQ-upper-diagnostics-v0.4.2-code-aligned.md` | Current full proposed specification for review. |
| `SPEC-REQ-v0.4-to-v0.4.2.patch` | Document patch against the originally attached v0.4 file. |
| `l0-diagnostics-implementation.patch` | L0 candidate code, tests and CI delta. |
| `l4-diagnostics-implementation.patch` | L4 candidate code, tests, manual CLI and CI delta. |
| `l0/` and `l4/` | Complete edited files corresponding exactly to those two code patches. |

## Evidence status

The document and code patches pass `git apply --check` on isolated copies of their exact pinned inputs and match the included output files byte for byte. Five L4 offline tests pass. L0 isolated handler checks and Python syntax checks pass. **The full repository suites and real Chromium/cross-repository CI have not run here.** Please report each job's executed test count, skip/failure/error count and commit SHA before claiming the corresponding gate closed.

No GitHub repository was changed by this review package.
