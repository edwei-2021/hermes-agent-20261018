#!/usr/bin/env python3
# Probe A: page_open RPC against live daemon — no browser, zero egress.
import json
import socket
import sys

SOCK = "/run/user/1000/hermes-egressd/egressd.sock"


def rpc(method, params, timeout=25):
    req = json.dumps({"id": 1, "method": method, "params": params}) + "\n"
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(SOCK)
    s.sendall(req.encode())
    buf = b""
    while b"\n" not in buf:
        c = s.recv(65536)
        if not c:
            break
        buf += c
    s.close()
    return json.loads(buf.split(b"\n", 1)[0])


def mask(d):
    if isinstance(d, dict):
        return {k: (str(v)[:6] + "…") if k == "page_capability" and v else mask(v)
                for k, v in d.items()}
    return d


results = []
for tag, extra in (("undeclared", {}), ("float", {"egress": "float"})):
    p = {"bucket": "bsinyi", "op": "scrape", "trace_id": f"probe-pr-{tag}",
         "timeout_s": 10, "host": "www.sinyi.com.tw",
         "phase": "page_open", "context_id": "probe-eval",
         "top_target_id": f"probe-{tag}"}
    p.update(extra)
    r = rpc("acquire", p)
    results.append((tag, r))
    print(tag, json.dumps(mask(r), ensure_ascii=False)[:400])
    res = r.get("result") or {}
    pid, cap = res.get("page_id"), res.get("page_capability")
    if pid and cap:
        # subresource acquire under this page (phase page_subresource)
        sp = {"bucket": "bsinyi", "op": "asset", "trace_id": f"probe-pr-{tag}-sub",
              "timeout_s": 10, "host": "www.sinyi.com.tw",
              "phase": "page_subresource", "context_id": "probe-eval",
              "page_id": pid, "page_capability": cap}
        sp.update(extra)
        print(tag, "sub:", json.dumps(mask(rpc("acquire", sp)), ensure_ascii=False)[:300])
        # clean close the page so we don't leave leases dangling
        cp = {"bucket": "bsinyi", "action": "close", "page_id": pid,
              "page_capability": cap}
        cp.update(extra)
        print(tag, "close:", json.dumps(rpc("page_control", cp), ensure_ascii=False)[:200])
    else:
        print(tag, "!! grant missing page_id/capability:", list(res.keys()))
