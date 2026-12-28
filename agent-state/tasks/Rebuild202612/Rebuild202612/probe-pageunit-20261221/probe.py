# Loopback Chromium page-unit probe (7 scenarios) against merged main f4d3ebf
import asyncio, contextlib, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path.home() / "Rebuild202612/hermes-egressd"
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "tests"))
os.chdir(REPO)

import conftest  # noqa: E402
from conftest import DaemonCtl, base_policy  # noqa: E402
from egressd_sidecar.governor import UnixGovernor  # noqa: E402
from egressd_sidecar.proxy import AuthenticatedProxy, SessionRegistry  # noqa: E402
from egressd_sidecar.ledger import PairingLedger  # noqa: E402
from egressd_sidecar.browser_gate import BrowserGate  # noqa: E402
from egressd_sidecar.cdp import ManagedBrowser  # noqa: E402
import test_sidecar_browser as TB  # noqa: E402

HITS: list[str] = []
_LOCK = threading.Lock()

PAGE = {"unit": "page", "rate_per_min": 60, "burst": 5, "concurrency": 2,
        "daily": 100, "page_hard_cap": 8, "child_inflight_cap": 2,
        "page_lease_s": 30, "max_page_waiters": 4, "protected": False}

MAIN_HTML = (b'<html><body>main'
             b'<img src="/img1"><script src="/js1"></script>'
             b'<script>setTimeout(function(){var i=document.createElement("img");'
             b'i.src="/img2";document.body.appendChild(i);},1200);</script>'
             b'</body></html>')


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", extra=b""):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for line in extra.splitlines():
            self.send_header(*line.decode().split(": ", 1))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        with _LOCK:
            HITS.append(path)
        if path == "/main":
            return self._send(200, MAIN_HTML)
        if path in ("/img1", "/js1", "/main2", "/final"):
            return self._send(200, b"//x")
        if path == "/img2":
            time.sleep(1.0)
            return self._send(200, b"//late")
        if path == "/r1":
            return self._send(302, extra=b"Location: /r2")
        if path == "/r2":
            return self._send(302, extra=b"Location: /final")
        if path == "/429":
            return self._send(429, b"rate limited")
        if path == "/popup":
            return self._send(200, b'<html><body>p<script>window.open("/main2");'
                              b'</script></body></html>')
        return self._send(200, b"ok")


async def main():
    tmp = Path(os.environ.get("PROBE_TMP", "."))
    site = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    port = site.server_address[1]
    policy = base_policy(buckets={"bprobe": PAGE},
                         domains={"127.0.0.1": "bprobe", "localhost": "bprobe"})
    daemon = DaemonCtl(tmp, policy=policy, name="probe")
    gov = UnixGovernor(daemon.sock)
    registry = SessionRegistry()
    proxy = AuthenticatedProxy(gov, registry, log=lambda ev, **f: None)
    px_port = await proxy.start(port=0)
    ledger = PairingLedger(gov)
    gate = BrowserGate(ledger)
    sidelog: list[tuple] = []
    mb = await ManagedBrowser.launch(
        gate, registry, px_port, executable=TB.chromium_exe(),
        log=lambda ev, **f: sidelog.append((ev, f)))
    # launch() lacks page_unit passthrough (finding F1) -> set before any attach
    mb.page_unit = True
    from egressd_sidecar import pageunit_classifier as PC
    DECISIONS: list[dict] = []
    _orig_classify = PC.Classifier.classify

    def traced(self, sid, event, *, bucket, page_enabled):
        d = _orig_classify(self, sid, event, bucket=bucket,
                           page_enabled=page_enabled)
        req = event.get("request") or {}
        DECISIONS.append({"url": req.get("url", "?")[-28:],
                          "rtype": event.get("resourceType"),
                          "phase": d.phase, "reason": d.reason,
                          "page": (d.page_id or "")[:6]})
        return d
    PC.Classifier.classify = traced

    U = lambda p: f"http://127.0.0.1:{port}{p}"
    report, notes = [], []

    async def st():
        return await gov._rpc("state", {"bucket": "bprobe"}, 15)

    async def settle(timeout=20.0):
        deadline = time.monotonic() + timeout
        while True:
            s = await st()
            if s["counters"]["acquired"] == s["counters"]["completed"]:
                return s
            if time.monotonic() >= deadline:
                return s
            await asyncio.sleep(0.25)

    async def phase(name, fn, expect_pages):
        b0 = await st()
        h0 = len(HITS)
        await fn()
        s1 = await settle()
        s2 = await st()
        d_tok = s2["tokens"] - b0["tokens"]
        d_daily = s2["daily"]["used"] - b0["daily"]["used"]
        rec = {"scenario": name, "tokens_used": round(-d_tok, 3),
               "daily_requests": d_daily, "server_hits": len(HITS) - h0,
               "pages_open_after": s2.get("pages_open"),
               "acquired": s2["counters"]["acquired"],
               "completed": s2["counters"]["completed"],
               "expected_pages": expect_pages,
               "page_ok": abs(-d_tok - expect_pages) < 0.01}
        report.append(rec)

    tid = None

    async def s1():
        nonlocal tid
        await mb.new_context("ctxP")
        tid = (await mb.new_page("ctxP"))["targetId"]
        await mb.navigate(tid, U("/main"), timeout=15)
        await asyncio.sleep(2.6)  # delayed child lands inside same page

    async def s2():
        await mb.navigate(tid, U("/main"), timeout=15)
        await asyncio.sleep(2.6)

    async def s3():
        await mb.navigate(tid, U("/r1"), timeout=15)

    async def s4():
        with contextlib.suppress(Exception):
            await mb.navigate(tid, U("/429"), timeout=15)

    async def s5():
        await mb.navigate(tid, U("/popup"), timeout=15)
        await asyncio.sleep(1.5)

    async def s6():
        await mb.close_context("ctxP", reason="probe_done")

    await phase("S1 main+children(img,js,delayed img)", s1, 1)
    await phase("S2 repeat same URL (same target)", s2, 1)
    await phase("S3 redirect r1->r2->final", s3, 1)
    await phase("S4 main doc 429", s4, 1)
    await phase("S5 popup (parent+opened)", s5, 2)
    await phase("S6 close all pages", s6, 0)

    notes.append({"diagnostic_status": mb.diagnostic_status()})
    # state must be read while the daemon is still alive (RUN #4 fix:
    # reading after terminate() raced the socket teardown).
    final = gov._rpc_sync("state", {"bucket": "bprobe"}, 15)
    await mb.close()
    await proxy.close()
    daemon.proc.terminate()
    with contextlib.suppress(Exception):
        daemon.proc.wait(timeout=8)
    site.shutdown(); site.server_close()

    journal = sorted(tmp.glob("*.jsonl"))
    ev_counts: dict[str, int] = {}
    for jf in journal:
        for line in open(jf):
            try:
                m = json.loads(line).get("method") or json.loads(line).get("event")
            except Exception:
                continue
            if m:
                ev_counts[str(m)] = ev_counts.get(str(m), 0) + 1
    print(json.dumps({"scenarios": report,
                      "decisions": DECISIONS,
                      "final_state": {k: final.get(k) for k in
                                      ("tokens", "pages_open", "counters", "daily")},
                      "journal_events": ev_counts,
                      "notes": notes,
                      "hits_tail": HITS[-20:]}, ensure_ascii=False, indent=1))


asyncio.run(main())
