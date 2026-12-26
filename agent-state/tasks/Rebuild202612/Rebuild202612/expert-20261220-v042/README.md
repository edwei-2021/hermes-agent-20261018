# Hermes v0.4 diagnostic implementation candidate

This package targets L0 `hermes-egressd@d365fec540fde50e0a5ba8f617f52ff08dfc6603` and L4 `hermes-realestate-core@24ab59ae53c17ab4031326a075c2243996245b19`. It was prepared in isolated scratch; neither repository was changed.

## Apply in order

1. In an L0 checkout at the stated pin: `git apply --check /path/to/l0-diagnostics-implementation.patch`, then `git apply /path/to/l0-diagnostics-implementation.patch`. Run the L0 browser job and full suite. Merge only when B6's five cases, E1–E10, B4 and B5 actually execute and pass.
2. Put the merged L0 commit SHA into `L0_DIAG_PIN` in L4's CI workflow. In an L4 checkout at the stated pin: `git apply --check /path/to/l4-diagnostics-implementation.patch`, then `git apply /path/to/l4-diagnostics-implementation.patch`. Run the full L4 suite and its new `diagnostic-browser` job. An unresolved `REPLACE_WITH_MERGED_L0_SHA` deliberately keeps that job red.
3. Only after the separate offline gates pass, manually run `python scripts/diagnose_render.py --url URL --selector CSS --out PRIVATE_TASK_DIR`. This is a single navigation entry point; it does not turn on diagnostics in scheduled scans. Use `--raw-out SEPARATE_PRIVATE_DIR` only when raw upper evidence is explicitly authorized.

The `l0/` and `l4/` directories carry complete edited modules and test/workflow files for direct copying or inspection. The two patches are the exact deltas from the pinned files. The L4 standalone CLI replaces v0.4's proposed `--diag` switch in the batch scripts to preserve the one-navigation manual contract.

## Implemented contracts

- L0: six optional CDP methods, listener-before-auto-attach, post-Fetch diagnostic domain enable, 8KiB entire-event drop, synchronous caller-owned callback, generic incomplete counters, reader handoff on close. No diagnostic sink leaves the original enable order intact.
- L4: one collector per render/context, 300-event/1MiB buffer, structural DOM summary, optional keyed fingerprints, optional separate raw evidence with a bounded UTF-8 HTML fragment, mode-0600 files, post-close flush, exception-path artifact, no default persistence of page values. L1 schema and admission/permit policy are untouched.
- CI: five B6 cases including a real loopback Chromium path, plus a pinned L0-to-L4 loopback integration job and non-skip JUnit gates. `console.error` is tested as Runtime; a controlled event tests Log separately.

## Verification and limits

The patches were applied to isolated copies of the pinned files and compared byte-for-byte with the included modules; workflow YAML parses. Five L4 offline tests passed with stdlib unittest. The L0 event/order/overflow handlers passed an isolated stub check. Python syntax compilation passed. A full repository suite and real Chromium CI could not be run in this workspace, so the CI jobs remain acceptance gates, not claimed results. The browser job may reveal CDP timing differences that require adjustments before adoption.

Raw HTML, CDP event parameters and DOM tokens are task-owned restricted evidence; the optional raw path needs the deployment's retention and access policy. This candidate does not implement response-body, response-header or cookie capture, which v0.4 explicitly leaves for a separate change. It does not add any real-site call to CI.
