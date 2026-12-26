# Hermes upper diagnostics v0.4: implementation and acceptance guide

Date: 2026-12-20. Status: implementation candidate for Hermes review. The source pins are L0 `d365fec540fde50e0a5ba8f617f52ff08dfc6603` and L4 `24ab59ae53c17ab4031326a075c2243996245b19`. The original request is the attached v0.4 specification; `SPEC-REQ-upper-diagnostics-v0.4.2-code-aligned.md` is the proposed final wording. Neither GitHub repository was modified while preparing this package.

## 1. Purpose and ownership

The diagnostic answers why a governed browser render produced no usable page rows. L0 still owns outbound admission, traffic shaping, proxy credentials and permit settlement. It offers an optional in-memory event transport (暫態事件轉運). L4 selects a page and selector, interprets the evidence, and stores the resulting task-owned files (上層任務產物). L1 receives no diagnostic schema or page-specific field.

The default render path does not pass `on_event`; therefore the new CDP diagnostic domains are not enabled and the original Fetch/Network admission order remains in place. Enabling diagnostics is an explicit manual operation and does not create another network path.

## 2. Event and artifact flow

```mermaid
sequenceDiagram
    participant Operator
    participant L4 as L4 render and collector
    participant L0 as L0 ManagedBrowser
    participant Site as Loopback or allowed site
    Operator->>L4: One URL, selector, private task directory
    L4->>L0: launch(on_event=offer_nowait)
    L0->>L0: Fetch and Network first; diagnostic domains before resume
    L0->>Site: Governed navigation and subresource requests
    L0-->>L4: Bounded six-method CDP envelopes
    L4->>L0: Evaluate DOM after wait/settle
    L4->>L0: close and settle permits
    L0-->>L4: diagnostic_status()
    L4->>L4: Flush sanitized and optional restricted files
```

The L0 envelope has `version`, `method`, `session_id`, `target_id`, `context_id`, `timestamp_s` and transient `params`. The six methods are `Runtime.exceptionThrown`, `Runtime.consoleAPICalled`, `Log.entryAdded`, `Page.frameNavigated`, `Page.domContentEventFired` and `Page.loadEventFired`. `Log.entryAdded` has a separate controlled-event test; a page's `console.error` is only expected to prove `Runtime.consoleAPICalled`.

`Page.loadEventFired` is a milestone (載入里程碑). A successful load does not assert that an SPA has finished hydration. L4 evaluates the DOM after the render's declared wait and settle period.

## 3. Exact file responsibilities

| Repository file | Responsibility | Relevant contract |
| --- | --- | --- |
| L0 `egressd_sidecar/cdp.py` | Optional listener registration before auto-attach; per-target diagnostic enable after Fetch/Network and before debugger resume; 8KiB whole-envelope drop; generic failure counters; reader handoff at close. | U1, A1–A4 |
| L0 `tests/test_event_transit.py` | Five B6 cases: callback and drop status, domain order and failure, no-sink order, six methods, real governed Chromium loopback. | A1–A4, B6 |
| L0 `tests/test_sidecar_browser.py` | Adds a local all-200 exception/console fixture and an optional event callback to its existing stack factory; existing E1–E10 test names remain unchanged. | B6 fixture |
| L0 `tools/check_diagnostic_junit.py` and CI | Enforces at least five executed B6 cases, zero skips, failures and errors in the browser job. | B6 evidence gate |
| L4 `realestate/render_diag.py` | Task-owned bounded collector, structural DOM summary, optional keyed fingerprint, sanitized JSONL and separate restricted raw JSONL. | U2, A5 |
| L4 `realestate/managed_browser.py` | Creates one collector scope per `render()`, forwards the callback, probes the DOM, closes the browser, reads status, then flushes evidence. | U2, A2/A4/A5 |
| L4 `scripts/diagnose_render.py` | One explicit CLI invocation for one URL and one navigation. | U3, A6 entry point |
| L4 `tests/test_render_diag.py` | Five offline cases covering default redaction, keyed DOM change, raw separation/UTF-8 bound, navigation failure, and diagnostic probe failure. | A5 and failure path |
| L4 `tests/integration/test_render_diag_browser.py` and CI | Pins merged L0, uses a real daemon/Chromium on `127.0.0.1`, checks upper artifact, L0 trace separation and settled daemon counts. | Cross-layer gate (跨層驗收) |

## 4. Bounds, privacy and failure behavior

L0 drops an entire event whose serialized envelope exceeds 8KiB and increments `dispatch_dropped`; it does not deliver an arbitrary truncated object. A callback exception increments `callback_failures`. A diagnostic domain enable failure increments `enable_failures`. These counters and `incomplete` are returned by `diagnostic_status()`. The callback must be a trusted synchronous nonblocking collector (受信、非阻塞收集器); an arbitrary blocking callback is outside this contract.

L4 accepts up to 300 events and 1MiB of encoded event data per render; extra events increment its own `dropped`. The default JSONL contains methods, target/context IDs, timestamps, controlled event levels and exception positions, plus a bounded structural DOM summary. It excludes page text, raw DOM tokens, URL values, response data and event parameters. A supplied HMAC key produces a bounded candidate-node fingerprint for comparing token values across runs without storing them in the default artifact. A fingerprint change indicates possible DOM drift (可能的 DOM 改動), not the exact changed CSS token.

The optional `raw_dir` holds CDP event parameters, DOM tokens and an HTML fragment capped at 64KiB UTF-8, with a fragment hash and truncation flag. Its directory must be private and its files use mode `0600`. It belongs to L4. `response body`, response headers and cookies are outside this implementation, as v0.4 already reserves them for a separate capability.

Navigation or user-JS failure is re-raised as a source failure after the browser has closed and a diagnostic artifact has been attempted. A failing DOM probe records `dom_probe_failed` and leaves an otherwise successful render result intact. A diagnostic artifact write failure is visible to a standalone diagnostic caller; if a navigation failure already exists, the navigation failure remains the primary exception.

## 5. Decisions relative to the original v0.4 draft

| Item | Candidate decision | Reason and required review |
| --- | --- | --- |
| Q5 | Selector hits, candidate path/attributes, token count and optional keyed fingerprint. | Attribute keys alone cannot reveal a class-value rename. Exact values require restricted raw evidence. |
| Q6 | Add `Page.loadEventFired` as event six. | It is already used for L0 navigation wait; the DOM probe remains the render-completion check. |
| Q7 | Retain `launch(on_event=...)` and one L4 collector per render. | The current renderer launches one browser/context/page per call; a per-navigation callback can miss early events. |
| Manual entry | Add `scripts/diagnose_render.py` rather than `--diag` on `live_round.py` or `live_matrix.py`. | The one-shot CLI enforces a clear single-navigation operator action and leaves batch scans untouched. `SPEC-REQ-upper-diagnostics-v0.4.2-code-aligned.md` reflects this proposal. |

## 6. Apply and test in the correct order

1. Check out L0 at `d365fec540fde50e0a5ba8f617f52ff08dfc6603`. Run `git apply --check l0-diagnostics-implementation.patch`, then `git apply l0-diagnostics-implementation.patch`. The L0 browser job must execute E1–E10, B4, B5 and all five B6 cases. A green job with B6 skipped is invalid.
2. Merge L0 only after the full L0 suite and browser evidence gates pass. Record the **merged** full SHA.
3. Check out L4 at `24ab59ae53c17ab4031326a075c2243996245b19`. Run `git apply --check l4-diagnostics-implementation.patch`, then `git apply l4-diagnostics-implementation.patch`. Replace `REPLACE_WITH_MERGED_L0_SHA` in `.github/workflows/ci.yml` with the recorded SHA. An unresolved placeholder intentionally fails the `diagnostic-browser` job.
4. Run the L4 unit, existing integration and new diagnostic-browser jobs. Confirm the new job reads the exact L0 SHA, executes its test without skip, sees the expected Runtime and Page events, obtains `selector_hits`, leaves L0 trace without the planted page secret and observes settled permits.
5. After offline CI passes, perform the A6 manual operational check against the currently allowed real URL. Count billing and permits using the deployed L0 policy. Do not assert a fixed card count or one page-unit before that billing policy is implemented and deployed.

For a manual test, set the existing `HERMES_EGRESSD_REPO` and `EGRESSD_SOCK` environment variables, then run `python scripts/diagnose_render.py --url URL --selector CSS --out PRIVATE_TASK_DIR`. The operator supplies a directory owned by that task. Do not attach raw files to a public PR; a sanitized summary is the review artifact.

## 7. Verification already performed and remaining acceptance

Both repository patches were applied to isolated copies of their pinned source files and the results compared byte for byte. The workflow YAML parses. Five L4 offline tests pass with stdlib `unittest`. Isolated L0 handler checks cover enable order, event delivery and oversized-event status. Python files compile. These checks verify the candidate's structure and core local behavior.

The full L0/L4 repository suites, real Chromium B6 test and cross-repository browser test have **not** run in this workspace. Hermes must run those CI jobs before merging. The raw mode's task identification, allowlist, access control beyond local file mode and retention enforcement also need the operator's deployment policy before production use. Keep `--raw-out` disabled until those controls are defined and verified. These are acceptance limits, not claims of completed v0.4 coverage.

No changes are proposed to L1 schema, L0 admission or billing policy, or automated scan scheduling.
