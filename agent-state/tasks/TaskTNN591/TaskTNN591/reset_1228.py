import sys, json
sys.path.insert(0, "/home/kevin/Rebuild202612/hermes-egressd")
from egressd_client import EgressAdminClient

SOCK = "/run/user/1000/hermes-egressd/egressd.sock.admin"
admin = EgressAdminClient(SOCK)
for egr in ("float", "local"):
    b = f"b591@{egr}" if egr != "local" else "b591"
print("— reset 前 —")
st = admin.health()
print(json.dumps(st, ensure_ascii=False)[:300])
r = admin.breaker_reset("b591", reason="Ed 12-28 令：新IP 118.166.104.197 復启（本機＝float 現出口）",
                        egress="float")
print("reset float ->", json.dumps(r, ensure_ascii=False)[:200])
try:
    r2 = admin.breaker_reset("b591", reason="Ed 12-28 令：随 float 同批复启", egress="local")
    print("reset local ->", json.dumps(r2, ensure_ascii=False)[:200])
except Exception as e:
    print("reset local ->", e)
