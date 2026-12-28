# Hermes review handoff (frozen pins)

Read `REVIEW.md` first. The two patches target separate repositories and contain the tests. The `modules/` and `tests/` directories duplicate the final files for maintainers who prefer complete module replacements; use either patch application or manual file copy, not both.

## Apply to L4

At `edwei-2021/hermes-realestate-core` commit `2f940dda4ce1a6ae53352d3530c5004090e06218`:

```bash
git apply --check /path/to/handoff/l4-source-shape.patch
git apply /path/to/handoff/l4-source-shape.patch
PYTHONPATH=/path/to/hermes-datacore:/path/to/hermes-opscore HERMES_DATACORE_SYNC=OFF python -m pytest tests -q
```

Verify L1/L2 module pins in the deployment context before using the suite result. This handoff ran with the locally pinned L1/L2 trees from the preceding review.

## Apply to L0

At `edwei-2021/hermes-egressd` commit `fcc29a2f12457e883cd6d94ce920565f7e773cff`:

```bash
git apply --check /path/to/handoff/l0-close-race.patch
git apply /path/to/handoff/l0-close-race.patch
python -m pytest tests/test_close_race.py -q
python -m pytest tests -q
```

Run the configured Chromium/loopback E1–E10 CI job and E9 close test before merge. The local review environment ran only the new offline close-race test for L0.

## Bundle contents

- `REVIEW.md`: Q1–Q5 decisions, evidence, acceptance gates, and separate optional ideas.
- `l4-source-shape.patch`: source shape, L4 browser cleanup, M08 assertion, and new tests.
- `l0-close-race.patch`: ledger/CDP shutdown and controlled-order test.
- `modules/`: complete final versions of the five changed source modules.
- `tests/`: complete final versions of the three new test files.
