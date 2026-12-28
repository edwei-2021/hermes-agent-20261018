#!/usr/bin/env python3
"""egressd RPC 探測器：單行 JSON over AF_UNIX（非 HTTP）。

用法：egressd_state_probe.py [method]   （預設 state）
state 摘要輸出逐字格式（drain 判據＝pages_open: 0 且 outstanding: 0 且 breakers open: []）：
  buckets: N | total pages_open: X | total outstanding: Y | breakers open: [...]
連不上 daemon∕回包異常＝非零 exit（可直接掛靜默 watchdog）。
政策 sha 不在 state 內：用 policy.load(path) 回 (policy, sha) 取 [1]。
"""
import json
import socket
import sys

SOCK = "/run/user/1000/hermes-egressd/egressd.sock"


def rpc(method, params=None, sock_path=SOCK, timeout=10):
    req = json.dumps({"id": 1, "method": method, "params": params or {}}) + "\n"
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(sock_path)
    s.sendall(req.encode())
    buf = b""
    while b"\n" not in buf:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return json.loads(buf.split(b"\n", 1)[0])


def main():
    method = sys.argv[1] if len(sys.argv) > 1 else "state"
    try:
        resp = rpc(method)
    except Exception as e:  # noqa: BLE001 - 探測器：任何失敗都要非零 exit
        print(f"egressd probe error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
    if "error" in resp:
        print(json.dumps(resp, ensure_ascii=False))
        sys.exit(2)
    if method == "state":
        data = resp.get("result", resp)
        buckets = data if isinstance(data, dict) else {}
        entries = [b for b in buckets.values() if isinstance(b, dict)]
        pages = sum(b.get("pages_open", 0) for b in entries)
        outstanding = sum(len(b.get("outstanding", []))
                      if isinstance(b.get("outstanding"), list)
                      else b.get("outstanding", 0) for b in entries)
        brk = [k for k, b in buckets.items()
               if isinstance(b, dict) and (b.get("breaker") or {}).get("open")]
        print(f"buckets: {len(buckets)} | total pages_open: {pages} "
              f"| total outstanding: {outstanding} | breakers open: {brk}")
    else:
        print(json.dumps(resp, ensure_ascii=False))


if __name__ == "__main__":
    main()
