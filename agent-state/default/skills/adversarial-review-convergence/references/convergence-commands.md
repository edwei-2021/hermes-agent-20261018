# Copy-paste command sequences for review rounds

Repo venv + pinned deps + offline, run from repo root (adjust paths):
```
export PYTHONPATH="$PWD:$PWD/../<lower-layer-repos>" ; export <OFFLINE_FLAG>=OFF
.venv/bin/python -m pytest tests -q --tb=line
```

## Extract + integrity (mode A step 1)
```python
import zipfile, hashlib, pathlib
z = zipfile.ZipFile(pkg)
z.extractall(out)
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert sha(f"{out}/<patch>.patch") == sha(inline_doc_path)
```
`git status --porcelain` empty before touching anything; if HEAD ≠ targeted pin, use the worktree recipe below instead of assuming the pin is reachable as a checkout ancestor. (`zipfile` only — don't assume an `unzip` binary.)

## Running at the reviewer's pin without touching the working checkout
```
git -C <repo> worktree add $SCRATCH/<layer> <pin-sha>          # detached, clean
 cd $SCRATCH/<layer> && PYTHONPATH="$PWD:$PWD/../<L1>:$PWD/../<L0>:$PWD/../<ops>" \
   <main-checkout>/.venv/bin/python -m pytest tests -q --tb=line
# cwd wins over the main checkout's editable install, but PROVE it:
<venvpy> -c "import <pkg>.<mod> as m; print(m.__file__)"        # must print a $SCRATCH path
# squash-merge check — is the pin code-identical to main?
git diff --stat <pin>..<head> | tail -1                          # docs-only => patch applies to both
```
Leave the applied+green worktree in scratch as staging while Ed's PR gate is open; `git worktree remove` only after landing.

## Verbatim reproduction + apply
```
.venv/bin/python -m pytest <extracted probe files> -q --tb=line   # expect the claimed failures
git apply --check <patch> && git apply <patch> && git status --porcelain
```

## Red-first self-audit (mode B step 3)
```
git stash push -q -- <fix files> && .venv/bin/python -m pytest <own probes> -q --tb=line   # expect red
git stash pop -q && .venv/bin/python -m pytest <own probes> -q                              # green
```
Stash only the fix files when probes live outside the repo. Label probes RED@head (proved red pre-fix) vs PIN (pre-existing green nailed as regression).

## Archive reviewer evidence verbatim
```python
import pathlib
hdr = '"""External reviewer probes <round> @ <head> - archived VERBATIM (H, <date>).\nSource: <package>. Do not edit; fixes adapt the product."""\n'
orig = pathlib.Path(src).read_text()
assert "xfail" not in orig and "skip" not in orig
pathlib.Path("tests/integration/" + dest).write_text(hdr + orig)
```

## CI terminal-state verification
```
~/.local/bin/gh run list --branch <br> --limit 2 --json databaseId,status,conclusion,headSha \
  --jq '.[] | "\(.databaseId) \(.status) \(.conclusion) \(.headSha[:7])"'
```
(`headSha` is a valid `gh run list` field but NOT a `gh pr list` field — for PRs use `headRefOid`; an unknown-field error kills the whole query.)
```
# after completed success:
~/.local/bin/gh run view <id> --log | grep -oE "[0-9]+ tests collected|[0-9]+ passed|[0-9]+ failed|[0-9]+ error" | sort | uniq -c
```
Counted lines must match expected suite sizes; any failed/error nonzero → not converged.

## PR round-closure
```
~/.local/bin/gh pr edit <n> --title "..."
~/.local/bin/gh pr comment <n> --body "$(cat body.md)"   # shlex.quote when built from python
```

## Multi-path pytest with scratch probes (avoid 'no tests ran')
```
.venv/bin/python -m pytest $HOME/.hermes/cache/scratch/r1/test_x.py tests -q   # $HOME unquoted, absolute
```
Never pass `~` or `~/...` inside quoted args.

## CI job placement for a new/reviewer test (avoid dead gates)
The local venv installs everything; CI jobs install per-job extras — map the boundary before landing any new test:
```
grep -rn "importorskip\|skipif" tests/*.py                      # repo convention
grep -n "pip install\|-m pytest" .github/workflows/*.yml        # which job installs what, which files it runs
```
If the test imports a module needing an extra the unit job lacks: put `pytest.importorskip("<extra>", reason=...)` above that import (unit job skips) AND append an explicit `python -m pytest tests/test_<new>.py -v` step to the job that installs the extra (mirror existing named-file steps). Skip without a run step ⇒ zero jobs execute it.
Proof it ran (green job alone doesn't show which steps ran):
```
~/.local/bin/gh run view <id> --log | grep "<step name>\|test_<new>" | head -4
```

## Patch-section extraction + red-on-pristine (mode A/D)
Inline-delivered patches may lack `diff --git` headers — key extraction on `+++ `/`--- `, and NEVER trust an apply/reverse of an unverified extraction (empty input ⇒ rc 0, silent no-op):
```python
def extract_new_file(patch_text, name):      # name = repo-relative path
    body, st = [], 0
    for l in patch_text.splitlines(True):
        if l.startswith("+++ b/" + name): st = 2; continue
        if st == 2:
            if l.startswith("@@"): continue
            if l.startswith("+"): body.append(l[1:])
            elif l.startswith(("--- ", "diff --git")): break
    assert body, "empty extraction — check header style"   # gate the silent rc-0 trap
    return "".join(body)
```
Prove the claimed red-on-pristine by ADDING the reviewer's new test to a pristine copy, not by partially reverse-applying an already-applied patch:
```
cp -a <repo>/. $SCRATCH/<repo>-red-check      # pristine pin
# write the extracted test into $SCRATCH/<repo>-red-check/tests/, then:
cd $SCRATCH/<repo>-red-check && <main-checkout>/.venv/bin/python -m pytest tests/test_<new>.py -q
# expect the reviewer's claimed failure; then apply the full patch in a separate copy for green + full suite
```
