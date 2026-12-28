# Durable & Background Systems

Four systems run alongside the main conversation loop. Quick reference
here; full developer notes live in `AGENTS.md`, user-facing docs under
`website/docs/user-guide/features/`.

### Delegation (`delegate_task`)

Spawn a subagent with an isolated context + terminal session.

- **Single:** `delegate_task(goal, context)`.
- **Batch:** `delegate_task(tasks=[{goal, ...}, ...])` runs children in
  parallel, capped by `delegation.max_concurrent_children` (default 3).
- **Background:** `delegate_task(background=true)` returns a handle
  immediately and keeps the parent loop going; the child's result
  re-enters the conversation as a new turn when it finishes.
- **Roles:** `leaf` (default; cannot re-delegate) vs `orchestrator`
  (can spawn its own workers, bounded by `delegation.max_spawn_depth`).
- **Not durable.** A backgrounded child is still process-local — if the
  parent process exits, the child is lost. For work that must outlive
  the process, use `cronjob` or
  `terminal(background=True, notify_on_complete=True)`.

Config: `delegation.*` in `config.yaml`.

### Cron (scheduled jobs)

Durable scheduler — `cron/jobs.py` + `cron/scheduler.py`. Drive it via
the `cronjob` tool, the `hermes cron` CLI (`list`, `add`, `edit`,
`pause`, `resume`, `run`, `remove`), or the `/cron` slash command.

- **Schedules:** duration (`"30m"`, `"2h"`), "every" phrase
  (`"every monday 9am"`), 5-field cron (`"0 9 * * *"`), or ISO timestamp.
- **Cron state is per-profile and the `cronjob` tool only sees the CURRENT profile's jobs** — updating another profile's job id fails with "Job with ID or name not found"; "not found" never means the job doesn't exist, grep each profile's `cron/jobs.json` to find its owner. Cross-profile verbs (`list`/`pause`/`resume`/`run`) take a short flag: `hermes -p <profile> cron pause <id>`; for `edit` pin the satellite home: `HERMES_HOME=~/.hermes/profiles/<p> hermes cron edit <id> --prompt '<full text>'` (`cron edit` replaces the whole prompt — extract the current one from the profile's `cron/jobs.json`, apply the edit, pass it back; long prompts via a Python `subprocess.run([...])` arg list, never shell quoting; there is no `--prompt-file`).
- **Per-job knobs:** `skills`, `model`/`provider` override, `script`
  (pre-run data collection; `no_agent=True` makes the script the whole
  job), `context_from` (chain job A's output into job B), `workdir`
  (run in a specific dir with its `AGENTS.md` / `CLAUDE.md` loaded),
  multi-platform delivery.
- **`--script` takes a bare filename only** — it resolves relative to
  `~/.hermes/scripts/`. Passing `~/.hermes/scripts/foo.py` or an
  absolute path fails with "Script file not found" even when the file
  exists; do not chase the path, just strip it to the filename.
  CLI: `hermes cron create '<cron>' '<prompt>' --name <n> --script foo.py --deliver <target> --no-agent`
  — on `create`, schedule and prompt are **positional**; `--schedule`/`--prompt`
  exist only on `edit` and are rejected by `create`. The `cronjob_manage`
  tool's `create` refuses a job with neither prompt nor skills — pure
  script jobs must be created via this CLI. When the real script lives
  elsewhere (a repo's scripts dir), put a thin wrapper under
  `~/.hermes/scripts/` that `exec`s it by absolute path.
- **Resolve a job's script path from its jobs.json record before editing
  the script** — identically named copies of one script exist in
  `~/.hermes/scripts/` and `profiles/<p>/scripts/` and drift apart over
  time. Editing the orphan copy looks applied but the job keeps running
  its own copy and rewrites the shared state file, so "deleted" targets
  or removed alerts reappear next tick.
- **Credentialless satellite profiles cannot deliver to arbitrary chats.**
  A satellite (no platform token) delivery to `telegram:<chat_id>` fails
  closed with `platform 'telegram' not configured/enabled` unless the
  primary's `profile_routes` maps that exact chat to the satellite — an
  explicit deliver target does NOT borrow the primary's adapter for new
  chats. Fix: recreate the job under the PRIMARY (default) profile, which
  delivers natively. If the canonical script/state live in the satellite,
  put a thin shim under `~/.hermes/scripts/` that `subprocess.run`s the
  satellite script by absolute path and forwards stdout (scripts that
  resolve data paths via `dirname(dirname(__file__))` must keep running
  from their original location or they silently rebase their state dir).
- **Verifying a no-agent script job's delivery:** empty stdout = silent
  tick (no message sent) yet `last_status=ok`, so one ok tick does not
  prove the chat is reachable — wait for a tick with non-empty output,
  or send a one-shot `hermes send -t <platform>:<chat_id>` through the
  owning profile to prove the route. Read `last_status` /
  `last_delivery_error` from that profile's `cron/jobs.json`.
- **A pause stops FUTURE fires, not the in-flight one.** A job whose
  scheduled fire lands moments before the pause takes effect starts and
  runs to completion, and its delivery still arrives. When pausing a job
  within a few minutes of its scheduled time, re-check the job record's
  `last_run_at` (it stamps the fire's **completion** time) before telling
   the user "today's run was stopped" — if it fired, say so and label that
   run as the last one. The flip side matters whenever a pause is meant to
   "stop data collection": already-started long-running workers (multi-hour
   crawl/backfill, incl. ones launched manually from a pty) survive every
   pause — sweep `ps -eo pid,etime,cmd` for collection verbs
   (crawl/scan/backfill/watch) and wind down in-flight processes before
   reporting collection stopped.
- **Invariants:** 3-minute hard interrupt per run, `.tick.lock` file
  prevents duplicate ticks across processes, cron sessions pass
  `skip_memory=True` by default, and cron deliveries are framed with a
  header/footer instead of being mirrored into the target gateway
  session (keeps role alternation intact).

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### Curator (skill lifecycle)

Background maintenance for agent-created skills. Tracks usage, marks
idle skills stale, archives stale ones, keeps a pre-run tar.gz backup
so nothing is lost.

- **CLI:** `hermes curator <verb>` — `status`, `usage`, `run`, `pause`,
  `resume`, `pin`, `unpin`, `archive`, `restore`, `list-archived`, `prune`,
  `backup`, `rollback`.
- **Slash:** `/curator <subcommand>` mirrors the CLI.
- **Scope:** only touches skills with `created_by: "agent"` provenance.
  Bundled + hub-installed skills are off-limits. **Never deletes** —
  max destructive action is archive. Pinned skills are exempt from
  every auto-transition and every LLM review pass.
- **Cost:** the deterministic inactivity/prune sweep runs for free. The
  aux-model "consolidate overlapping skills into umbrellas" pass is
  **off by default** — opt in with `curator.consolidate: true` or
  `hermes curator run --consolidate`. Routine background curation costs
  zero tokens.
- **Telemetry:** sidecar at `~/.hermes/skills/.usage.json` holds
  per-skill `use_count`, `view_count`, `patch_count`,
  `last_activity_at`, `state`, `pinned`.

Config: `curator.*` (`enabled`, `interval_hours`, `min_idle_hours`,
`stale_after_days`, `archive_after_days`, `backup.*`).
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/curator

### Memory (persistent facts)

The `memory` tool writes two char-budgeted stores (`user`, `memory`); the
budget is checked on the **final result** of one call, so a full store is
cleared and refilled in ONE batched `operations` array (remove/shorten stale
entries + add the new one together) — sequential add-after-reject never fits.

- **`patch` fails "No entry matched" when old_text is retyped** — invisible
  punctuation/wording drift; the error response includes `closest_entries`
  with the **verbatim** entry text. Copy `old_text` from `closest_entries`
  and retry once. Never retype a third time from memory.
- If memory updates keep failing (capacity + mismatch), persist the state in
  git/PR/spec instead, finish the task, and say so — do not burn the session
  on retries.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/memory

### Kanban (multi-agent work queue)

Durable SQLite board for multi-profile / multi-worker collaboration.
Users drive it via `hermes kanban <verb>`; dispatcher-spawned workers
see a focused `kanban_*` toolset gated by `HERMES_KANBAN_TASK`, and
orchestrator profiles can opt into the broader `kanban` toolset. Normal
sessions still have zero `kanban_*` schema footprint unless configured.

- **CLI verbs (common):** `init`, `create`, `list` (alias `ls`),
  `show`, `assign`, `link`, `unlink`, `comment`, `complete`, `block`,
  `unblock`, `archive`, `tail`. Less common: `watch`, `stats`, `runs`,
  `log`, `dispatch`, `daemon`, `gc`.
- **Worker/orchestrator toolset:** `kanban_show`, `kanban_complete`,
  `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`,
  `kanban_link`; profiles that explicitly enable the `kanban` toolset
  outside a dispatcher-spawned task also get `kanban_list` and
  `kanban_unblock` for board routing.
- **Dispatcher** runs inside the gateway by default
  (`kanban.dispatch_in_gateway: true`) — reclaims stale claims,
  promotes ready tasks, atomically claims, spawns assigned profiles.
  Auto-blocks a task after `failure_limit` consecutive spawn failures
  (default 2; configurable via `kanban.failure_limit` or per-task
  `max_retries`).
- **Isolation:** board is the hard boundary (workers get
  `HERMES_KANBAN_BOARD` pinned in env); tenant is a soft namespace
  within a board for workspace-path + memory-key isolation.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban
