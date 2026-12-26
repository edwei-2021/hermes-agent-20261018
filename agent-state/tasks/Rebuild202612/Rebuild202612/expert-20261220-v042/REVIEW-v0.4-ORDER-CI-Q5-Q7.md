# Hermes upper diagnostics v0.4 review: order, CI gates, Q5–Q7

Review date: 2026-12-20. Target: the attached `SPEC-REQ-upper-diagnostics-20261220.md` v0.4. Repository pins in that file were checked against the current public `main`: L0 `d365fec540fde50e0a5ba8f617f52ff08dfc6603`, L4 `24ab59ae53c17ab4031326a075c2243996245b19`, L1 `7f4795e272e30f88124bf8be6aebc2ba3d0c9dcd`.

## Disposition

Accept the **two-repository merge order** (L0 API before L4 integration) after the amendments below. The prior ten ownership findings remain accepted; this review does not reopen them. The attached v0.4 can be frozen as v0.4.1 after Hermes resolves these implementation/acceptance details. No GitHub repository was modified here.

## Q5–Q7 decisions

| Question | Decision | Acceptance consequence |
| --- | --- | --- |
| Q5 DOM drift | Attribute **key** counts cannot distinguish a changed CSS `class` or `id` value. A single digest of the entire token set detects an unspecified change and can be disturbed by unrelated nodes. Keep default structural counts and bounded fingerprints tied to candidate nodes/paths; if comparing fingerprints across runs, use a stable upper-owned HMAC key, not an unkeyed digest as a privacy claim. Exact changed tokens require the explicit restricted upper artifact. | `selector_hits=0` plus structural drift is `possible_dom_drift`, never a proved “class renamed” diagnosis. Test same structure/renamed class, unrelated-node change, and no-card shell separately. |
| Q6 load milestone | Include `Page.loadEventFired` as the sixth event. L0 already listens to it for `navigate()`; delivering one more optional envelope needs no additional `Page.enable` or origin request. | Test DOMContentLoaded and load independently. Neither establishes that an SPA has finished hydration; sample the DOM at the declared wait/settle boundary. |
| Q7 callback scope | Keep L0 `launch(on_event=...)` so handlers and diagnostic domains exist before the first navigation. L4 owns one collector per `render()` call. The current `_render_one()` launches one browser, creates one context/page and navigates once, so no multi-page slicing is needed for this version. | A future reusable-browser mode needs an explicit L4 `render_id` and context/target scope **before** navigation; frame/load milestones alone do not delimit same-document SPA changes. Do not add a per-navigation callback to L0 in this release. |

## Required corrections to Appendix B and acceptance gates

1. **B6 must prove execution.** The L0 `unit` job installs `[dev]`; the `browser` job installs `[dev,browser]` and pinned Chromium. A top-level `pytest.importorskip("websockets")` makes the unit job intentionally skip; a green pytest exit code on a skipped B6 is insufficient. Put B6 in the browser job and assert from its own JUnit XML that at least the declared minimum number of tests ran, with zero skipped, failed or errored. `check_diagnostic_junit.py` in this package is a ready-to-copy stdlib gate. Keep E1–E10 evidence and B6 evidence separate.
2. **At least one B6 case must use real Chromium and 127.0.0.1.** Fake CDP tests are useful for early event order, callback failure and oversized events; the real loopback case must prove that an exception/console event travels through the governed browser while permit accounting stays correct. `console.error` proves `Runtime.consoleAPICalled`; it does not guarantee `Log.entryAdded`. Exercise Log with its own controlled event case.
3. **Expose incomplete status to L4.** The proposed `on_event: Callable[[dict], None]` cannot convey a failed domain enable, callback exception or dropped event back to a caller when that same callback fails. Add a generic `ManagedBrowser.diagnostic_status()` (or equivalent structured close result) with enable/callback/dispatch failure counts and `incomplete`. L4 combines this with its own collector drops. An oversized raw CDP event must be dropped and counted rather than cut into a misleading partial dict. Close must hand off already-received diagnostic events or mark evidence incomplete before L4 flushes.
4. **PR-2 needs one real cross-repository fixture test.** The proposed L4 unit tests intentionally avoid importing L0. They validate the collector but cannot verify L0→L4 transport, lifetime, context filtering or post-close artifact flush. Add a dedicated integration job that pins the **merged PR-1 SHA**, installs browser dependencies, runs Chromium only against 127.0.0.1, and checks exception/console/DOM evidence, status propagation, L0 sink separation and permit settlement. This need not change the existing L1/L2/L3 jobs.
5. **Separate merge from activation.** Required offline CI green and PR readback permit a code merge with diagnostics disabled by default. A6 against a live site is a separate manual activation gate and must not be counted as a CI assertion or as a fixed “18 cards” invariant. The page-unit billing check remains conditional on a separately pinned implementation.

The Appendix B statement “PR-2 must not even be opened before PR-1 merges” is unnecessary. Hermes may prepare a draft collector and fake-event tests while PR-1 is under review; the final L4 integration and merge must use the merged L0 SHA.

## Exact B6 CI shape (proposal)

Add a step under L0's existing `browser` job after its `[dev,browser]` install and pinned Chromium setup:

```yaml
- name: B6 event transit, executed without skips
  run: |
    python -m pytest tests/test_event_transit.py -v --junit-xml=event.xml
    python tools/check_diagnostic_junit.py --junit event.xml --min-tests 4
```

Copy the packaged `check_diagnostic_junit.py` to `tools/`. Set `--min-tests` to the exact declared B6 count after the test cases are written; four is a floor for planning, not a substitute for auditing their assertions. Tests must cover no-sink baseline, first-target order, status/overflow failure, and one real loopback end-to-end case. Keep the unit-job skip out of the B6 pass count. Because pytest stops a step on failure, the checker runs only after a successful pytest process; it catches the otherwise-green all-skipped or under-collected case.

## Verification performed for this review

- Read the attached v0.4 and the pinned L0/L4 workflow files, `cdp.py`, `managed_browser.py`, and package dependency declarations. The pins match current `main` at review time.
- Confirmed in L0 code that `Page.loadEventFired` is already registered and `navigate()` already sends `Page.enable`; `CDPConnection._read_loop()` schedules coroutine handlers with `ensure_future` and `close()` cancels its reader. This is why status delivery and the close handoff need explicit tests.
- Exercised the packaged JUnit checker with passing, all-skipped, under-count and failed XML fixtures: only the passing fixture exited as a valid gate.
- This is a **design review**, not a claim that U1–U4 or the new B6/integration jobs already exist. No real Chromium or live-site diagnostic test was run in this round.

## Optional follow-up, outside v0.4.1

If Hermes later reuses a browser across multiple page scans, add an upper-owned scoped session API and test same-document navigation explicitly. That extension is not needed for the current one-render-per-browser implementation.

## Source references

- [L0 CI](https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/.github/workflows/ci.yml), [L0 CDP](https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/egressd_sidecar/cdp.py), [L0 dependencies](https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/pyproject.toml)
- [L4 CI](https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/.github/workflows/ci.yml), [L4 renderer](https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/realestate/managed_browser.py)
- [CDP Page events](https://chromedevtools.github.io/devtools-protocol/tot/Page/), [CDP Runtime events](https://chromedevtools.github.io/devtools-protocol/tot/Runtime/)
