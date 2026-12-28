"""591 解標單頁探測（12-23 晨間 checklist 步驟 3 的執行體）。

只發 1 筆：bff-house v1 sale/list 第 1 頁（全價帶、台北市 regionid=1），
經 EgressClient 正常領證∕歸證（403 會計入 b591 forbidden 熔斷窗——設計如此）。
退出碼：0＝200 解標；2＝403 仍在標記期；3＝其他錯誤（deny/網路/非403）。
用法：~/Rebuild202612/hermes-egressd/.venv/bin/python probe_591_flag.py
"""
import sys
import time

sys.path.insert(0, "/home/kevin/Rebuild202612/hermes-egressd")
sys.path.insert(0, "/home/kevin/Rebuild202612/hermes-realestate-core")

from egressd_client import EgressClient                      # noqa: E402
from realestate.adapters import H591                         # noqa: E402
from realestate.egressd_port import EgressdPort              # noqa: E402

SOCK = "/run/user/1000/hermes-egressd/egressd.sock"

client = EgressClient(SOCK, default_trace_id=f"probe-{time.strftime('%m%d-%H%M')}")
port = EgressdPort(client, source="591")
try:
    r = port.get(
        "https://bff-house.591.com.tw/v1/web/sale/list",
        params={"type": 2, "category": 1, "regionid": 1,
                "firstRow": 0, "shType": "list", "sort": 1},
        headers={**H591, "Referer": "https://sale.591.com.tw/"})
    n = len((r.json().get("data") or {}).get("house_list") or [])
    print(f"CLEAN http={r.status_code} rows={n}")
    sys.exit(0)
except Exception as e:                                    # noqa: BLE001
    s = repr(e)
    reason = getattr(e, "reason", "") or ""
    if reason in ("breaker_open", "daily_budget", "daemon_shutdown") or \
            any(k in s for k in ("breaker_open", "daily_budget")):
        print(f"BLOCKED_BY_L0 {s}")              # L0 自我保護中，非解標訊號
        sys.exit(4)
    if "http_403" in s or "403" in s:
        print(f"FLAGGED {s}")
        sys.exit(2)
    print(f"OTHER {s}")
    sys.exit(3)
