# Backing up and restoring a whole Hermes instance

For hardware upgrades / OS reinstalls: what to pack, how to snapshot live DBs, and how local source patches survive the reinstall.

## Two-package split
- **full package** — settings & work: `config.yaml`, `.env`, `auth.json`, `SOUL.md`, `memories/`, `skills/`, `scripts/`, `data/`, `cron/jobs.json`, systemd user services/timers (`~/.config/systemd/user/hermes-*`), and the user's task/deliverable dirs.
- **identity package** — continuity of the agent itself: `state.db` (canonical session store — session_search reads this), `sessions/`, `hooks/`, `gateway/`, `kanban.db`, cron `executions.db`/`deliveries.db`, `install_id`, plus `version-info.txt`.

## Procedure
1. **Never copy a live SQLite DB** (the gateway holds write locks; a plain cp can capture an inconsistent WAL state). Consistent snapshot via the sqlite backup API:
   ```python
   src = sqlite3.connect(f"{HOME}/.hermes/state.db")
   dst = sqlite3.connect(dest_path); src.backup(dst); dst.close(); src.close()
   ```
2. Zip with Python `zipfile` (the `zip` binary is absent on stock WSL). Write a sidecar `.sha256`.
3. `version-info.txt`: `hermes --version` output + `git -C <repo> rev-parse HEAD`. On the new machine: install.sh, then `git checkout <commit>` — identical behavior, no surprise drift from “latest”.
4. `restore.sh` design: idempotent — every copy is `cp -n` (never clobbers existing files, safe to re-run); auto-detect either package root; **stop `hermes-gateway` before restoring `state.db`, restart after**; end with a verification block (`hermes doctor`, `hermes cron list`, skills/paths spot-check).
5. Verify the archive before declaring done: `zipfile.testzip()`, assert presence of each critical path (`.env`, `cron/jobs.json`, `state.db`, a systemd unit, deliverable dirs), `sha256sum -c`.
6. **Ship the zip off-machine** before any hardware work — it necessarily contains `.env`/`auth.json` (secrets), and two on-disk copies (home disk + second internal disk) both die in a full reformat. Remind the user explicitly.

## Reinstall order
WSL+python3 → install.sh → `git checkout` pinned commit → **apply local patches (below)** → `restore.sh full.zip` → `restore.sh identity.zip` → doctor / cron list / messaging round-trip test → start model services.

## Local source patches must travel as a diff
When an upstream constant is hardcoded and you make it env-driven (e.g. scratch retention: patch `SCRATCH_MAX_IDLE_HOURS` in `hermes_constants.py` to `float(os.environ.get(...))`):
- **Setting the value in `~/.hermes/.env` does NOT work for the gateway.** `hermes_constants` is imported before `load_hermes_dotenv()` runs in the CLI entrypoint, so the constant freezes at its default before `.env` is parsed. Inject the env var where the process is launched instead — systemd user drop-in:
  ```
  mkdir -p ~/.config/systemd/user/hermes-gateway.service.d
  printf '[Service]\nEnvironment=SCRATCH_MAX_IDLE_HOURS=72\n' > ~/.config/systemd/user/hermes-gateway.service.d/scratch-72h.conf
  systemctl --user daemon-reload   # applies on the next gateway restart
  ```
  Verify after restart: `systemctl --user show hermes-gateway -p Environment | grep SCRATCH`. Keep the `.env` line too for non-systemd (CLI) launches.
- Export the patch: `git diff > local-patch-<topic>.diff`, store next to the backups, and note a re-apply step in the restore manual. A fresh install/checkout silently reverts the code; the env value then does nothing (and vice versa — ship both together).
- Env changes need a gateway restart; restarting the gateway is blocked from inside a gateway-managed session — run `hermes gateway restart` from the user's own terminal.

## Running `hermes update` / self-maintenance without dying mid-update

### Pre-upgrade: map release-note breaking changes onto YOUR integrations
Before checking out any new tag/running update, read the release notes' breaking-changes section and grep your live setup for each category — a generic changelog skim misses what only your wiring trips over:
- **Webhook/auth schemes** (e.g. v1.0.0 raised `X-Webhook-Signature` to V2+Timestamp and rejects V2-less requests even on loopback) — any custom tunnel/adapter POSTing to the gateway must be checked against the new header requirement BEFORE upgrade or it silently 401s on day one.
- **Messaging delivery behavior changes** (e.g. TG replies longer than N messages become a single .md file attachment) — check before bulk-report deliveries to group chats change shape; confirm acceptability with the user, don't discover it post-upgrade.
- **Unattended-turn capability restrictions** (e.g. cron/webhook-initiated turns cannot merge PRs or push to protected branches) — any automation that merges/approves must run in an attended chat; audit cron prompts that scripted `gh pr merge`.
- **Upstream settings that supersede local patches** — for each local diff, check whether the release added a proper config knob; carry forward only patches still needed, and re-apply + re-verify markers after checkout.
- Order of operations: breaking-change mapping → full state backup + remote rollback point (see hermes-state-backup) → checkout/`hermes update` → patch re-apply → idle-aware restart → smoke test of every platform/tunnel/cron delivery touched by a flagged change.

- Reporting protocol for maintenance runs (user's standing ask): before starting, send a step table — each step's action, rough ETA, and the exact completion message the user will receive; fire-and-forget chains must end with a scripted `hermes send` reporting ✅/❌ so the user never has to poll.
- **Never run a long update as a tool-tracked background process** — the process tracker SIGTERMs it when the agent turn closes (`termination_source: agent_close`). Wrap the whole maintenance chain in a script and launch it detached:
  ```bash
  systemd-run --user --no-block --collect --unit=hermes-do-update --working-directory=<repo> bash ~/.hermes/scripts/do_update.sh
  ```
- systemd user units get a minimal PATH **without `~/.local/bin`** — every such script must `export PATH=/home/<user>/.local/bin:...` or use absolute binary paths.
- Never gate a follow-up step on `pgrep -f "hermes update"` — the gateway/dashboard process command lines embed inline source containing that string, so it matches forever. Wait on the unit: `systemctl --user is-active hermes-do-update`.
- **Back up untracked files inside the repo before updating.** Newer updaters may relocate the install (e.g. a custom drive path → `~/.hermes/hermes-agent`) and rebuild the venv; the old tree including stray untracked files is gone afterwards. `hermes backup -o` beforehand covers data, not those repo strays.
- After the update, re-resolve paths from `hermes --version` (prints `Install directory:`) — hardcoded old-repo paths in scripts/notes are stale.
- The updater autostashes local source patches and may not restore them (especially when it dies or relocates): grep for the patch marker in the NEW install and re-`git apply` the stored diff if missing; verify the marker count.
- `hermes update` can exit 0 while the `gateway_restart` follow-up fails ("gateways may still run pre-update code"). Verify by MainPID + `ExecMainStartTimestamp` (`systemctl --user show hermes-gateway -p MainPID,ExecMainStartTimestamp --value`) that the gateway restarted AFTER the update completed; fix with an in-band graceful restart from a detached script: `kill -USR1 $(systemctl --user show hermes-gateway -p MainPID --value)` (drain-aware; from inside a gateway session the restart only fires once your turn ends, so queue it via systemd-run and have the script report by messaging `hermes send` after the gateway is back).
- Pause cron jobs before maintenance and record the exact job IDs paused; a transient IPC dip right after restart can make `hermes cron list` report 0/0 — re-check rather than trusting one reading. On "resume", restore ONLY the IDs this maintenance paused — a job paused before maintenance encodes the user's intent (e.g. a task they put on hold pending their own notice); leave it paused and say so in the report.

## Manual git-checkout upgrade on the pm-managed runtime

When upgrading by `git fetch --tags && git checkout vX.Y.Z` instead of `hermes update`:

- **Deps: never assume `uv sync` or a `.venv`.** This install type runs on the Hermes pm runtime (`~/.hermes/tools/python-*` standalone interpreter, uv vendored in the same tools store, launcher shim under `<repo>/.hermes/bin/hermes`). The correct dep step after checkout is the installer's own path: `bash setup-hermes.sh --runtime-only`. Probe the install type first (`cat .venv/pyvenv.cfg` if present, `head <repo>/.hermes/bin/hermes`, `ls ~/.hermes/tools/`) — copying the generic `uv sync` step from release docs fails with `uv: command not found` and is the wrong tool anyway.
- **`setup-hermes.sh --runtime-only` rebuilds the env venv and silently prunes NON-Hermes site-packages** (e.g. `playwright` used by long-running crawler scripts) and can desync playwright↔Chromium builds — dependent scripts then die instantly with `ModuleNotFoundError` days after a clean-looking upgrade. Post-rebuild必驗：每支常駐腳本的非 Hermes 依賴 import 煙測（別只測 Hermes 自己的 smoke 矩陣）。修復路徑：env venv 沒有 pip，PATH 上的 guarded pip 會假成功裝到別處（印 Successfully installed 但 import 仍 fail）——一律用 tools store 的 uv：`~/.hermes/tools/uv-*/uv pip install --python <env-venv>/bin/python3 <pkg>`；playwright 與瀏覽器 build 用 `site-packages/playwright/driver/package/browsers.json` 的 chromium revision 對 `~/.cache/ms-playwright/chromium*` 目錄號，錯位就 `<venv>/bin/python3 -m playwright install chromium` 重抓，並以實際 launch 驗證（import 成功≠build 存在）。
- **Checkout swaps the tree under a running gateway → mixed-state plugin import errors.** The live process hot-reloads plugin files against its old in-memory core; you'll see `Failed to load plugin … cannot import name X from gateway.platforms._shared` while everything still serves from memory. That is a symptom of the pending restart, not a breakage — do not roll back over it; perform the actual restart and confirm the errors go to zero in the fresh process.
- **Verify a restart really happened instead of trusting "I restarted it"**: `systemctl --user show hermes-gateway -p ActiveEnterTimestamp,MainPID` — an old ActiveEnterTimestamp means the restart silently no-op'd and the gateway is running old code on new disk state (the mixed state above). Same check applies after any user-side restart claim.
- **Stall heartbeats are a feature, not an incident** (v1.0.0+): "still thinking / last output N min ago / turn k/60" notices appear when the provider goes ~30s+ with no tokens; the release fixed silent hangs. Escalate only when the log shows `stale attempts=2` or higher (`journalctl --user -u hermes-gateway | grep "stale attempts"`); attempts=1 during concurrent turns on a busy model endpoint is normal.
- **Smoke-test matrix after the restart** (all before declaring success): CLI `hermes --version` fast + correct tag (`git describe --tags`; annotated tags peel — compare `git log -1` to `git rev-parse v1.0.0^{commit}`); plugin load errors = 0 in fresh logs; `hermes send` delivery per platform; one cron job manual `hermes cron run <id>` on a satellite profile; model endpoint inference round-trip (use enough max_tokens to clear reasoning models — probes with tiny max_tokens return empty `content` with normal usage, which is NOT a failure); TTS synth to file; browser page load; task DB read-only query; and any platform whose inbound webhook verifies signatures needs a REAL user message to test (outbound-only proves nothing).

## Cron after restore
`cron/jobs.json` is auto-loaded by the gateway on start. Verify with `hermes cron list`; test-fire with `hermes cron run <id>`.
