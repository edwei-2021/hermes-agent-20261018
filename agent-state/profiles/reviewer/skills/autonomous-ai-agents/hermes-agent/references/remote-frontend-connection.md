# Pointing Desktop/browser frontends at a remote/WSL backend (no second install)

User wants the desktop UI but the agent stack lives elsewhere (WSL, a server). Never install a second full Hermes as the answer — the frontend is separable from the backend.

## Route A — zero install: gateway webapp (browser is the frontend)
```bash
hermes config set webapp.enabled true
systemctl --user restart hermes-gateway   # or hermes gateway restart
hermes webapp        # prints a one-time 60-second login link; gateway URL + port
```
- Same config, memory, skills, sessions as the gateway; full workspace in a browser (sessions, Bots, settings, cron).
- `hermes webapp` does NOT start a new agent — it opens against the running gateway.
- **WSL2**: a Windows browser can reach the WSL gateway at `http://127.0.0.1:<port>` (WSL auto-forwards loopback). Loopback also counts as a secure context, so mic/clipboard/paste-image features work. Reachability probe: the login error text is rendered by the page's own JS — if the user can paste the exact on-page error string, their browser did reach the server (rules out tunnel/firewall theories).
- Restart discipline: editing `webapp.enabled` only takes effect after the gateway restarts.

### Launch-link mechanics (the 60-second ticket)
- The printed link is a **one-use ticket with a 60s TTL minted at command time**, not at click time — relaying it through a chat channel usually burns the TTL in transit. Send it only when the user is seated and clicking immediately.
- Plain `hermes webapp` **auto-opens a browser which consumes the ticket** — any copy of that link the user tries afterwards reads "already used". To hand a user a link, always mint with `hermes webapp --no-open` (on WSL this prints a printed-launch ticket, which redeems without the peer-owner check; WSL never mints argv launch tickets).
- Best on WSL: don't relay the link at all — mint and pop the user's Windows browser in one shot:
  ```bash
  LINK=$(hermes webapp --no-open 2>&1 | grep -oE 'http://127\.0\.0\.1:[0-9]+/[^ ]*' | head -1)
  /mnt/c/Windows/System32/cmd.exe /c start "" "$LINK"
  ```
- Permanent launcher beats per-session link relays: write `~/.hermes/scripts/webapp_open.sh` (mint `--no-open` + `cmd.exe /c start` as above) and a Windows `.bat` on the user's desktop — double-click opens a signed-in workspace, no 60s race. **The bat must pin the distro and user: `wsl.exe -d <distro> -u <user> --cd /home/<user> -e bash /home/<user>/.hermes/scripts/webapp_open.sh`** — a bare `wsl.exe -e bash …` starts the *default* distro, which on a multi-distro machine is a different system with a different user/home: the script is silently "not found" and the console window flashes closed, looking like random flaky failures. Diagnose with `wsl.exe -l -v` and pin the distro that hosts Hermes (usually the Running one). The desktop folder is often OneDrive-redirected and localized (e.g. `C:\Users\<u>\OneDrive\桌面`): probe `OneDrive/桌面` and `OneDrive/Desktop` before assuming `~/Desktop`.
- Make the launcher fail visibly, not silently: mint with `--skip-build` (fall back to full mode only after retries), retry the mint 3× with sleep, append every mint output/failure to a log under `~/.hermes/logs/`, and if `cmd.exe start` fails print the freshly minted link itself and exit non-zero. In the bat, `if errorlevel 1 ( … & pause )` so the failure message stays on screen instead of vanishing.
- Long-term sign-in: the launch link's credential lives in the tab's sessionStorage — reloads keep it, and enabling the browser's "continue where you left off" restores tabs *with* the credential after browser restarts. Only a gateway restart (credential generation regenerates) or `hermes webapp --sign-out` invalidates tabs; one double-click of the launcher re-signs.
- Debugging a redemption failure: the page's JS POSTs the ticket via header `X-Hermes-Window-Ticket` to `/webapp/window-session`, which demands a same-origin `Origin` header; exchange can be probed server-side with curl. "This launch link was already used or has expired" also fires when the user reloads an **old launch tab** — the launcher strips the `#ticket` fragment via `history.replaceState`, so a reload can never succeed; have the user paste the fresh URL into the address bar instead.

## Route B — native Desktop .exe as a thin client (remote gateway connection)
Installing the desktop app is only installing the shell; it does not duplicate config/keys/sessions unless the user activates its local mode.
- Add backend: **Settings → Gateways** (or the plug icon at the right end of the sidebar) → **Add connection** → **Remote gateway**: name + URL of the backend's `hermes serve`/dashboard address + authentication — **Token header** (deployment token, `X-Hermes-API-Key` header or `?key=`), **Session token**, or OIDC device flow. **Test** → "Reachable" before using.
- The app also attaches to a running `hermes serve` backend; bind-address options matter for non-loopback exposure (see security-privacy.md before binding `0.0.0.0`).
- Third kind: **SSH** — registers a host reachable via SSH, auto-starts the dashboard, tunnels it, opens the web UI. Use when no HTTP port is directly reachable.
- The roster and Bot Mode list agents across every registered connection at once — the remote WSL agent shows up beside any local entry; Bot chats are pinned to the profile that owns them.
- The built-in "This device" local entry stays flagged not-installed until the user picks it — leaving it alone means no second stack is ever created. Don't tell the user to click it "to make it work".
- Native-only extras vs webapp: OS notifications, global hotkey, HUD overlays, in-app gateway management.

## Choosing
- User just wants a panel on a second machine → Route A (zero install, zero maintenance).
- User wants native notifications/hotkeys/integration → Route B; both routes can coexist against one gateway.
- Cross-machine agent-to-agent messaging (not frontend access) is a different feature: `hermes peer add/dm/run` — don't conflate.
