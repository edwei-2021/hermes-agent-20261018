# Phase 0: patchright chromium through managed sidecar against loopback fixture
"""零外連整合閘：patchright 打補丁 chromium 能否走受管 sidecar 全鏈路。
桶＝smoke_loopback（政策在册 127.0.0.1），不碰任何外站。"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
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

FIXTURE = """<!doctype html><html><body>
<div class="list-item"><a href="/buy/house/AAA111">臺北市大同區 A 1,234萬</a></div>
<div class="list-item"><a href="/buy/house/BBB222">臺北市大同區 B 2,345萬</a></div>
<div class="list-item"><a href="/buy/house/CCC333">臺北市大同區 C 3,456萬</a></div>
</body></html>"""


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = FIXTURE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def run_leg(name, exe):
    managed_browser._chromium_exe = lambda: exe
    t0 = time.time()
    try:
        out = managed_browser.render(
            f"http://127.0.0.1:{srv.server_address[1]}/", js=adapters.SCRAPE_JS,
            settle_s=1.0, user_agent=adapters.UA, timeout_s=30)
        rows = json.loads(out) if isinstance(out, str) else out
        return {"leg": name, "ok": True, "rows": len(rows),
                "codes": [r[0] for r in rows], "elapsed_s": round(time.time()-t0, 1)}
    except Exception as e:
        return {"leg": name, "ok": False, "err": f"{type(e).__name__}: {str(e)[:250]}",
                "elapsed_s": round(time.time()-t0, 1)}


if __name__ == "__main__":
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    results = [run_leg("A_prod_chromium1259", PROD_EXE),
               run_leg("B_patchright_chromium1260", PR_EXE)]
    srv.shutdown()
    print(json.dumps(results, ensure_ascii=False, indent=1))
