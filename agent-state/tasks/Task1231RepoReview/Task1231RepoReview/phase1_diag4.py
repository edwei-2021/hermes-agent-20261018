# Phase 1 diag4: 站方到底回了什麼 — 直接探 status/HTML，不靠 wait_js
"""page 模式已上線（#30），A 腿仍 128s 未完成。此腳本繞開 render 的
wait 邏輯：navigate(45s) 後無論成敗，先抓 responseStatus/title/body/rows
再收頁。A(1259)/B(1260 patchright) 各 1 頁，同 IP 同鏈，只換瀏覽器本體。"""
import asyncio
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

from realestate import adapters                     # noqa: E402
from realestate import managed_browser              # noqa: E402

PR_EXE = str(Path.home() / ".cache/ms-playwright/chromium-1260/chrome-linux64/chrome")
PROD_EXE = str(Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")
URL = os.environ.get("PROBE_URL", "https://www.sinyi.com.tw/buy/list/Taipei-city/103-zip")

DIAG_JS = """JSON.stringify({
  readyState: document.readyState,
  respStatus: (performance.getEntriesByType('navigation')[0]||{}).responseStatus ?? null,
  finalUrl: location.href,
  title: document.title.slice(0,120),
  bodyLen: (document.body && document.body.innerText.length) || 0,
  htmlLen: document.documentElement.outerHTML.length,
  houseAnchors: document.querySelectorAll('a[href*="/buy/house/"]').length,
  allAnchors: document.querySelectorAll('a').length,
  head: (document.body ? document.body.innerText : '').replace(/\\s+/g,' ').slice(0,260)
})"""


async def probe(name, exe):
    (BrowserGate, ManagedBrowser, UnixGovernor, PairingLedger,
     AuthenticatedProxy, SessionRegistry) = managed_browser._load_sidecar()
    gov = UnixGovernor("/run/user/1000/hermes-egressd/egressd.sock")
    registry = SessionRegistry()
    proxy = AuthenticatedProxy(gov, registry)
    px = await proxy.start(port=0)
    ledger = PairingLedger(gov)
    out = {"leg": name, "exe": Path(exe).parent.parent.name}
    t0 = time.time()
    mb = None
    try:
        mb = await ManagedBrowser.launch(
            BrowserGate(ledger), registry, px, executable=exe,
            extra_args=[f"--user-agent={adapters.UA}"],
            page_unit=True, block_resource_types=("Image", "Font", "Media"),
            log=lambda *a, **k: print("[MB]", time.strftime("%H:%M:%S"),
                                      *a, k, flush=True))
        await mb.new_context("diag4")
        tid = (await mb.new_page("diag4"))["targetId"]
        r = await mb.navigate(tid, URL, timeout=45)
        out["nav_error"] = r.get("errorText") or None
        await asyncio.sleep(3)                     # 讓 JS 側有時間補渲染
        out["diag"] = json.loads(await mb.evaluate(tid, DIAG_JS))
    except Exception as e:
        import traceback
        out["err"] = f"{type(e).__name__}: {str(e)[:240]}"
        out["tb"] = traceback.format_exc()[-1200:]
    finally:
        out["elapsed_s"] = round(time.time() - t0, 1)
        if mb is not None:
            try:
                await mb.close()
            except Exception as e:
                out["close_err"] = str(e)[:120]
    return out


if __name__ == "__main__":
    legs = os.environ.get("LEGS", "AB")
    a = b = None
    if "A" in legs:
        a = asyncio.run(probe("A_prod_1259", PROD_EXE))
        print(json.dumps(a, ensure_ascii=False, indent=1), flush=True)
    if "B" in legs and (a is None or "diag" in a):
        time.sleep(30)  # > page_open gap(8)+jitter(8)：避免 B 腿.Document 落在defer 15s窗外（12-31 教訓）
        b = asyncio.run(probe("B_patchright_1260", PR_EXE))
        print(json.dumps(b, ensure_ascii=False, indent=1), flush=True)
    Path(__file__).with_name("diag4_result.json").write_text(
        json.dumps({"ts": time.strftime("%F %T"), "legs": [x for x in (a, b) if x]},
                   ensure_ascii=False, indent=1), encoding="utf-8")
