# Independent Review and Test Contribution — Hermes Page Units

**Reviewed pins:** `hermes-egressd@58a96089c35b68ab42deb927b98de659cbe1f432`, `hermes-realestate-core@b95ed0248b3554c638165e867c349a4f5b58fbb2`. The data repo is outside this review. This package adds tests only; it changes no daemon or application source and does not write to GitHub.

## Decision

Keep page-unit billing disabled in production until the three contract findings below are resolved. The owner-approved billing canon remains unchanged: one page token per ownership, same-URL revisits retain that ownership, and the hard cap re-arms on an **admitted** new document load. Every granted request continues to debit daily and, if enabled, global credit.

| ID | Confirmed evidence on the pinned code | Consequence | Precise change for Hermes to consider |
| --- | --- | --- | --- |
| R1 — bearer secret in snapshot | `test_t1_page_capability_must_not_persist_in_closed_snapshot` (xfail). `core.py:complete()` copies a successful `page_open` permit into `BucketState.closed`; that permit contains `page_capability`. `statestore.py:_bucket_snap()` serializes `closed` without filtering. The test reads the real state snapshot and finds the bearer value. | Capability is persisted even after the page is closed. This contradicts the explicit secret lifecycle rule. | Remove `page_capability` at the central closed-record append, sanitize closed records when loading an old snapshot, and filter it again at snapshot serialization. Keep the capability only in the live page book and the trusted grant reply. Re-run R1 before accepting the fix. |
| R2 — denied reload re-arms cap | `test_t3_denied_reload_must_not_rearm_hard_cap` and `test_t3_global_gate_denied_reload_must_not_rearm_cap` (both xfail). At `core.py:_try_issue()`, `reload_document()` sets `request_count=0` and emits `page_document_reload` before `precheck_child()` or the global gate check. A reload denied by either child capacity or exhausted global credit still resets the cap and claims a successful reload in the audit. | A failed document load permits more children under the old document and corrupts the audit. | Split reload into a side-effect-free owner/lease/child-slot check and a commit step. Reserve the global credit and durable request permit first; under the same governor lock, re-arm exactly once for the admitted reload and count its document request. Emit `page_document_reload` only on success. Keep crash recovery and uncertain-grant behavior consistent with the existing journal. |
| R3 — second enable gate bypassed | `test_sidecar_page_unit_false_must_never_emit_page_open` (xfail). `ManagedBrowser(page_unit=False, on_event=...)` can enable the CDP Page domain for diagnostics. Its `Page.frameNavigated` handler fills the classifier main-frame ID. `_classify_paused()` checks the bucket policy but never checks `self.page_unit`; a subsequent Document request receives `page_open`. The isolated probe observes exactly `AssertionError: page_open`. | A diagnostics-enabled sidecar can start page billing after a YAML change even when its explicit page-unit flag remains off. | At the start of `_classify_paused()`, return the ordinary per-request path when `self.page_unit` is false. Keep diagnostics and main-frame events working independently. Re-run R3 with the browser extra absent. |

The L4 wrapper at the pinned head checks `diagnostic_status()["page_degraded"]` after close and reports an incomplete render. It does not pass `page_unit=True` at its launch call; that is consistent with the declared production-disabled state. Explicit L4 activation must be reviewed together with the L0 policy change.

### Brief/API corrections

The uploaded brief is useful for billing intent, but its §4.2 and §4.4 examples are not the exact public signatures at `58a9608`:

- `acquire` accepts `bucket`, `op`, `timeout_s` (or `timeout` on the RPC alias), `host`, `phase`, and page fields. It does not accept `url`, `mode`, or `page_mode` as its core RPC fields.
- Even `page_open` requires `page_id`, `context_id`, and `top_target_id`; it must omit `page_capability`. Reload and child phases require all four page fields.
- The UDS client is `egressd_sidecar/governor.py::UnixGovernor`; the classifier API is `attach(session_id, target_id, kind, context_id, ...)` and `classify(session_id, event, bucket=..., page_enabled=...)`.

The supplied tests deliberately target the source signatures, so they can be applied without guessing from the brief.

## Test files and coverage

| File | Coverage | Dependency/placement |
| --- | --- | --- |
| `tests/test_external_pageunit_review.py` | T1 owner/capability matrix and seeded forgery attempts; T2 two crash positions and replay; T3 400-step seeded oracle plus an eight-thread reload burst; T4 waiter timeout/lease expiry; T5 request-mode regression; T6 200 canonical URL variants. R1 and both R2 denial paths are isolated xfails. | Unit job: pytest + project dependencies only. No network or browser. |
| `tests/test_external_pageunit_sidecar_gate.py` | R3 synthetic target attachment and Page event with `page_unit=False`; WebSocket import is stubbed inside a child interpreter. | Unit job; no `[browser]` dependency or socket. One xfail. |
| `tests/test_external_pageunit_rpc.py` | Three real JSONL/UDS tests: reload accounting, invalid fields, and daemon crash/replay. | Linux/WSL unit job with AF_UNIX permitted. No external HTTP host or browser. |

All xfails use `strict=False` as requested in the review brief. An unexpected pass (`XPASS`) is a signal to inspect the implementation, then remove the marker when the behavior is verified. The test suite never repairs daemon semantics itself.

## Reproduce on the exact pin

```bash
git clone https://github.com/edwei-2021/hermes-egressd.git
cd hermes-egressd
git checkout --detach 58a96089c35b68ab42deb927b98de659cbe1f432
git apply --check /path/to/EXTERNAL-TESTS-58a9608.patch
git apply /path/to/EXTERNAL-TESTS-58a9608.patch
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest tests/test_external_pageunit_review.py tests/test_external_pageunit_sidecar_gate.py -q -rx
.venv/bin/python -m pytest tests/test_external_pageunit_rpc.py -q
.venv/bin/python -m pytest tests -q
```

The local pinned-code copy ran 8 added tests successfully and reported 4 expected failures. The existing `test_pageunit_reload.py` and `test_pageunit_integration.py` also passed in the selected run: **25 passed, 4 xfailed** together. The three UDS tests were collected and compiled, but could not execute here: the authoring sandbox refuses creation of an AF_UNIX socket with `PermissionError: Operation not permitted`. Neither the entire 316-test suite nor the three new UDS tests is claimed green from this environment. Hermes should report separate 3.11, 3.13, and browser job results after applying the test-only patch.

The three xfails involving L0 state are directly reproducible without Chromium. R3 uses a synthetic CDP event and proves the control-flow gap; a real Chromium probe after the fix is still needed for target/event ordering. IDNA inputs are exercised without asserting that Unicode and punycode hosts are equal: the current canonical-URL contract has not defined that equivalence. This is a specification clarification, not a fourth confirmed defect.
