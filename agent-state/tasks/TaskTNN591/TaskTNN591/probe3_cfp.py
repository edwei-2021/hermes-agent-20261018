# 生產路徑探測（Chrome 指紋版）：EgressClient+注入 session → EgressdPort → adapters
import os, sys, time
os.environ["HERMES_EGRESS"] = "float"
_ROOT = "/home/kevin/Rebuild202612/hermes-realestate-core"
for p in (_ROOT, _ROOT + "/../hermes-datacore", "/home/kevin/Rebuild202612/hermes-egressd"):
    sys.path.insert(0, p)
from curl_cffi import requests as cr
from egressd_client import EgressClient
from realestate.egressd_port import EgressdPort
from realestate import adapters
from realestate.pause import is_pause_class

pages = int(sys.argv[1]) if len(sys.argv) > 1 else 1
sess = cr.Session(impersonate="chrome")
client = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                      default_trace_id=f"probe-cfp-{pages}p-1228", session=sess)
port = EgressdPort(client, source="591")
t0 = time.time()
try:
    rows = list(adapters.rows_rent_591(port, regionid=15, max_pages=pages))
    print(f"PROBE-OK pages={pages} rows={len(rows)} elapsed={time.time()-t0:.1f}s")
except Exception as e:
    msg = f"{type(e).__name__}: {e}"
    print(("PROBE-PAUSE " if is_pause_class(msg) else "PROBE-SOFT ") + msg[:200])
finally:
    client.close()
