# Verifying browser-stealth / humanization claims

Probe recipes for evaluating libs that claim to make Playwright/Patchright automation
look human or evade bot detection. Every claimed behavior gets an in-page observable
check — a method call returning is not evidence.

## Claims → probes

| Claim | Probe | Pass condition |
|---|---|---|
| Human mouse path delivers real events | In-page listener that increments a DOM **dataset attribute**; drive the moves; read the attribute | Count matches dispatched moves |
| Undetected launch | evaluate `navigator.webdriver`, UA for a "Headless" token, `navigator.plugins.length` | webdriver false, no Headless token, plugins > 0 |
| "Stealth mode" config | grep source for where the field is read | It is read somewhere, else dead config — report it |
| Typing works generally | Type the pipeline's real keywords (CJK), then read input value | Value appears; no `Unknown key` error |
| Launch helper works | Call it exactly as README shows; then touch the returned page | No `TargetClosedError` on first use |

## Why DOM attributes, not window globals (patchright isolated world)

Patchright runs `page.evaluate` in an ISOLATED world (part of its Runtime.enable leak
fix). Consequences when writing verification/assertion code:
- Listeners registered via `evaluate` do receive real DOM events and count correctly —
  DOM events dispatch to all worlds.
- `evaluate` CANNOT read window globals set by the page's own scripts (different JS
  world), so an inline-script counter read via evaluate reads 0 = FALSE negative
  "events not delivered".
- The worlds share the DOM: have the page script write `el.dataset.n`, read that from
  evaluate. Assert through DOM (dataset/attributes/text), never page window properties.
This also breaks production assertions that read page JS globals via evaluate —
convert them to DOM reads before switching a pipeline to patchright.

## Patchright client notes (verified on py3.14 alongside vanilla playwright 1.66)

- `pip install patchright` then `python -m patchright install chromium` fetches its own
  patched chromium builds into `~/.cache/ms-playwright` alongside vanilla ones. A
  same-generation patchright coexists with vanilla playwright; type imports still come
  from `playwright.async_api`, launchers from `patchright.async_api`.
- `headless=True` launches the headless-shell binary whose UA contains
  "HeadlessChrome" = trivially detectable. For a clean fingerprint run headed — works
  under WSLg with persistent context (UA clean, webdriver false, plugins present).
  If a lib hardcodes `headless=False` or `channel="chrome"`, that is a deployment
  constraint to catch in the review (channel chrome needs a system/installed Chrome).
- Dead-launcher smell: a classmethod that returns a page from inside
  `async with async_playwright()` hands back a dead object — driver stops at block exit,
  every later call raises `TargetClosedError`. Correct pattern: `await
  async_playwright().start()` kept alive for the client's lifetime, `pw.stop()` at the
  very end. Always smoke-test the flagship entry point BEFORE concluding the lib works.
