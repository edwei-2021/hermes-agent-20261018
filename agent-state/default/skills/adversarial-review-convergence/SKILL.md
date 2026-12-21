---
name: adversarial-review-convergence
description: Use when review rounds converge a PR (expert or self-audit).
version: 1
author: H
license: MIT
metadata:
  hermes:
    tags: [code-review, github, testing, ci]
    related_skills: [requesting-code-review, github, system-rebuild-baseline]
---

# Converging an implementation PR through adversarial review rounds

## When to use
- An external expert/reviewer package (README + patch + probe tests) arrives targeting a specific commit of an implementation PR.
- Ed says 「請先自行檢查」「不要來回傳話」 — find remaining defects yourself (self-audit) instead of routing another round through the user.
- A PR is stuck in fix→review→fix churn and needs a convergence gate.
- Two fix attempts on the same defect have failed — Ed's standing cap: 停止亂試, freeze the repo, produce a design-spec + implementation-notes doc for an external expert to review the repo directly (mode C).

Four modes: (A) process an external reviewer's package (README + patch + probe tests) targeting a pinned commit; (B) self-audit when Ed says 不要來回傳話／先自行檢查 — find and fix the remaining defects yourself instead of waiting for the next expert round; (C) freeze the repo and hand off to an external expert when the same defect fails to converge within Ed's two-attempt cap; (D) spec-review round — the reviewed artifact is a design spec (SPEC-REQ) the expert returns with replacement language and/or a boundary-sync patch package.

## Standing rules (Ed, apply every round)
- Never trust the reviewer's README claims ("N failed", "M passed"): reproduce first, verbatim, at the exact target head. Adopt only what actually runs red there.
- Apply reviewer patches verbatim — sha256-compare the zip copy vs the inline doc first, then `git apply --check`, then `git apply`. Do not rewrite their fix (rewriting reopens holes).
- Archive reviewer evidence tests verbatim into `tests/integration/` (not one character changed, no xfail/skip) with a provenance header. They become permanent CI.
- Every decision (adopt/reject + why + landing spot) goes into a dated §-table in the ARCH-SPEC — that table is the review submission, mirrored to the acceptance dir.
- Done = CI terminal state, not pushed. Poll `gh run list` to success/failure, then count from logs:
  `gh run view <id> --log | grep -oE "[0-9]+ tests collected|[0-9]+ passed|[0-9]+ failed|[0-9]+ error" | sort | uniq -c`
  A green job whose collected line shows fewer tests/errors proves nothing.
- Deliverables: GitHub blob links with full commit SHA + filename; one clear ask for Ed per round (usually: forward new head/PR link).
- Scope-shrink proposals from the reviewer: if the disputed path is a real production path (not optional), implement it properly instead of accepting the narrowed scope; record the ruling in the spec.

## Round protocol (mode A)
1. Extract zip to scratch; verify `sha256(patch-in-zip) == sha256(inline copy)`; confirm the repo is clean (`git status --porcelain` empty). Verify the reviewer's repo-state claims with git, not their prose: a targeted pin can be a NON-ancestor of main after a squash-merge (it lives only on the merged branch) — before agreeing to any "rebase first", run `git diff --stat <pin>..<head>`; a docs-only diff means the pin's code IS main's code and the patch applies verbatim to both, no rebase needed.
2. Run baseline + the reviewer's probe files as-is (repo venv, pinned deps, offline) → expect the claimed baseline count and failures. If HEAD ≠ pin, reproduce at the pin in a scratch `git worktree add` (detached) using the main checkout's `.venv/bin/python` — see references recipe; a missing lower-layer repo on PYTHONPATH shows up as ModuleNotFoundError COLLECTION errors, not test failures. If probes pass, the fix already landed or the claim is wrong — say so, don't "fix" green tests. Claimed red-counts are often understated; the red/green DIRECTION and final totals are what must match.
3. `git apply --check` then `git apply` the patch verbatim.
4. Archive reviewer evidence tests verbatim (provenance header + original body). Re-run: repo full suite, then ALL prior rounds' original probe files together — earlier artifacts must stay green.
5. Append §-table to spec, mirror, commit (message names the round + defects), push.
6. Poll CI to terminal; verify collected/passed counts from logs; `gh pr edit` title/body + `gh pr comment` requesting re-review of the new head. Update memory state line.

## Self-audit protocol (mode B)
1. Build a defect taxonomy from all previous rounds — in this codebase family: failure isolation, value-level validation, exception classification, resource lifecycle (exactly-once close), injected clock, honest reporting (failure ≠ zero/absence), replay idempotency. Write your own probe file, one test per invariant.
2. Live-probe the real lower layer to pin expected semantics before writing assertions (e.g. what storage does with duplicate keys in one write, or with the dedup key missing) — never guess a contract you can execute against. Negative-path targets count too: before asserting "failure X must surface", probe that the chosen target actually produces X — a portal that soft-200s any path turns a "404 must error" test into false green; pick a target that genuinely fails and log the soft-200 behaviour as a finding of its own.
3. Red-first honestly: stash ONLY the source fixes (`git stash push -- <src files>`) so new assertions stay in play — a bare `git stash` sweeps the test edits too and the red-check silently never happens (false green). Run probes (expect red on every "fix" invariant, green on "pin" invariants), `git stash pop`, rerun green. Label probes RED@head vs PIN (pre-existing green nailed as regression).
4. Fix everything in one commit; append the invariant table to the spec as a must-stay-green list.
5. Convert the next external round into a terminal gate: state the taxonomy as frozen and ask the reviewer only "can you produce a counterexample OUTSIDE this taxonomy?" — if not, merge. Convergence = closed taxonomy, not a zero-defect round.

## Freeze & handoff protocol (mode C)
Ed's standing rule: the same problem after 2 attempts still not converged → 停止亂試、凍結 repo 狀態，出一份設計規格＋實作修改說明，請外部專家直接看 repo 給審閱後的實作建議. While awaiting the expert, make NO further code attempts — retrying past the cap voids the freeze, and a compressed later session must not resume thrashing either.
1. Freeze clean: working tree empty on a named branch, merge any green+approved PRs so open PR = 0 on every involved repo; record the freeze SHA.
2. Write `docs/EXPERT-REVIEW-*.md` as a docs-only commit on top of the freeze SHA, structure: ① freeze point + primary cause (what problem, how many attempts, what was tried and why it failed) ② reading map (layer → which files, in what order) ③ red-lines list (constraints the reviewer must not propose violating) ④ re-review table of changes already converged this round ⑤ numbered open questions — each with tried-and-failed directions and the decision space.
3. Fixed required reply format: per question 「可採／不可採＋理由＋具體方案（新分支或 patch 建議）」, never push straight to main.
4. To Ed: blob link with full SHA + file body + a copy-paste-ready forwarding blurb (doc link, pinned SHA, what to reply) so the handoff costs him one paste.
5. Land a state anchor (memory / RESUME file): 「凍結於 <SHA>，等專家回 Q1~QN」. Memory has a hard char budget and rejects writes when full — always also drop a dated verification/state file in the task's review dir so state never rides on memory alone. While an Ed gate (e.g. PR-order) is pending, verified patches stay in the scratch worktree; never pre-apply to the official checkout, and close the turn with the anchor + the pending ask rather than waiting.

## Spec-review round (mode D): spec → expert → adoption ledger → freeze
- The spec sent out must be SELF-CONTAINED (cause chain, as-is layering, data-ownership logic, modules to change, exact repo pins) — the external expert has no project context.
- On receipt: verify EVERY finding against the live repo (grep the named file:line, or reproduce the claimed red) BEFORE adopting/rejecting; put the evidence (file:line or reproduced result) into a §0 adoption ledger — one row per finding: summary / ruling+verification / landing section. The ledger is the freeze artifact and proves nothing was adopted blindly.
- If the expert ships a boundary-sync patch package (docs wording + small code fix + guidance doc): run the mode-A integrity checks (sha zip-vs-inline, `git apply --check` at pins, red/green of any new test in a scratch copy), then hold — applying/PR-ing sync patches is a separate Ed approval from the spec freeze and from the feature implementation. The expert validated on their machine, not your CI: after applying and PR-ing, poll CI to terminal like any other PR; fixing a reviewer test's CI-job placement is part of the same approved PR, not a new approval.
- Acceptance gates may cite only DEPLOYED, implemented behavior: a frozen-but-unimplemented policy must not be promised in billing/verification gates, and a one-time observed value (card counts, timings) is never a durable invariant — write live gates as 'non-constant assertion + policy actually running'.
- If the review shows the spec (or a merged doc) misdescribed current behavior, fix the historical doc as its own small docs change in the same round — preserve the raw observations, correct only the instrument description — and list it in the spec's to-do section.
- Freeze = Ed's ruling on the versioned doc; the implementation plan (diff + test list) is a SECOND, separate approval. Never bundle 'freeze spec' and 'start implementing' into one ask.
- Any new term introduced to Ed needs a concrete old/new example inline (actual strings side by side), never just a definition.

## Pitfalls
- Completeness checks must check VALUES through the whole chain (identity → envelope → JSON payload), not field presence: blank/bool/dict-typed IDs, None rows, non-JSON payloads pass field checks and later authorize false removals. A row-level try that only catches the validator's declared exception still aborts the round when a later layer raises a different type — validate everything the storage will validate, inside the same per-row try.
- Failure isolation must extend to EVERY storage port (fetch, ingest, digest read), not just fetch; but isolate only the library's declared error family (match by type name/`code`, cross-package isinstance is unreliable) — other exception types are programmer errors and must propagate visibly.
- Settlement/advance operations need the storage's replay-dedup key bound (e.g. round id); live-probe what happens when it's None before allowing it — silent bypass means replay double-settles (false removal).
- Poison-item deadlock: row-level isolation must exist on ALL ingest paths (scan AND backfill/cursor loops), or one bad row stalls the cursor forever; skip + count + advance, report `invalid_rows`.
- Before adding a strict guard, grep the archived reviewer tests — verbatim artifacts cannot be modified; a guard that breaks them needs narrowing (or an explicit, flagged spec change).
- String-replace edits with `hermes_tools.read_file`: use `["text"]` (`["content"]` carries line-number prefixes, so `assert old in s` fails); `assert s.count(old)==1` before every replace; py_compile after.
- Multi-path pytest invocations: paths must be absolute or `$HOME`-expanded unquoted — a `~` inside the arg string yields "no tests ran in 0.00s", which is a path miss, not a result; fix the path and rerun. The same "no tests ran" also means the named test FILE does not exist (silent new-file creation failure) — `ls` the path before concluding.
- **Reviewer-shipped tests can be locally green yet die at CI job boundaries**: CI jobs install different dependency sets than your local venv — a test importing a module that needs an optional extra fails in seconds at *collection* in the unit job (ImportError, not a test failure), while the full local suite is green. Before landing, learn the repo convention (`grep -rn importorskip tests/` + read which files each workflow job actually runs), then: `pytest.importorskip("<extra>")` above the import so the unit job skips it, AND add an explicit run step for the file to the job that installs the extra — skip without a run step means the test runs in zero jobs (dead gate that proves nothing). After CI passes, grep the run log for the test name to prove it executed somewhere.
- Hand-rolled patch-section extraction must key on `--- `/`+++ ` file headers, NOT `diff --git` — patches delivered inside documents often omit git headers; a `diff --git`-keyed extractor emits an EMPTY patch, and `patch -p1` / `patch -R` on empty input succeed with rc 0 → you "reversed" nothing and falsely conclude the reviewer's red claim failed. Assert the extraction is non-empty; prove red-on-pristine by adding the reviewer's new test to a PRISTINE copy instead of partially reverse-applying an applied patch (see references).
- Self-written fixture doubles must cover everything the loaded config declares (an egress dict missing a declared source raises KeyError and kills an unrelated green pin).
- Admission/lifecycle guards must reject unknown return objects loudly (TypeError → error closure) instead of falling through and running unadmitted.
- `task_id`-like identifiers that reach filesystem paths need a charset gate (`[A-Za-z0-9][A-Za-z0-9_-]*`) before Path join.
- Error labels must STACK, never replace: lower layers declare `code` as downstream decision data (e.g. `pool_unknown` = deploy misconfig vs `invalid_record` = data issue — different remediation). A wrapping layer that writes its own coarse tag (`ingest_error:591`) erases the cause; build `f"{own_tag}:{code}:{detail}"` preserving code/detail/source attributes. Ed caught exactly this in R5.

See `references/convergence-commands.md` for copy-paste command sequences (zip verify, red-first stash, CI log counting, gh PR update).
