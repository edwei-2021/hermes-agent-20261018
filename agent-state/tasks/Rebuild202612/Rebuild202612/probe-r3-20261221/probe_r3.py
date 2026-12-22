# R3 real-Chromium probe (post-fix): page_unit=False must never emit page
# phases even with diagnostics ON and the bucket switched to unit: page.
# Contrast run: same wiring with page_unit=True must open pages. Loopback only.
import asyncio, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path.home() / "Rebuild202612/hermes-egressd"
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "tests"))
os.chdir(REPO)

from conftest import DaemonCtl, base_policy  # noqa: E402
from egressd_sidecar.governor import UnixGovernor  # noqa: E402
from egressd_sidecar.proxy import AuthenticatedProxy, SessionRegistry  # noqa: E402
from egressd_sidecar.ledger import PairingLedger  # noqa: E402
from egressd_sidecar.browser_gate import BrowserGate  # noqa: E402
from egressd_sidecar.cdp import ManagedBrowser  # noqa: E402
import test_sidecar_browser as TB  # noqa: E402
from egressd_sidecar import pageunit_classifier as PC  # noqa: E402

HITS: list[str] = []
_LOCK = threading.Lock()

PAGE = {"unit": "page", "rate_per_min": 60, "burst": 5, "concurrency": 2,
        "daily": 100, "page_hard_cap": 8, "child_inflight_cap": 2,
        "page_lease_s": 30, "max_page_waiters": 4, "protected": False}

MAIN_HTML = (b'<html><body>main<img src="/img1"><script src="/js1">'
             b'</script></body></html>')


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b""):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        with _LOCK:
            HITS.append(path)
        if path == "/main":
            return self._send(200, MAIN_HTML)
        return self._send(200, b"//x")


_orig_classify = PC.Classify = PC.Classifier.classify
DECISIONS: dict[str, list] = {"gate_off": [], "gate_on": []}
MODE = {"cur": "gate_off"}


def traced(self, sid, event, *, bucket, page_enabled):
    d = _orig_classify(self, sid, event, bucket=bucket,
                       page_enabled=page_enabled)
    req = event.get("request") or {}
    DECISIONS[MODE["cur"]].append({"url": req.get("url", "?")[-14:],
                                   "rtype": event.get("resourceType"),
                                   "phase": d.phase})
    return d


PC.Classifier.classify = traced


async def run_case(tag, site_port, tmp, page_unit):
    MODE["cur"] = tag
    DECISIONS[tag] = []
    Path(tmp).mkdir(parents=True, exist_ok=True)
    daemon = DaemonCtl(tmp, policy=base_policy(
        buckets={"bprobe": PAGE},
        domains={"127.0.0.1": "bprobe", "localhost": "bprobe"}), name=tag)
    gov = UnixGovernor(daemon.sock)
    registry = SessionRegistry()
    proxy = AuthenticatedProxy(gov, registry, log=lambda ev, **f: None)
    px_port = await proxy.start(port=0)
    ledger = PairingLedger(gov)
    gate = BrowserGate(ledger)
    events: list[str] = []
    mb = await ManagedBrowser.launch(
        gate, registry, px_port, executable=TB.chromium_exe(),
        page_unit=page_unit,
        log=lambda ev, **f: None,
        on_event=lambda e: events.append(e.get("method", "")))
    U = lambda p: f"http://127.0.0.1:{site_port}{p}"
    try:
        await mb.new_context("ctxR")
        tid = (await mb.new_page("ctxR"))["targetId"]
        await mb.navigate(tid, U("/main"), timeout=15)
        await asyncio.sleep(1.5)
        await mb.navigate(tid, U("/main"), timeout=15)   # reload path too
        await asyncio.sleep(1.5)
        await mb.close_context("ctxR", reason="probe_done")
        await asyncio.sleep(0.5)
        state = gov._rpc_sync("state", {"bucket": "bprobe"}, 15)
    finally:
        await mb.close()
        daemon.proc.terminate()
        try:
            daemon.proc.wait(timeout=8)
        except Exception:
            pass
    phases = [d["phase"] for d in DECISIONS[tag]]
    return {
        "case": tag,
        "page_unit_arg": page_unit,
        "decisions": DECISIONS[tag],
        "phases": sorted(set(phases)),
        "frameNavigated_seen": sum(
            1 for m in events if m == "Page.frameNavigated"),
        "diagnostics": mb.diagnostic_status(),
        "pages_open_after": state.get("pages_open"),
        "acquired": state["counters"]["acquired"],
        "completed": state["counters"]["completed"],
        "denied": state["counters"].get("denied", 0),
        "server_hits": len(HITS),
    }


async def main():
    tmp = Path(os.environ.get("PROBE_TMP", "."))
    site = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    port = site.server_address[1]
    r_off = await run_case("gate_off", port, tmp / "off", False)
    h_after_off = len(HITS)
    r_on = await run_case("gate_on", port, tmp / "on", True)
    r_off["server_hits"] = h_after_off
    r_on["server_hits"] = len(HITS) - h_after_off

    checks = []
    checks.append(("gate_off: no page phases in classifier",
                   all(p in ("per_request",) for p in
                       [d["phase"] for d in r_off["decisions"]])))
    checks.append(("gate_off: Page.frameNavigated WAS seen (precondition active)",
                   r_off["frameNavigated_seen"] > 0))
    checks.append(("gate_off: no diagnostics enable failures",
                   r_off["diagnostics"]["enable_failures"] == 0))
    checks.append(("gate_off: daemon never opened a page",
                   r_off["pages_open_after"] == 0))
    checks.append(("gate_off: all granted requests settled",
                   r_off["acquired"] == r_off["completed"]
                   and r_off["denied"] == 0 and r_off["server_hits"] >= 3))
    checks.append(("gate_on: page phases DID appear (control)",
                   any(p.startswith("page") for p in
                       [d["phase"] for d in r_on["decisions"]])))
    out = {"results": [r_off, r_on], "checks": [
        {"name": n, "ok": bool(ok)} for n, ok in checks]}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(0 if all(ok for _, ok in checks) else 1)


asyncio.run(main())
