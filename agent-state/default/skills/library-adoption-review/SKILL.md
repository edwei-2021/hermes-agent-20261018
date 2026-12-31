---
name: library-adoption-review
description: "Use when asked if a lib is usable: smoke-test, then verdict."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [review, libraries, adoption, evaluation, pypi, smoke-test, stealth]
    related_skills: [quant-strategy-repo-review, spike, blocked-page-recovery]
---

# Library Adoption Review（repo「是否可用」評估）

Answer "is <repo/library> usable?" with an empirical gate — the deliverable is a verdict
（直接可用 / 改造可用 / 不可用）backed by executed evidence, never a README summary.
Working files live in a per-task dir (`~/Task<date>RepoReview/`, Ed's per-task-directory rule).

## When to Use

Ed shares a GitHub repo or PyPI package (often a mirror under `edwei-2021/<name>-<MMDD>`)
and asks 是否可用 / 能不能用 / 要不要採用 — an adoption verdict for OUR pipeline. Not for
trading-strategy repos (quant-strategy-repo-review owns those) and not for throwaway
feasibility prototypes (spike).

## Procedure

1. **Clone + identify provenance.** `git log --oneline` plus README/pyproject URLs tell
   whether the repo is a mirror/fork of an upstream project. If so, pull upstream health
   too: `curl -s https://pypi.org/pypi/<pkg>/json` (release list, upload dates,
   requires-python) and the GitHub API (stars, forks, pushed_at, open_issues_count —
   retrievable via web search of the api.github.com URL). Abandoned upstream + single
   hobby author = expect defects; state it up front.
2. **Read the whole core source before running anything.** Small libs fit in a few files;
   read them fully and flag design smells: a resource RETURNED from inside `async with`
   (object is dead after the block exits), config fields never read (dead params),
   hardcoded browser channels/paths, README imports that don't match the package name.
3. **Install isolated.** `python3 -m venv venv --system-site-packages` reuses already-
   downloaded browser drivers. If the only blocker is a `requires-python` gate on pure-
   Python code, `pip install -e . --ignore-requires-python --no-deps` — the gate is
   metadata; verify whether the code actually runs on this interpreter.
   `pip index versions <pkg>` returning "No matching distribution found" usually means
   the requires-python gate excludes THIS interpreter, not that the package is missing —
   the PyPI JSON call distinguishes the two.
4. **Run its own tests** (`pytest -q`). Passing mock tests prove nothing about real-API
   usability — mocks bypass exactly the calls that break.
5. **Real smoke test — exercise the README flagship path AS DOCUMENTED**, unmodified,
   with page/state assertions. Record the exact exception class + message as evidence.
   Then re-implement the intended usage correctly to separate library bugs from usage
   errors — the "改造可用" verdict requires the corrected path actually passing.
6. **Adversarial checks matching how OUR pipeline actually uses it**, not the toy happy
   path:
   - Type whatever language the pipeline really types (CJK). Per-key `keyboard.press()`
     accepts only ASCII key names and dies on Chinese characters.
   - Interact with elements after scrolling (off-viewport). Humanization wrappers often
     omit scroll-into-view and click silently at stale viewport-relative coords.
   - Verify the claimed EFFECT is observable from the page side, not just that the call
     returned. See references/browser-stealth-claims.md for the probe recipes.
7. **Deliver.** FINDINGS.md in the task dir: verdict line first（直接可用/改造可用/
   不可用 — one line, before any detail), then numbered defects with measured error
   strings, what passed, integration caveats, and a minimal adoption path. Chat reply =
   verdict + defects + recommendation in short 台灣口語 sentences; attach FINDINGS.md via
   MEDIA:; give blob links with commit SHA for the reviewed code (Ed's blob rule). State
   which LAYER to absorb — a wrapper's real value is often its underlying dependency,
   not the wrapper itself.

## Pitfalls

- Never trust README claims (entry point, imports, logging, install steps) — run each
  once. Hobby libs ship broken flagship APIs.
- Before writing up a "failure", rule out your own harness first: reproduce with a
  minimal decisive probe and prove the mechanism. data-URL/inline-script quirks,
  evaluate world isolation, and stale viewport coords all generate false failures;
  a defect report that blames the library for a harness artifact loses Ed's trust.
- Ed's decision is adopt vs skip vs absorb-layer — end with one concrete minimal
  experiment he can approve (e.g. side-by-side run on one target site, compare block
  rates), never an open-ended "could consider".
- 獲准做「真站並排 A/B」時附三條止損契約：①先跑離線 fixture 腿（本地假站、零外連）
  證明兩個待比物件在**同一 harness** 下都能完走——把「測試架壞」與「站方擋」先分離
  才准上真站；②每腿只 1 頁、見錯即停不重試，**腿 A 失敗則腿 B 不發**（環境因素未
  排除前不疊量，尤其保護桶）；③失敗若定性為我方客戶端/閘道缺陷→先修復∕合併∕復驗
  再重跑，禁帶著已知缺陷續測；並排只換待比變數一項，其餘參數雨腿同值。
