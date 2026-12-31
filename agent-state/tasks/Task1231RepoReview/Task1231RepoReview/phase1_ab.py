# Phase 1: Sinyi list page A/B — prod chromium vs patchright chromium
"""信義旁路一頁 A/B（同夜、同 IP、同 adapter 參數、同受管鏈，只換瀏覽器本體）。
紀律：各腿 1 頁、見錯即停不重試、全經 bsinyi 領證。"""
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

from realestate import adapters                    # noqa: E402
from realestate import managed_browser             # noqa: E402

PR_EXE = str(Path.home() / ".cache/ms-playwright/chromium-1260/chrome-linux64/chrome")
PROD_EXE = str(Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")
AUDIT = Path.home() / ".hermes/logs/egressd_audit.jsonl"
URL = "https://www.sinyi.com.tw/buy/list/Taipei-city/103-zip"
WAIT_JS = "document.querySelectorAll('a[href*=\"/buy/house/\"]').length > 0"
WRAP = ('JSON.stringify({rows: JSON.parse(%s), fp: {ua: navigator.userAgent, '
        'brands: (navigator.userAgentData && navigator.userAgentData.brands) || null, '
        'webdriver: navigator.webdriver, hw: navigator.hardwareConcurrency, '
        'gl: (() => { try { const c=document.createElement("canvas");'
        'const g=c.getContext("webgl"); const d=g.getExtension("WEBGL_debug_renderer_info");'
        'return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : null } catch(e){return null}})()}})'
        % adapters.SCRAPE_JS)


def audit_delta(offset):
    events = []
    with open(AUDIT, "rb") as f:
        f.seek(offset)
        for line in f.read().decode().splitlines():
            if line.strip():
                e = json.loads(line)
                if e.get("bucket") == "bsinyi":
                    events.append(e)
    tally, errs = {}, {}
    for e in events:
        tally[e.get("event", "?")] = tally.get(e.get("event", "?"), 0) + 1
        if e.get("error"):
            errs[e["error"]] = errs.get(e["error"], 0) + 1
    return tally, errs


def run_leg(name, exe):
    offset = AUDIT.stat().st_size
    managed_browser._chromium_exe = lambda: exe
    t0 = time.time()
    res = {"leg": name, "exe": Path(exe).parent.parent.name}
    try:
        out = managed_browser.render(URL, js=WRAP, wait_js=WAIT_JS,
                                     settle_s=1.5, user_agent=adapters.UA)
        data = json.loads(out) if isinstance(out, str) else out
        res.update(ok=True, rows=len(data.get("rows", [])), fp=data.get("fp"))
    except Exception as e:
        res.update(ok=False, err=f"{type(e).__name__}: {str(e)[:280]}")
    res["elapsed_s"] = round(time.time() - t0, 1)
    time.sleep(2)
    tally, errs = audit_delta(offset)
    res["audit"] = tally
    res["audit_errors"] = errs
    return res


if __name__ == "__main__":
    a = run_leg("A_prod_chromium1259", PROD_EXE)
    report = {"ts": time.strftime("%F %T"), "url": URL, "legs": [a]}
    if a.get("ok"):
        time.sleep(12)                             # 人型間隔（桶節拍另計）
        b = run_leg("B_patchright_chromium1260", PR_EXE)
        report["legs"].append(b)
    else:
        report["stop_rule"] = "leg A failed → leg B not run（環境因素未排除不疊量）"
    out = Path(__file__).with_name("ab_result.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
