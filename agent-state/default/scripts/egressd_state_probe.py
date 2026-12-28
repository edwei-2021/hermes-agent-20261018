# Raw line-delimited-JSON RPC probe for egressd (protocol per egressd_client._rpc).
import socket, json, sys

path = "/run/user/1000/hermes-egressd/egressd.sock"
method = sys.argv[1] if len(sys.argv) > 1 else "state"
payload = (json.dumps({"id": 1, "method": method, "params": {}}) + "\n").encode()
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(5)
s.connect(path)
s.sendall(payload)
buf = b""
while not buf.endswith(b"\n"):
    c = s.recv(65536)
    if not c:
        break
    buf += c
s.close()
d = json.loads(buf)
if d.get("error"):
    print("ERROR:", d["error"])
    sys.exit(1)
r = d["result"]
if method == "state":
    tot_pages = sum((b.get("pages_open") or 0) for b in r.values()
                    if isinstance(b, dict))
    tot_out = sum(len(b.get("outstanding") or []) for b in r.values()
                  if isinstance(b, dict))
    brk = [k for k, b in r.items()
           if isinstance(b, dict) and (b.get("breaker") or {}).get("open")]
    print("buckets:", len(r), "| total pages_open:", tot_pages,
          "| total outstanding:", tot_out, "| breakers open:", brk)
else:
    print(json.dumps(r, ensure_ascii=False)[:800])
