# Auditing / Evaluating Community Skills

Use when asked to audit, review, compare, or decide whether to install community
skills from the Hermes Skills Hub (clawhub, skills.sh, browse-sh, taps).

## Workflow (audit-only unless told to install)

1. If the user references something "mentioned earlier" that isn't in this
   session, `session_search` it first — but a message from another bot/person in
   a group chat may never be in your session store. If not found after 2-3
   keyword probes, say so plainly, state the assumption, and proceed with a
   real ecosystem audit rather than blocking on clarification.
2. `hermes skills search "<kw>" --limit N` — batch several keyword queries per
   terminal call (loop in shell). Cover both English and the user's language
   (e.g. "stocks finance", "股票", "台股", domain words like 法拍/實價登錄).
   Chinese keywords surface clawhub entries English queries miss.
3. `hermes skills inspect <identifier>` on the shortlist — read the SKILL.md
   preview: frontmatter `requires.bins`, external-service dependencies,
   `verified:` flags, license, duplicate variants.
4. Compare against installed skills (`skills_list`) for overlap/complement.
5. Report per candidate: source + trust level, what it needs to actually run,
   overlap verdict, install recommendation. Nothing installed = audit only; ask
   before installing.

## Trust tiers (install-time security scan applies to all hub installs)

| Tier | Who | Policy |
|---|---|---|
| builtin / official | ships with Hermes | always trusted |
| trusted | curated orgs (openai, anthropics, NVIDIA, …) | more permissive |
| community | clawhub, skills.sh, browse-sh, taps, most marketplaces | scan at install; `dangerous` verdicts blocked, non-dangerous findings overridable with `--force` |

Everything marked `community` carries a third-party warning — say so once in the
report, don't repeat per item.

## Red flags found during inspect

- **Auto-generated browse-sh skills** (source `browserbase: agent-runtime`)
  often ship `verified: false` in frontmatter — treat as unverified recipe; if
  local browser tools already do the job, skip installing.
- **Duplicate variants**: one publisher with `v1`/`v2`/`old`/alias copies — pick
  the highest version, warn about the clones.
- **Trade-executing skills** (auto-trade, crypto bots with exchange API keys):
  recommend never installing; money + keys under community trust.
- **MCP-external dependencies** (`requires.bins: mcporter` + a configured
  Bifrost/MCP server): installing is not using — the external service must be
  set up first. Flag as prerequisite, not a working recommendation.
- Region-mismatch floods (e.g. A股-oriented skills for a TW-market user):
  group them and dismiss in one line instead of auditing each.

## Useful one-liners

```bash
hermes skills search "<kw>" --limit 8            # table w/ Source + Trust columns
hermes skills inspect <identifier>                # frontmatter + SKILL.md preview
hermes skills install <identifier>                # only after user approves
hermes skills tap add <owner/repo>                # publish/curate a team set
```
