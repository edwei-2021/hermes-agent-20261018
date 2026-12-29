# 新IP單點探測：與生產路徑三同（同 URL/API、同頭、同 b591@float 軌）
import os, sys, time
os.environ["HERMES_EGRESS"] = "float"
_ROOT = "/home/kevin/Rebuild202612/hermes-realestate-core"
for p in (_ROOT, _ROOT + "/../hermes-datacore", "/home/kevin/Rebuild202612/hermes-egressd"):
    sys.path.insert(0, p)
from egressd_client import EgressClient
from realestate.egressd_port import EgressdPort
from realestate import adapters
from realestate.pause import is_pause_class

client = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                      default_trace_id="probe-newip-sale-1228")
port = EgressdPort(client, source="591")
t0 = time.time()
try:
    rows = list(adapters.rows_sale_591(port, regionid=15, price=None, max_pages=1, city="台南市"))
    print(f"PROBE-OK rows={len(rows)} elapsed={time.time()-t0:.1f}s")
except Exception as e:
    msg = f"{type(e).__name__}: {e}"
    print(("PROBE-PAUSE " if is_pause_class(msg) else "PROBE-SOFT ") + msg[:220])
finally:
    client.close()
