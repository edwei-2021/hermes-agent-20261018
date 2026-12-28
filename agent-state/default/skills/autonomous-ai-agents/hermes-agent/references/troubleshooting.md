# Troubleshooting

### Voice not working
1. Check `stt.enabled: true` in config.yaml
2. Verify provider: `python -c "import pm; pm.sync_venv(['stt-whisper'], explicit=True)"` or set API key
3. In gateway: `/restart`. In CLI: exit and relaunch.

### Tool not available
1. `hermes tools` — check if toolset is enabled for your platform
2. Some tools need env vars (check `.env`)
3. `/reset` after enabling tools

### Model/provider issues
1. `hermes doctor` — check config and dependencies
2. `hermes auth` — re-authenticate OAuth providers (or `hermes auth add <provider>`)
3. Check `.env` has the right API key
4. **Copilot 403**: `gh auth login` tokens do NOT work for Copilot API. You must use the Copilot-specific OAuth device code flow via `hermes model` → GitHub Copilot.

### Changes not taking effect
- **Tools/skills:** `/reset` starts a new session with updated toolset
- **Config changes:** In gateway: `/restart`. In CLI: exit and relaunch.
- **Code changes:** Restart the CLI or gateway process

### web_extract shows a stale page (result caching)
`web_search`/`web_extract` cache results for 20 minutes (PR #94618) — a
repeat fetch of the same URL within the TTL is served from cache, which
can look like "my website changes aren't showing up."

Automatic carveouts (always fetched live, never cached):
- localhost / 127.0.0.1 / `*.local` / `*.localhost` / single-label LAN
  hostnames / private + link-local IP ranges (dev servers, hot-reload
  builds, chat-GUI artifact previews)
- URLs matched by `security.website_blocklist`
- failed responses and keyless-rescue-served responses

Developing a site tested over the PUBLIC internet (Vercel/Netlify
preview, ngrok/cloudflared tunnel, staging domain)? Public DNS isn't
auto-carved-out — list the host in config.yaml:

```yaml
web:
  cache_exempt_hosts:      # always fetched live; effective immediately
    - mysite.vercel.app
    - "*.ngrok-free.app"
    - mysite.dev           # suffix match: also covers preview.mysite.dev
```

Blunt instruments: `web.cache_ttl_minutes: 1` (min) or
`web.cache_enabled: false` disables both caches entirely.

### Skills not showing
1. `hermes skills list` — verify installed
2. `hermes skills config` — check platform enablement
3. Load explicitly: `hermes -s name` (or the skill's own `/<name>` slash command)

### Gateway issues
Check logs first:
```bash
grep -i "failed to send\|error" ~/.hermes/logs/gateway.log | tail -20
```
For "who produced this output / which surface is active" questions, see "Who created this file" below.

Common gateway problems:
- **Gateway dies on SSH logout**: Enable linger: `sudo loginctl enable-linger $USER`
- **Gateway dies on WSL2 close**: WSL2 requires `systemd=true` in `/etc/wsl.conf` for systemd services to work. Without it, gateway falls back to `nohup` (dies when session closes).
- **Gateway crash loop**: Reset the failed state: `systemctl --user reset-failed hermes-gateway`

### First message after a machine boot is slow or never answered
Walk the boot-window timeline in order:
1. `grep -aE "Cold boot|Starting Hermes Gateway|polling confirmed healthy|UNCLEANLY|APIConnectionError" ~/.hermes/logs/gateway.log ~/.hermes/logs/errors.log` — `gateway.log` milestone lines are `Starting Hermes Gateway` → `Telegram polling confirmed healthy`; a `lifecycle_ledger ... exited UNCLEANLY` line tells how the previous process died (power-off vs SIGTERM restart) with its last heartbeat.
2. **A message that arrived while the gateway was offline is dropped, not queued**: Telegram `drop_pending_on_cold_boot: true` logs `Cold boot: dropping Telegram updates queued while offline`. The message was deleted, not ignored — have the user resend; flip the setting only if the user explicitly wants boot-time replay.
3. A hung first response is usually the inference endpoint, not the gateway: `APIConnectionError ... base_url=` in `errors.log` means the request never reached the model server. Liveness probe: `curl -s -o /dev/null -w '%{http_code}' http://<host>:<port>/v1/models` — 401/200 = server alive (auth gate), refused/hang = down. In WSL NAT mode the Windows host is the default-route IP (`ip route | awk '/default/ {print $3}'`) and it changes every boot — always probe it dynamically, never hardcode.
4. Don't misread GPU metrics during a hang: a resident model (VRAM nearly full) + util 0% is normal idle; util 0% *while the user waits and errors.log shows APIConnectionError* corroborates starvation upstream — the request never reached the GPU. Treat util 0% as a problem only if requests are confirmed in flight.

### Boot-status watchdog (show the user where startup is stuck)
`hermes send` authenticates with the platform bot token and needs no running gateway — a systemd user unit running a probe script can therefore report progress even while the gateway itself is down.
- Watchdog shape: loop polling milestones (service active via `systemctl --user is-active`, a healthy-platform line grepped from `gateway.log`, HTTP probe of the inference endpoint), rewrite a status file each tick whose LAST line is the current verdict (one `tail -1` answers "where is it stuck"), announce once per boot via a marker file keyed on `/proc/sys/kernel/random/boot_id`; send a ✓ timeline message when key milestones are all up, a ⚠ alert listing the ✗ milestones after ~3 min, escalate ~10 min, quit ~15 min, and send a recovery note if it later becomes ready.
- Unit pitfall: a systemd user unit without an `[Install] WantedBy=default.target` section refuses `systemctl --user enable` ("unit files have no installation config"). The user session must have `Linger=yes` for user units to run at boot without login.
- Script pitfalls: exit as soon as the ready announcement is sent (a oneshot otherwise lingers until `TimeoutStartSec`); never persist the announced-marker in DRY/test mode — it suppresses the real announcement for that boot id; suppress announcements when triggered >30 min after boot (stale start ≠ boot event) with an env knob to override for testing; detect the inference host dynamically (WSL host IP changes every boot).
- This instance: `~/.hermes/scripts/boot_status.sh` + enabled user unit `hermes-boot-status.service`; live status `~/.hermes/data/boot_status.txt`; dry run with `BOOT_STATUS_DRY=1 BOOT_STATUS_IGNORE_AGE=1`.

### Platform-specific issues
- **Discord bot silent**: Must enable **Message Content Intent** in Bot → Privileged Gateway Intents.
- **Slack bot only works in DMs**: Must subscribe to `message.channels` event. Without it, the bot ignores public channels.
- **Windows-specific issues** (`Alt+Enter` newline, WinError 10106, UTF-8 BOM config, line endings): see `references/windows-quirks.md`.
- **Telegram bot never replies in a group** — likely fine: `/start` in groups is an ignored platform ping; see "Telegram bot appears silent in a group" in this file.

### Telegram bot appears silent in a group (but IS connected)
`/start` (and other platform pings) sent inside a group is deliberately ignored by the gateway — log line `Ignoring /start platform ping for session agent:main:telegram:group:<id>:<user>` in `~/.hermes/logs/gateway.log`. Messages ARE being received; the silence is by design, not a broken link. Don't conclude "not connected" from no reply.
- Find the group's chat_id: `grep -a 'telegram:group' ~/.hermes/logs/gateway.log` — the session key embeds the negative chat_id. (`state.db` `gateway_routing` only holds rows once a delivery is routed, and its columns are scope/session_key/entry_json/updated_at — read PRAGMA before querying.)
- Prove the delivery path: `hermes send -t telegram:-<id> "test"` → prints `sent`. Pitfall: `hermes send -p telegram` fails ("Profile 'telegram' does not exist") — `-p` selects a Hermes profile, `-t` is the target.
- Confirm title/membership without echoing secrets: `getChat` via `https://api.telegram.org/bot$TOKEN/`, token pulled by shell substitution from `~/.hermes/.env`, never printed.

### Moving a cron job's output to a different chat
A job with `deliver: 'origin,...'` posts to the channel captured in its `origin` object at creation time — changing the user's preferred channel means updating the job, not the channel. Update BOTH: (1) `cronjob_manage update` with the explicit new `deliver` target(s), (2) the prompt text — job prompts often hardcode the old chat's name/ID in their reporting instructions, and the job agent follows the prompt even after `deliver` changes.

### Auxiliary models not working
If `auxiliary` tasks (vision, compression, session_search) fail silently, the `auto` provider can't find a backend. Either set `OPENROUTER_API_KEY` or `GOOGLE_API_KEY`, or explicitly configure each auxiliary task's provider:
```bash
hermes config set auxiliary.vision.provider <your_provider>
hermes config set auxiliary.vision.model <model_name>
```

### "Who created this file / who ran this?" — cross-surface work forensics
A Hermes instance has many entry points (this DM, a group session, the dashboard chat, a CLI/tmux session, cron runs, delegated children) and **each keeps its own session record** — work that happened elsewhere is invisible from your own conversation. Never conclude "not me" from your own transcript, and never accuse an external actor before walking the evidence chain:
1. `find ~ <task dirs> -type f -newermt 'YYYY-MM-DD HH:MM' ! -newermt '<HH:MM>'` — the full blast radius of the time window, not just the file you noticed.
2. `~/.hermes/logs/process-results/proc_*.json` — every backgrounded terminal records its `command`; mtime-grep this dir to find which commands ran in the window.
3. `~/.hermes/sessions/sessions.json` — per-session-key `updated_at` tells you WHICH surface was active (group keys, dashboard, cron runs); `~/.hermes/cache/delegation/live/` for children.
4. If two Hermes checkouts share one home (`HERMES_HOME`), another checkout's session writes into the same files — check for that before theorizing.
5. **Cron state changes (pause/remove) are logged as agent tool output**: `grep -n "Paused job\|Removed job" ~/.hermes/logs/agent.log*` (rotate through agent.log.1/.2/.3 by date) — the log line embeds the executing session id (`[20261204_004449_...] agent.tool_executor: Tool terminal returned ...`), and feeding that id to `session_search(session_id=...)` recovers the user instruction that authorized it. A null `paused_reason` in jobs.json is NOT evidence of an unknown/external actor — manual CLI pauses leave no reason at all.
6. session_search quirks: `detail` accepts only `adaptive|full`; multi-term Chinese FTS queries AND-match and hit 0 — use `OR` or browse by session_id/time window instead; browse windows filter on last_active and may omit or include out-of-window sessions, so never conclude "no session existed that night" from an empty browse.

Iron rule (user-stated): the user interacts ONLY through the agent (the sole manual exception is powering off the machine) — every cron/file/schedule change is agent-side by definition. NEVER attribute an unexplained state change to the user before steps 1-6 are exhausted; a wrong accusation costs more than a slow trace, and your own memory of an instruction may simply be gone (long-lived sessions carry pauses you no longer recall authorizing).
Prevention is the point: log task boundaries as you go — `~/.hermes/scripts/runlog.sh <task> start|end "<note>"` appends to `~/.hermes/data/runlog.jsonl` with an automatic session key (copy in `scripts/runlog.sh` if missing). Standing rule: every scan/report/long job logs a start AND end line; attribution then costs one `tail`.
- Pitfall: `pgrep -f <pattern>` matches the very wrapper command you just typed (`bash -c "... pgrep -f pattern ..."`) — a self-match fakes "still running". Verify each hit via `/proc/PID/cmdline` and state before concluding.
- Long chains belong in `terminal(background=true)` (tracked session, waitable via process_manage, notify on exit) — an `nohup cmd &` launched from a foreground tool call can die with the wrapper and leaves no tracked session to wait on.

### "A config/routing value keeps reverting" — cross-session edit wars
When a hand-fixed value (delivery target, route, default) reappears changed after minutes, some mechanism is rewriting it — find the rewriter BEFORE re-fixing, or you enter a fix/revert loop between two sessions:
1. Grep scripts dirs for guard/watchdog/anti-rollback jobs and check `hermes cron list` for a recurring enforcer; pause it first (`hermes cron pause <id>` — there is no `disable` subcommand). A "guard" that restores a routing default on every tick IS the leak source once the canonical target changes — pause (don't delete) it so it can resume if the user flips the decision back.
2. Attribute the writer: `session_search` on the exact file path/edited string across ALL sessions (the edit usually happened in a different chat than the complaint). Session timestamps come back as epoch seconds — convert to local time before building the blame timeline.
3. Resolution authority: the user's most recent explicit instruction (ideally given in-channel) beats any older "canon" asserted by a session summary, decisions file, or memory entry — stale written canon silently overrules fresh verbal instruction if you let it. On closing the war, patch the memory entry to mark the losing claim 作廢 with the decision date so no later session re-litigates it, and fix the value at the single routing point all scripts share (verify every caller funnels through it).
4. Prove the chain once end-to-end (`hermes send -t <target>` → user confirms receipt) instead of trusting the file contents.

### "Reset permissions" / auto-approving everything
See `references/security-privacy.md` — wipe the "Always allow" stores, don't touch yolo mode.

### File-editing loop pitfalls (patch tool + execute_code batch edits)
- The `patch` tool is fuzzy-match: an edit that renames a parameter in a `def` line can land on the signature while the body keeps the old name (or vice versa) — the NameError surfaces far from the edit. After touching any function signature, `grep -n` the old identifier across the file before moving on.
- In `execute_code` loops applying many `patch` results, never index the result dict directly (`r["lint"]`) — failure results omit most keys and the KeyError masks the real rejection reason. Use `r.get("success")` and print `str(r.get("error"))[:200]`.
- `search_files` regex patterns need escaped parentheses, and a mode string passed as `path` silently searches nothing — an empty result that looks like "no matches". For literal strings prefer `grep -n` via `terminal`.
- A chained `git add a b c && git commit` silently commits nothing if one path is untracked (exit code stays 0). After scripted commits, verify with `git status --short` + `git log -1` before pushing.

