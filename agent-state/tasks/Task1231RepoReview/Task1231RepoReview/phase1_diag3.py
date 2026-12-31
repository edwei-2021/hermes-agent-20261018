# Diag3: instrument the decision chain (paused/gate/classifier/governor).
import json
import os
import sys
import time
from pathlib import Path

CORE = Path.home() / "Rebuild202612/hermes-realestate-core"
sys.path.insert(0, str(CORE))
os.environ.setdefault("HERMES_EGRESSD_REPO",
                      str(Path.home() / "Rebuild202612/hermes-egressd"))
os.environ["EGRESSD_PAGE_UNIT"] = "1"
os.environ["EGRESSD_BLOCK_MEDIA"] = "1"
sys.path.insert(0, os.environ["HERMES_EGRESSD_REPO"])

import egressd_sidecar.cdp as cdp_mod                    # noqa: E402
import egressd_sidecar.browser_gate as bg                # noqa: E402
import egressd_sidecar.pageunit_classifier as puc        # noqa: E402
import egressd_sidecar.governor as gov_mod               # noqa: E402


def P(tag, *a):
    print(f"[{tag}] " + " ".join(str(x) for x in a), file=sys.stderr, flush=True)


_orig_launch = cdp_mod.ManagedBrowser.launch.__func__


def _logged(cls, gate, registry, proxy_port, **kw):
    kw.setdefault("log", lambda ev, **f: P("SIDECAR", ev,
                                           json.dumps(f, ensure_ascii=False, default=str)[:250]))
    return _orig_launch(cls, gate, registry, proxy_port, **kw)


cdp_mod.ManagedBrowser.launch = classmethod(_logged)

_orig_paused = cdp_mod.ManagedBrowser._on_paused


async def _paused(self, params, sid):
    rq = params.get("request", {})
    P("PAUSED", params.get("resourceType"), rq.get("url", "")[:100],
      "redir=", (params.get("redirectRequestId") or "")[-6:],
      "frame=", (params.get("frameId") or "")[:8])
    try:
        return await _orig_paused(self, params, sid)
    except Exception as e:
        P("PAUSED-EXC", type(e).__name__, str(e)[:200])
        raise


cdp_mod.ManagedBrowser._on_paused = _paused

_orig_gp = bg.BrowserGate.on_paused


async def _gp(self, request, *a, **k):
    P("GATE", getattr(request, "url", "?")[:100],
      "op=", getattr(request, "operation", "?"),
      "phase=", getattr(request, "phase", "?"))
    try:
        r = await _orig_gp(self, request, *a, **k)
        P("GATE-RESULT", r)
        return r
    except Exception as e:
        P("GATE-EXC", type(e).__name__, str(e)[:250])
        raise


bg.BrowserGate.on_paused = _gp

_orig_cl = puc.Classifier.classify


def _classify(self, session_id, event, **k):
    d = _orig_cl(self, session_id, event, **k)
    P("CLASSIFY", event.get("resourceType"), str(d)[:220])
    return d


puc.Classifier.classify = _classify

_orig_ac = gov_mod.UnixGovernor.acquire


async def _ac(self, bucket, op, trace_id, *a, **k):
    try:
        g = await _orig_ac(self, bucket, op, trace_id, *a, **k)
        P("GOV-OK", bucket, "phase=", k.get("phase"), "egress=", getattr(self, "egress", "?"),
          "grant.bucket=", getattr(g, "bucket", "?"),
          "cap=", bool(getattr(g, "page_capability", None)))
        return g
    except Exception as e:
        P("GOV-EXC", bucket, "phase=", k.get("phase"), type(e).__name__, str(e)[:220])
        raise


gov_mod.UnixGovernor.acquire = _ac

from realestate import adapters                     # noqa: E402
from realestate import managed_browser              # noqa: E402

URL = "https://www.sinyi.com.tw/buy/list/Taipei-city/103-zip"
WAIT_JS = "document.querySelectorAll('a[href*=\"/buy/house/\"]').length > 0"
managed_browser._chromium_exe = lambda: str(
    Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")
t0 = time.time()
try:
    out = managed_browser.render(URL, js=adapters.SCRAPE_JS, wait_js=WAIT_JS,
                                 settle_s=1.5, user_agent=adapters.UA)
    rows = json.loads(out) if isinstance(out, str) else out
    print("OK rows=", len(rows), "elapsed=", round(time.time() - t0, 1))
except Exception as e:
    print("FAIL", type(e).__name__, str(e)[:250], "elapsed=", round(time.time() - t0, 1))
