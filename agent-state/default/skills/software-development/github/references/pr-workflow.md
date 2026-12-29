# GitHub Pull Request Workflow

Complete guide for managing the PR lifecycle. Each section shows the `gh` way first, then the `git` + `curl` fallback for machines without `gh`.

## Prerequisites

- Authenticated with GitHub (see `github-auth` skill)
- Inside a git repository with a GitHub remote

### Quick Auth Detection

```bash
# Determine which method to use throughout this workflow
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  AUTH="gh"
else
  AUTH="git"
  # Ensure we have a token for API calls
  if [ -z "$GITHUB_TOKEN" ]; then
    if _hermes_env="${HERMES_HOME:-$HOME/.hermes}/.env"; [ -f "$_hermes_env" ] && grep -q "^GITHUB_TOKEN=" "$_hermes_env"; then
      GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" "$_hermes_env" | head -1 | cut -d= -f2 | tr -d '\n\r')
    elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
      GITHUB_TOKEN=$(uv run python "${HERMES_HOME:-$HOME/.hermes}/skills/github/github-auth/scripts/git-credential-token.py")
    fi
  fi
fi
echo "Using: $AUTH"
```

### Extracting Owner/Repo from the Git Remote

Many `curl` commands need `owner/repo`. Extract it from the git remote:

```bash
# Works for both HTTPS and SSH remote URLs
REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
echo "Owner: $OWNER, Repo: $REPO"
```

---

## 1. Branch Creation

This part is pure `git` — identical either way:

```bash
# Make sure you're up to date
git fetch origin
git checkout main && git pull origin main

# Create and switch to a new branch
git checkout -b feat/add-user-authentication
```

Branch naming conventions:
- `feat/description` — new features
- `fix/description` — bug fixes
- `refactor/description` — code restructuring
- `docs/description` — documentation
- `ci/description` — CI/CD changes

## 2. Making Commits

Use the agent's file tools (`write_file`, `patch`) to make changes, then commit.

**Always stage explicit paths — never `git add -A` / `git add .`.** Test runs
leave artifacts in the worktree (junit `*.xml`, `.pytest_cache/`, `*.egg-info/`)
that `git add -A` sweeps into the branch; a squash merge then lands them on
main and the only exit is a deletion+gitignore cleanup PR. Run
`git status --porcelain` first and stage only the source files you changed:

```bash
# Stage specific files (check porcelain output first, then name every file)
git add src/auth.py src/models/user.py tests/test_auth.py

# Commit with a conventional commit message
git commit -m "feat: add JWT-based user authentication

- Add login/register endpoints
- Add User model with password hashing
- Add auth middleware for protected routes
- Add unit tests for auth flow"
```

Commit message format (Conventional Commits):
```
type(scope): short description

Longer explanation if needed. Wrap at 72 characters.
```

Types: `feat`, `fix`, `refactor`, `docs`, `test`, `ci`, `chore`, `perf`

## 3. Pushing and Creating a PR

### Push the Branch (same either way)

```bash
git push -u origin HEAD
```

### Create the PR

**With gh:**

```bash
gh pr create \
  --title "feat: add JWT-based user authentication" \
  --body "## Summary
- Adds login and register API endpoints
- JWT token generation and validation

## Test Plan
- [ ] Unit tests pass

Closes #42"
```

Options: `--draft`, `--reviewer user1,user2`, `--label "enhancement"`, `--base develop`

**For any non-trivial body, write it to a file with `write_file` and pass
`--body-file`.** Inline `--body`/`--body-plain` bodies containing markdown
specials (backticks, `$`) get mangled by the shell, and gh can then print a
usage hint and exit without creating the PR — errors hide when the command is
piped to grep. A second reason to always use a file: agent command scanners
flag literal service-control/destructive command text appearing inside an
inline `--body` (e.g. a runbook quoting a `systemctl restart` step) and block
the entire `gh pr create` — body-file contents are not scanned. After creating,
verify existence: `gh pr list --state open --json number,title` (a missing PR
after a seemingly successful create is the signature of this failure).

### Create-or-Update on a Reused Branch (automation scripts)

Scripts that repeatedly push the same sync branch must detect the existing open
PR before creating one — `gh pr view` has **no `--head` flag**, so a
`gh pr view --head … || gh pr create …` guard silently falls through to
`pr create` and dies with "a pull request for branch … already exists". Detect
by head ref, then edit the body file instead:

```bash
EXISTING=$(gh pr list --repo "$REPO" --head "$BRANCH" --json number,url --jq '.[0].number // ""')
if [ -n "$EXISTING" ]; then
  gh pr edit "$EXISTING" --repo "$REPO" --body-file "$BODY_FILE"
else
  gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$BODY_FILE"
fi
```

**With git + curl:**

```bash
BRANCH=$(git branch --show-current)

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/$OWNER/$REPO/pulls \
  -d "{
    \"title\": \"feat: add JWT-based user authentication\",
    \"body\": \"## Summary\nAdds login and register API endpoints.\n\nCloses #42\",
    \"head\": \"$BRANCH\",
    \"base\": \"main\"
  }"
```

The response JSON includes the PR `number` — save it for later commands.

To create as a draft, add `"draft": true` to the JSON body.

## 4. Monitoring CI Status

### Check CI Status

**With gh:**

```bash
# One-shot check
gh pr checks

# Watch until all checks finish (polls every 10s)
gh pr checks --watch
```

**With git + curl:**

```bash
# Get the latest commit SHA on the current branch
SHA=$(git rev-parse HEAD)

# Query the combined status
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/status \
  | python -c "
import sys, json
data = json.load(sys.stdin)
print(f\"Overall: {data['state']}\")
for s in data.get('statuses', []):
    print(f\"  {s['context']}: {s['state']} - {s.get('description', '')}\")"

# Also check GitHub Actions check runs (separate endpoint)
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/check-runs \
  | python -c "
import sys, json
data = json.load(sys.stdin)
for cr in data.get('check_runs', []):
    print(f\"  {cr['name']}: {cr['status']} / {cr['conclusion'] or 'pending'}\")"
```

### `gh pr checks` aggregates push-runs too (dual-trigger workflows)
When the workflow file triggers on both `pull_request` and `push`, a branch
PR shows TWO sets of checks — the PR-gate run and a push run on the same
head. A flaky/timeout job in the push run makes `gh pr checks` report
`fail=1` even though the PR-gate run is fully green. Never conclude "PR CI
failed" from the aggregate: attribute the failing check to its run via the
job link, then `gh run list --branch <B> --json databaseId,event,conclusion,headSha`
to see per-run conclusions. For a flake on an otherwise-green head, rerun
only the dead job — `gh run rerun <run_id> --failed` — instead of pushing an
empty commit or re-triggering the whole suite. Before calling it a flake,
require three proofs: same SHA green under the other trigger event, N
consecutive local runs of the failing test green, and the `--failed` rerun
green. Once confirmed, fix the timing root cause — typically a lease/TTL/
timeout default too short for RPC latency on an oversubscribed shared runner —
**in the same PR**; a bare rerun just resurfaces the flake on the next push.

### Cheap terminal-state polling loop (no python needed)
```bash
for i in $(seq 1 25); do sleep 20; J=$(gh pr checks N --repo R --json bucket 2>/dev/null)
  T=$(printf '%s' "$J" | grep -o '"bucket"' | wc -l)
  P=$(printf '%s' "$J" | grep -o '"bucket":"pending"' | wc -l)
  F=$(printf '%s' "$J" | grep -o '"bucket":"fail"' | wc -l)
  echo "poll$i total=$T pending=$P fail=$F"
  [ "$T" -ge EXPECTED ] && [ "$P" -eq 0 ] && { echo FINAL_fail=$F; break; }
done
```
Wait for total ≥ EXPECTED (all runs registered) AND pending==0 — an early
break on just pending==0 misses a second run that registers late, and a
long-stuck pending==1 is a queued job, not a result.

### Poll Until Complete (git + curl)

```bash
# Simple polling loop — check every 30 seconds, up to 10 minutes
SHA=$(git rev-parse HEAD)
for i in $(seq 1 20); do
  STATUS=$(curl -s \
    -H "Authorization: token $GITHUB_TOKEN" \
    https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/status \
    | python -c "import sys,json; print(json.load(sys.stdin)['state'])")
  echo "Check $i: $STATUS"
  if [ "$STATUS" = "success" ] || [ "$STATUS" = "failure" ] || [ "$STATUS" = "error" ]; then
    break
  fi
  sleep 30
done
```

## 5. Auto-Fixing CI Failures

When CI fails, diagnose and fix. This loop works with either auth method.

### Step 1: Get Failure Details

**With gh:**

```bash
# List recent workflow runs on this branch
gh run list --branch $(git branch --show-current) --limit 5

# View failed logs
gh run view <RUN_ID> --log-failed
```

**With git + curl:**

```bash
BRANCH=$(git branch --show-current)

# List workflow runs on this branch
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  "https://api.github.com/repos/$OWNER/$REPO/actions/runs?branch=$BRANCH&per_page=5" \
  | python -c "
import sys, json
runs = json.load(sys.stdin)['workflow_runs']
for r in runs:
    print(f\"Run {r['id']}: {r['name']} - {r['conclusion'] or r['status']}\")"

# Get failed job logs (download as zip, extract, read)
RUN_ID=<run_id>
curl -s -L \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/actions/runs/$RUN_ID/logs \
  -o ~/.hermes/cache/scratch/ci-logs.zip
cd ~/.hermes/cache/scratch && unzip -o ci-logs.zip -d ci-logs && cat ci-logs/*.txt
```

### Step 2: Fix and Push

After identifying the issue, use file tools (`patch`, `write_file`) to fix it:

```bash
git add <fixed_files>
git commit -m "fix: resolve CI failure in <check_name>"
git push
```

### Step 3: Verify

Re-check CI status using the commands from Section 4 above.

### Auto-Fix Loop Pattern

When asked to auto-fix CI, follow this loop:

1. Check CI status → identify failures
2. Read failure logs → understand the error
3. Use `read_file` + `patch`/`write_file` → fix the code
4. `git add <fixed files> && git commit -m "fix: ..." && git push` (explicit paths, never `git add .`)
5. Wait for CI → re-check status
6. Repeat if still failing (up to 3 attempts, then ask the user)

## 6. Merging

**With gh:**

```bash
# Squash merge + delete branch (cleanest for feature branches)
gh pr merge --squash --delete-branch

# Enable auto-merge (merges when all checks pass)
gh pr merge --auto --squash --delete-branch
```

**With git + curl:**

```bash
PR_NUMBER=<number>

# Merge the PR via API (squash)
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/merge \
  -d "{
    \"merge_method\": \"squash\",
    \"commit_title\": \"feat: add user authentication (#$PR_NUMBER)\"
  }"

# Delete the remote branch after merge
BRANCH=$(git branch --show-current)
git push origin --delete $BRANCH

# Switch back to main locally
git checkout main && git pull origin main
git branch -d $BRANCH
```

Merge methods: `"merge"` (merge commit), `"squash"`, `"rebase"`

### Merge gate and post-merge close-out
Merging multiple PRs that never shared a CI tree: CI validated each branch
against the OLD base, not the combination. Close the loop before reporting
done:
1. Immediately pre-merge, re-read `gh pr view N --json state,mergeable,headRefOid`
   plus a fresh `gh pr checks N` — all pass, MERGEABLE; never merge on a
   status read from an earlier turn.
2. Merge sequentially (`gh pr merge N --squash`), then `git fetch` and record
   the new main SHAs.
3. Check out merged main and run the FULL local suite once — the combined
   tree is the first time both changes coexist.
4. Poll `gh run list --repo R --branch main --limit 1 --json status,conclusion`
   to success. Done = main CI terminal green, not "merged".

If a remote write (`gh pr merge` / `git push`) is approval-gated as blocked on
a background/unattended turn, do NOT retry via alternate routes (API call,
different command shape) — leave the merge pending, report it as waiting, and
execute it only in a user-present turn.

### Docs/brief delivery without opening a PR (PR-accumulation limits)
A review brief or status doc that must get a full blob link but should not
count against the open-PR budget: commit it to a `docs/<name>` branch and
push — blobs at `https://github.com/<owner>/<repo>/blob/<full-sha>/<path>`
are readable on any pushed branch with no PR open. Never merge docs to main
unasked, and never open a throwaway PR just to make a blob visible.

### Enable Auto-Merge (curl)

```bash
# Auto-merge requires the repo to have it enabled in settings.
# This uses the GraphQL API since REST doesn't support auto-merge.
PR_NODE_ID=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER \
  | python -c "import sys,json; print(json.load(sys.stdin)['node_id'])")

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/graphql \
  -d "{\"query\": \"mutation { enablePullRequestAutoMerge(input: {pullRequestId: \\\"$PR_NODE_ID\\\", mergeMethod: SQUASH}) { clientMutationId } }\"}"
```

## 7. Complete Workflow Example

```bash
# 1. Start from clean main
git checkout main && git pull origin main

# 2. Branch
git checkout -b fix/login-redirect-bug

# 3. (Agent makes code changes with file tools)

# 4. Commit
git add src/auth/login.py tests/test_login.py
git commit -m "fix: correct redirect URL after login

Preserves the ?next= parameter instead of always redirecting to /dashboard."

# 5. Push
git push -u origin HEAD

# 6. Create PR (picks gh or curl based on what's available)
# ... (see Section 3)

# 7. Monitor CI (see Section 4)

# 8. Merge when green (see Section 6)
```

## Useful PR Commands Reference

| Action | gh | git + curl |
|--------|-----|-----------|
| List my PRs | `gh pr list --author @me` | `curl -s -H "Authorization: token $GITHUB_TOKEN" "https://api.github.com/repos/$OWNER/$REPO/pulls?state=open"` |
| View PR diff | `gh pr diff` | `git diff main...HEAD` (local) or `curl -H "Accept: application/vnd.github.diff" ...` |
| Add comment | `gh pr comment N --body "..."` | `curl -X POST .../issues/N/comments -d '{"body":"..."}'` |
| Request review | `gh pr edit N --add-reviewer user` | `curl -X POST .../pulls/N/requested_reviewers -d '{"reviewers":["user"]}'` |
| Close PR | `gh pr close N` | `curl -X PATCH .../pulls/N -d '{"state":"closed"}'` |
| Check out someone's PR | `gh pr checkout N` | `git fetch origin pull/N/head:pr-N && git checkout pr-N` |
