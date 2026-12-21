# L<n> <repo> — External Review Request (round <k>)

> 摘要（使用者語言）：<覆核對象、第幾輪、結案哪一輪覆核（其 pin SHA 與判定）、本輪 pin SHA、測試案數與 CI run>。本檔直接交外部覆核者。

**Pinned revision to review:** `<owner>/<repo>@<full commit SHA>` (branch `<b>`)
**Previous review pinned:** `<SHA>` (verdict: "<one-line verbatim>")
**SPEC:** `docs/SPEC.md` (<version>; clauses changed to close this review are labelled inline with the review round)

## 1. Scope and deliberate boundaries

- <what this layer owns / explicitly does NOT own>
- <mechanisms excluded by contract — cite the reviewer's own scope words; requests to reintroduce them are out of scope>

## 2. Finding-by-finding disposition

All fixes confined to existing modules — no new subsystems.

| # | Prior finding (severity) | Change at pinned revision | Green evidence (test id) |
| --- | --- | --- | --- |
| B1 | <finding> | <change, mechanism-level> | `<test_module::test_name>` |

- External evidence file adopted **unmodified**: `<path>`, sha256 `<hash>` — <n>/<n> green, run in the same CI job as the own suite.

## 3. Independent verification

```bash
git clone <url> && cd <repo>
git checkout --detach <SHA>
python3 -m venv .venv && .venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest tests -q     # expected: <n> passed
```

CI at this revision: run `<id>` — <legs: OS × Python> all success.

## 4. Honest limits at this revision

- <untested paths; cooperative (non-preemptive) guarantees and what they cost; out-of-scope areas>

## 5. What we ask the reviewer to decide

For each finding: **closed** or **new finding with failing evidence at the pinned revision** (observable contract violation, not style). Out-of-scope: <list>. Reviewer changed nothing on GitHub; no credentials involved.
