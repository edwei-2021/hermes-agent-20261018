# Leg A diagnostic rerun: same config, full evidence trail. Abort rules as before.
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

from realestate import adapters                     # noqa: E402
from realestate import managed_browser              # noqa: E402
from realestate.render_diag import DiagnosticCollector  # noqa: E402

URL = "https://www.sinyi.com.tw/buy/list/Taipei-city/103-zip"
WAIT_JS = "document.querySelectorAll('a[href*=\"/buy/house/\"]').length > 0"
WRAP = ('JSON.stringify({rows: JSON.parse(%s), fp: {ua: navigator.userAgent, '
        'brands: (navigator.userAgentData && navigator.userAgentData.brands) || null, '
        'webdriver: navigator.webdriver}})' % adapters.SCRAPE_JS)
BASE = Path(__file__).with_name("diag")


def leg(name, exe):
    out = BASE / (name + "_out")
    raw = BASE / (name + "_raw")
    out.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    sink = DiagnosticCollector(out, raw_dir=raw,
                               selector='a[href*="/buy/house/"]',
                               max_events=2000)
    captured = []
    orig_offer = sink.offer_nowait

    def tee(env):
        try:
            captured.append({"t": round(time.time() % 100000, 2), **env})
        except Exception:
            pass
        return orig_offer(env)

    sink.offer_nowait = tee
    managed_browser._chromium_exe = lambda: exe
    t0 = time.time()
    status = {"leg": name}
    try:
        res = managed_browser.render(URL, js=WRAP, wait_js=WAIT_JS,
                                     settle_s=1.5, user_agent=adapters.UA,
                                     diagnostic_sink=sink)
        data = json.loads(res) if isinstance(res, str) else res
        status.update(ok=True, rows=len(data.get("rows", [])), fp=data.get("fp"))
    except Exception as e:
        status.update(ok=False, err=f"{type(e).__name__}: {str(e)[:280]}")
    status["elapsed_s"] = round(time.time() - t0, 1)
    ev = out / "captured_events.jsonl"
    with open(ev, "w", encoding="utf-8") as f:
        for e in captured:
            f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
    status["captured"] = len(captured)
    status["events_file"] = str(ev)
    return status


if __name__ == "__main__":
    a = leg("A_prod", str(Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome"))
    print(json.dumps(a, ensure_ascii=False, indent=1))
