# 信義單點探測：生產軌三同（egressd b-sinyi、同詳情/列表路徑、完整真瀏覽器頭）
import os, sys, time
_ROOT = "/home/kevin/Rebuild202612/hermes-realestate-core"
for p in (_ROOT, _ROOT + "/../hermes-datacore", "/home/kevin/Rebuild202612/hermes-egressd"):
    sys.path.insert(0, p)
from egressd_client import EgressClient
from realestate.egressd_port import EgressdPort
from realestate import adapters
from realestate.pause import is_pause_class

client = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                      default_trace_id="probe-sinyi-1228")
port = EgressdPort(client, source="sinyi")
t0 = time.time()
try:
    rows = list(adapters.rows_sinyi_sale(port, city_slug="Tainan-city", max_pages=1))
    print(f"SINYI-OK rows={len(rows)} elapsed={time.time()-t0:.1f}s")
except Exception as e:
    msg = f"{type(e).__name__}: {e}"
    print(("SINYI-PAUSE " if is_pause_class(msg) else "SINYI-SOFT ") + msg[:200])
finally:
    client.close()
