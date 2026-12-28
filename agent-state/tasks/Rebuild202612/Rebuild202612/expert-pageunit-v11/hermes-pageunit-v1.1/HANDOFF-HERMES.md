# Hermes handoff: L0 page-unit billing implementation

This package contains a **reviewable patch candidate**. The recipient decides whether to adopt it. No GitHub repository has been changed by the author.

## Pins and files

| Repository | Code baseline | Patch |
| --- | --- | --- |
| `edwei-2021/hermes-egressd` | `04ffbb0b7df8f1d0642691f04b4e66b7750e16d4`; identical code at main `add520ae94063d7c37bd5468b9a71e2134e80361` | `L0-PAGE-UNIT-v1.1.patch` |
| `edwei-2021/hermes-realestate-core` | `2b84314fc461ada93c5c72eec9a11c769beca975` | `L4-PAGE-DEGRADED.patch` |

`PAGE-UNIT-BILLING-IMPLEMENTATION.md` is the contract, reasons, migration plan and test matrix. `source/` contains the full edited modules for inspection. `tests/` contains the standalone copies of the three added test modules; the patches also add them at the correct repository paths. Apply patches rather than copying `source/` over a newer head.

## Apply in fresh local checkouts

```bash
cd hermes-egressd
git checkout --detach 04ffbb0b7df8f1d0642691f04b4e66b7750e16d4
git apply --check /path/to/L0-PAGE-UNIT-v1.1.patch
git apply /path/to/L0-PAGE-UNIT-v1.1.patch
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,browser]'
.venv/bin/python -m playwright install chromium
.venv/bin/python -m unittest discover -s tests -p 'test_pageunit_integration.py' -v
.venv/bin/python -m pytest tests/test_pageunit_uds.py tests/test_scheduler_gate.py -q
.venv/bin/python -m pytest tests -q
```

For the small L4 companion patch:

```bash
cd hermes-realestate-core
git checkout --detach 2b84314fc461ada93c5c72eec9a11c769beca975
git apply --check /path/to/L4-PAGE-DEGRADED.patch
git apply /path/to/L4-PAGE-DEGRADED.patch
python3 -m pytest tests/test_pageunit_degraded.py -q
```

On a later head, rebase the patch deliberately and rerun the same tests. The L0 policy mode defaults to `request`; enabling `page` requires the explicit four limits in the design document. Drain live page sessions before switching an active bucket's mode or changing its page limits.

## Measured in the authoring environment

- Fresh pinned-code copy: `git apply --check`, `git apply`, and 11 integration/oracle tests passed.
- Existing legacy scheduler tests: 12 passed.
- L4 companion patch: `git apply --check` and its synthetic failure-propagation test passed.
- Full `pytest tests -q`, real UDS dispatch and Chromium tests **could not pass in this sandbox**: creating an AF_UNIX socket raises `PermissionError: Operation not permitted` before the daemon can start. This is an environment limitation, not a green acceptance result. Hermes should require green UDS and Chromium CI before adoption.

The new UDS test is intentionally included even though this sandbox cannot execute it. A real browser check must also observe CDP target/frame coverage on the pinned Chromium build, including first navigation, popup, redirect, delayed child, repeated same URL, 429 and target close. If any of these fail, keep the bucket in `unit: request` until fixed.
