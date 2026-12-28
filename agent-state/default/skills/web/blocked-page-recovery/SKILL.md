---
name: blocked-page-recovery
description: "Use when a fetch fails: 403/429, paywall, WAF, bot wall."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Research, Archives, Wayback, Paywall, WAF, Fallback]
    related_skills: [grounded-citations]
---

# Blocked-Page Recovery

When a page won't fetch — 403/429, Cloudflare "Just a moment...", a paywall,
or a bot-detection interstitial — don't give up and don't loop on the same
URL. Third-party services often hold a **copy** of the page. Work down this
ladder, cheapest first.

## The ladder

```
1. Wayback Machine  — archive.org "available" API  (snapshot + timestamp)
2. archive.today    — domain rotation: archive.ph → .md → .li → .is
3. Jina Reader      — only if JINA_API_KEY is set  (live server-side render)
4. API-first pivot  — look for /api/, /graphql, .json, or RSS on the same host
5. Real browser     — browser tool as the last, most expensive resort
```

Run it in one shot with the bundled script:

```bash
python3 scripts/recover_page.py "https://example.com/blocked-article" --json
```

The script tries each route in order, validates every body (see "Fake
successes" below), and prints the first genuine hit with its provenance.

## Provenance discipline (non-negotiable)

Every recovered copy carries a provenance you MUST preserve when citing:

| Route | Provenance | How to cite |
|-------|-----------|-------------|
| Wayback / archive.today | `snapshot` | Cite WITH the snapshot date: "as archived 2026-08-06". Never present a snapshot as the live page — it may be stale. |
| Jina Reader | `live` | Server-side re-render of the live page; cite normally. |
| Live fetch / browser | `live` | Cite normally. |

If the user needs *current* data (prices, availability, breaking news), a
snapshot is context, not an answer — say so explicitly and note its age.

## Manual routes

### 1. Wayback Machine (best provenance, try first)

```bash
# Discovery: returns closest snapshot URL + timestamp as JSON
curl -sL "https://archive.org/wayback/available?url={URL}"
# Then fetch archived_snapshots.closest.url
```

For enumerating many snapshots (or recovering deleted pages), the CDX index:

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url={URL}&output=json&limit=10"
```

CDX intermittently returns 503 under load — if it does, fall back to the
`available` API; don't retry-hammer it.

Works for: any publicly crawled URL. Fails for: robots-blocked sites,
never-crawled URLs, JS-only SPAs (snapshots don't render).

### 2. archive.today (paywalls, deleted content)

User-submitted archives — often has paywalled news articles Wayback lacks.
Rate-limits aggressively (429) and rotates domains, so iterate:

```bash
for d in archive.ph archive.md archive.li archive.is; do
  curl -sL --max-time 20 "https://$d/newest/{URL}" -o ~/.hermes/cache/scratch/page.html \
    -w "%{http_code}" && break
done
```

**Validate the body, not the status code** — a 429 still ships several KB of
rate-limit HTML that looks like a success to a size check alone.

### 3. Jina Reader (requires JINA_API_KEY)

`r.jina.ai` re-renders the live page in a real browser server-side and
returns markdown. Anonymous access is dead (401 → Turnstile); a key is
required:

```bash
curl -s -H "Authorization: Bearer $JINA_API_KEY" "https://r.jina.ai/{URL}"
```

Handles JS SPAs that archives can't. Skip this route entirely when the env
var is unset.

### 4. API-first pivot

WAFs protect the HTML surface far more aggressively than the data endpoints
behind it. After 2-3 blocked attempts on a site, stop fighting the HTML and
look for:

- `/api/...`, `/graphql`, or `.json` variants of the page URL
- An RSS/Atom feed (`/feed`, `/rss`, `<link rel="alternate">` in any copy
  you did recover)
- A sitemap (`/sitemap.xml`) revealing canonical URLs that may not be gated

## Fake successes — routes that LIE

These return HTTP 200 with a plausible body that is NOT the page. The script
rejects them automatically; reject them manually too:

- **Google Cache is dead** (since mid-2024). `webcache.googleusercontent.com`
  returns 200 + tens of KB, but it's a Google Search interstitial with a JS
  redirect, not a cache. Never use it.
- **AMP caches** (`*.cdn.ampproject.org`) mostly return a ~300-byte
  `<title>Redirecting</title>` meta-refresh stub pointing back at the
  original (blocked) URL. Treating that as success creates a fetch loop.
- **Rate-limit bodies**: archive.today 429 pages are multi-KB HTML. Check for
  the target's actual content (title words, expected strings), not just size.

Detection heuristics the script applies: body under a per-route byte floor;
meta-refresh/JS-redirect stubs whose target is the original host; interstitial
titles ("Just a moment", "Redirecting", "Google Search", "Attention Required").

## Rendered shells and soft-200s (live fetches that lie)

- **JS-SPA shell**: a live/headless fetch can return 200 with the real page
  frame but zero content — hydration markers present (`__NEXT_DATA__`,
  `__NUXT__`), outer card shells present, yet zero content anchors (detail
  links/cards). That is anti-bot posture toward the renderer, not a selector
  bug: after two failed variants (selector swap, longer settle, scroll) stop
  editing selectors. Raise a "source degraded" error — never return an empty
  list, downstream reads that as "no listings" — and pivot API-first: the
  SPA's XHR/JSON endpoints usually carry the data without rendering.
- **Soft-200 portals**: some sites (many government SPA portals) answer *any*
  invalid path with 200 + shell HTML. HTTP status alone cannot prove a
  resource exists — gate on content fingerprint/required-field validation, and
  when writing a "404 must error" test, target a host verified to genuinely
  return 404.

## Self-inflicted blocks: User-Agent is two-directional
UA blocks cut **both** ways, so a 403/hang from a script does not prove the IP or
session is blocked. Mirror-image failure modes:
- Some data endpoints (e.g. FRED `fredgraph.csv`) kill the HTTP/2 stream outright
  (`curl: (92) ... INTERNAL_ERROR`) when given a browser-spoofing `-A` UA, while the
  same URL returns 200 with the default UA. Retest without the UA override and with
  `--http1.1` — especially when the fetch works in the terminal but fails inside a
  script that routes through a shared UA-spoofing curl helper.
- Some WAFs (e.g. openresty in front of 591.com.tw) answer the bare library default
  UA (`python-requests/x.y`) with 403 while the exact same request with a browser
  UA + `Accept` + `Referer` returns 200. HTTP client libraries that ship their own
  default UA (requests sessions inside shared gateway clients) trip this silently.

Before escalating the ladder, run a one-machine UA matrix: same URL fetched with
default UA, browser UA, and the production client's exact headers, all from the same
egress. If any variant returns 200, the block is header-scoped, not IP-scoped — fix
the client's headers per-call (drop/add `-A`, add `--http1.1`, or set session
headers) rather than concluding you are blocked or rotating egress. If no UA
variant helps, move to the client-fingerprint layer below before blaming the IP.

## Client fingerprint: when the UA matrix doesn't help

Headers are only sent **after** the TLS handshake completes — locate the stall
layer first with `curl -v` on the blocked URL:

- Stalls at `Trying…` (no `Connected`) → network/IP layer.
- Handshake incomplete (Client Hello out, Server Hello exchange never finishes)
  → the edge is scoring the handshake itself; header changes are physically
  irrelevant at this layer.
- Handshake completes, then silence waiting for the HTTP response → the edge
  accepted the connection and is **discarding the request**: client fingerprint
  (JA3/JA4 / HTTP-client shape) or behavior scoring — not an IP block.

Then rotate **clients, not IPs** — same IP, same URL, same headers:
library client → plain curl → `curl_cffi` with `impersonate="chrome"` → real
browser. The first client class that returns 200 defines what the edge accepts:

- curl / curl_cffi-chrome pass but the library client stalls (observed on 591's
  bff JSON APIs with python-requests: 15 s silence vs curl 200 + real data in
  <1 s) → TLS-fingerprint block. Fix the **transport** (curl_cffi impersonating
  Chrome passes WAFs that blackhole requests/httpx fingerprints, including on
  JSON endpoints) — not the headers, not the egress.
- Even curl and curl_cffi-chrome stall mid-handshake (Server Hello received,
  then silence — observed on sinyi.com.tw) → the edge demands a full browser
  (JS challenge + cookies) or a different egress IP. Stop iterating on header
  or fingerprint mimicry from that machine.
- A **full real browser** (managed Chromium, JS + cookies, real fingerprint)
  also connects and gets zero bytes back → last layer confirmed: the edge is
  blackholing the source IP on behavior score. Headers, clients, and browser
  variants are all eliminated — freeze every request to that origin (no
  variant-hopping) and wait on a low-frequency recovery probe that replays the
  exact production path (one admission-granted request every 15–30 min);
  resume volume only on a real 200 with body. Multiple sites blackholing the
  same IP at once is normal — WAF vendors share block feeds.

**Never declare "this IP is blacklisted too" from a single library client's
timeouts.** A library-client stall on a fresh IP says nothing about the IP
until a browser-class client has also failed from it. When the user offers a
counter-hypothesis ("a real browser opens it fine"), test it — running their
test beats defending the earlier conclusion.

curl_cffi pitfall: wheels lag the newest Python (no cp314 build) — verify/use
it in a ≤3.13 venv; if pypi.org is slow or times out from this network, use
the Tsinghua mirror (`UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple`,
or pip `-i` the same URL).

## Stall-type blocking: timeouts don't save you

Some edges (observed on 591's CDN during throttling) answer with **slow-drip** instead of 403: the connection is accepted and bytes trickle a few at a time, never completing the response. Socket/urllib `timeout=` is a per-read inactivity timer — every arriving byte resets it, so the request hangs indefinitely and retry loops never fire. Signature: a job freezes mid-page with no HTTP status; ^C traceback sits in `ssl.read`/`_read_status`.

Fix pattern (wall-clock deadline, timeout-independent): run the fetch in a forked child process; parent waits on `multiprocessing.Pipe(duplex=False)` via `conn.poll(deadline)`, then `terminate()`s the child on expiry. Two traps: `multiprocessing.SimpleQueue.get()` has **no timeout parameter** (a swallowed TypeError there masquerades as "every request stalled"), and `mp.Queue`'s feeder thread can lose data if you terminate right after `put` — the duplex-off Pipe writes straight to the fd and is safe to kill after send. Have the child send an explicit `("ERR", type)` tuple on its own exceptions; a dead pipe only surfaces as EOF and hides the cause.

For a fleet of pages, skip-and-continue on a stalled page (record it), but stop the whole round after ~3 consecutive stalls — consecutive stalls mean the edge is throttling you, not one bad node.

## Proxy relays: don't

Generic "web proxy" relays are man-in-the-middle by construction. Never send
cookies or Authorization headers through one, and don't use them for anything
the user will rely on — provenance is unverifiable. Prefer archives, which at
least timestamp their copies.
