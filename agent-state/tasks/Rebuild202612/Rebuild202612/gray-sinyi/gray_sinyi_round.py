# G2' gray round: real Sinyi crawl through page-unit billing (Ed order 12-21)
"""G2′ 灰度一轮：真站信義爬蟲內容經頁次計價出口（Ed 12-21 令）。

內容＝每日信義爬蟲的真實工作負載：出售清單頁（zip 103 大同）＋細節頁數張。
只驗計價∕對帳，不寫 datacore 池（池∕口徑歸屬另裁）。
桶 bsinyi 政策已切 unit: page，本腳本以 EGRESSD_PAGE_UNIT=1 表態，
對帳三個數：
  1. pages_open ≈ 實際看過的頁數（清單＋細節）
  2. acquired/daily 消耗（誠實記每張證；速率令牌只按頁扣）
  3. 有無異常 deny／page_hard_cap／page_degraded
"""
import json
import os
import sys
import time
from pathlib import Path

CORE = Path.home() / "Rebuild202612/hermes-realestate-core"
sys.path.insert(0, str(CORE))
os.environ.setdefault("HERMES_EGRESSD_REPO",
                      str(Path.home() / "Rebuild202612/hermes-egressd"))
os.environ["EGRESSD_PAGE_UNIT"] = "1"          # 客戶端表態（雙閘另一半）
os.environ["EGRESSD_BLOCK_MEDIA"] = "1"        # 圖片/字型/影音不出門（Ed 12-21 准）

from realestate import adapters                 # noqa: E402
from realestate.managed_browser import render   # noqa: E402

AUDIT = Path.home() / ".hermes/logs/egressd_audit.jsonl"
SOCK = "/run/user/1000/hermes-egressd/egressd.sock"
OUT = Path(__file__).resolve().parent
N_DETAIL = int(os.environ.get("GRAY_DETAIL", "4"))


def gov_state():
    sys.path.insert(0, os.environ["HERMES_EGRESSD_REPO"])
    from egressd_sidecar.governor import UnixGovernor
    g = UnixGovernor(SOCK)
    return g._rpc_sync("state", {"bucket": "bsinyi"}, 15)


def audit_lines(offset):
    with open(AUDIT, "rb") as f:
        f.seek(offset)
        data = f.read()
    return [json.loads(x) for x in data.decode().splitlines() if x.strip()]


def main():
    offset = AUDIT.stat().st_size
    before = gov_state()
    t0 = time.time()
    pages, errors = [], []

    # --- 清單頁（受管瀏覽器渲染＝1 頁次，重子資源 SPA）---
    rows = []
    try:
        for row in adapters.rows_sinyi_sale(None, zip3="103", max_pages=1):
            rows.append(row)
    except adapters.Capped:
        pass                                   # 上限即正常收線
    except Exception as e:
        errors.append({"stage": "list", "err": type(e).__name__,
                       "msg": str(e)[:300]})
    pages.append({"kind": "list", "rows": len(rows)})

    # --- 細節頁（每日爬蟲真實內容：逐張開細節）---
    detail_js = "JSON.stringify({t: document.title, u: location.href})"
    for r in rows[:N_DETAIL]:
        url = r.get("url") or ""
        code = r.get("pk", "?")
        try:
            out = render(url, js=detail_js, settle_s=2.0,
                         user_agent=adapters.UA)
            title = json.loads(out).get("t", "") if isinstance(out, str) else ""
            pages.append({"kind": "detail", "code": str(code),
                          "title": title[:80]})
        except Exception as e:
            errors.append({"stage": f"detail:{code}", "err": type(e).__name__,
                           "msg": str(e)[:300]})
            pages.append({"kind": "detail", "code": str(code),
                          "err": type(e).__name__})
        time.sleep(8)                          # 節流：舊鏈 delay 5,9 同源

    time.sleep(2)
    events = audit_lines(offset)
    after = gov_state()

    bs = [e for e in events if e.get("bucket") == "bsinyi"]
    by_event = {}
    for e in bs:
        by_event[e.get("event", "?")] = by_event.get(e.get("event", "?"), 0) + 1
    report = {
        "ts": time.strftime("%F %T"),
        "elapsed_s": round(time.time() - t0, 1),
        "pages_requested": {"list": 1, "detail": min(N_DETAIL, len(rows))},
        "pages_done": pages,
        "errors": errors,
        "audit_bsinyi_events": by_event,
        "audit_samples": bs[:8] + bs[-8:],
        "gov_before": before,
        "gov_after": after,
    }
    (OUT / "rows.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows),
        encoding="utf-8")
    (OUT / "billing.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("elapsed_s", "pages_requested", "errors",
                       "audit_bsinyi_events")}, ensure_ascii=False, indent=1))
    print("gov_after:", json.dumps(after, ensure_ascii=False)[:900])


if __name__ == "__main__":
    main()
