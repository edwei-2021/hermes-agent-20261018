# Diag2: same leg with sidecar log injected (ANOMALY reasons to stderr).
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
import egressd_sidecar.cdp as cdp_mod                # noqa: E402

_orig_launch = cdp_mod.ManagedBrowser.launch.__func__


def _logged(cls, gate, registry, proxy_port, **kw):
    kw.setdefault("log", lambda ev, **f: print(
        f"[SIDECAR {ev}] " + json.dumps(f, ensure_ascii=False, default=str)[:400],
        file=sys.stderr, flush=True))
    return _orig_launch(cls, gate, registry, proxy_port, **kw)


cdp_mod.ManagedBrowser.launch = classmethod(_logged)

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
