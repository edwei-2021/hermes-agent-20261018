#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_v29_detail（離線假件，零外連、零真 state）：
驗證 phone_591_sale.detail()：
1) URL 清單讀取與 pk 斷點跳過
2) raw gz_b64 雙存可還原
3) 批次交付檔 detail-*.jsonl.gz 產出與 done 點同步
4) RUN_CAP 到數收工（用 cap=2 觸發）
5) deadline 到點收工（用過去時刻觸發）
"""
import base64
import gzip
import io
import json
import os
import sys
import tempfile
import contextlib
from datetime import datetime, timedelta
from pathlib import Path

D = Path(tempfile.mkdtemp(prefix="v29d_"))
os.environ["PHONE591_STATE"] = str(D / "state")
os.environ["PHONE591_OUT"] = str(D / "out")
os.environ["PHONE591_DEVICE"] = "unittest"
os.environ["PHONE591_RUN_CAP"] = "2"          # 本輪上限 2 頁
os.environ["PHONE591_NO_TG"] = "1"            # 不真發 TG（report 走檔）
os.environ["PHONE591_PACE_MIN"] = "0"
os.environ["PHONE591_PACE_MAX"] = "0"
os.environ["PHONE591_QUIET_START"] = "0"
os.environ["PHONE591_QUIET_END"] = "0"

sys.path.insert(0, str(Path(__file__).parent))
import phone_591_sale as m  # noqa: E402
m.RUN_CAP = 2  # RUN_CAP 有安全下限鉗制（200–350），測試直接覆寫常數

# 假件：零外連、零 TG、節奏歸零（v27 起 pace 為類人常數，測試須假件）
m.bot_send = lambda *a, **k: True
m.egress_ip = lambda: "TEST-IP"
m.time.sleep = lambda s: None
N = [0]

def fake_get(url, headers=None, attempts=2):
    N[0] += 1
    html = f"<html><body>假詳情頁 {url}</body></html>" * 3000
    return 200, html.encode()

m._get_hard = fake_get

urls_file = D / "urls.txt"
urls = ["https://rent.591.com.tw/detail/1-48168691?sort=areaasc",
        "https://rent.591.com.tw/detail/1-47440242?sort=areaasc",
        "https://rent.591.com.tw/detail/1-48168147",
        "https://rent.591.com.tw/detail/1-43033405"]
urls_file.write_text("\n".join(urls) + "\n", encoding="utf-8")
os.environ["PHONE591_URLS_FILE"] = str(urls_file)

fail = []

def check(name, cond):
    print(("✓ " if cond else "✗ ") + name)
    if not cond:
        fail.append(name)

# --- 輪 1：cap=2 → 抓 2 頁收工（batch<25 → 收尾 flush 1 批）---
os.environ.pop("PHONE591_DEADLINE", None)
r1 = m.detail()
check("輪1 ok=2 cap收工", r1["ok"] == 2 and r1["stopped"] == "cap")
outs = sorted(Path(os.environ["PHONE591_OUT"]).glob("detail-unittest-*.jsonl.gz"))
check("輪1 交付檔 1 份", len(outs) == 1)
rows = [json.loads(l, strict=False)
        for l in gzip.decompress(outs[0].read_bytes()).decode().split("\n") if l.strip()]
check("輪1 內含 2 件", len(rows) == 2)
raw = gzip.decompress(base64.b64decode(rows[0]["gz_b64"])).decode()
check("raw 可還原且含 URL", urls[0].split("?")[0] in raw and len(raw) > 20000)
check("pk 正確", rows[0]["pk"] == "48168691")
donef = Path(os.environ["PHONE591_STATE"]) / "detail_done.jsonl"
dones = [json.loads(l, strict=False)["pk"]
         for l in donef.read_text().split("\n") if l.strip()]
check("done 點 2 筆同步", dones == ["48168691", "47440242"])

# --- 輪 2：done 跳過前 2 → 剩 2 件；cap=2 再收 ---
r2 = m.detail()
check("輪2 斷點續抓 2 件", r2["ok"] == 2 and N[0] == 4)
dones = [json.loads(l, strict=False)["pk"]
         for l in donef.read_text().split("\n") if l.strip()]
check("done 點累計 4 筆", len(dones) == 4)

# --- 輪 3：全完成 → all_done ---
r3 = m.detail()
check("輪3 all_done 零外連", r3.get("skipped") == "all_done" and N[0] == 4)

# --- 輪 4：deadline 設在過去 → 0 頁收尾 ---
for f in donef.read_text().split("\n"):
    pass
donef.unlink()  # 清斷點測 deadline
past = (datetime.now() - timedelta(minutes=5)).strftime("%H%M")
os.environ["PHONE591_DEADLINE"] = past
r4 = m.detail()
check("輪4 deadline 到點 0 頁", r4["stopped"] == "deadline" and r4["ok"] == 0)

# --- 輪 5：熔斷中 → 不動 ---
donef.unlink(missing_ok=True)
st = m.load_state()
st["breaker_until"] = m.now_h() + 24   # now_h 為 epoch 制
m.save_state(st)
r5 = m.detail()
check("輪5 熔斷拒動", r5.get("skipped") == "breaker")

# --- pk 解析 ---
check("pk: sort query", m._pk_from_url("https://rent.591.com.tw/detail/1-48168691?sort=priceasc") == "48168691")
check("pk: .html", m._pk_from_url("https://sale.591.com.tw/home/house/detail/2/21226511.html") == "21226511")
check("pk: bare", m._pk_from_url("https://rent.591.com.tw/detail/1-43033405") == "43033405")

print("=" * 40)
print("FAIL:", fail if fail else "無（全綠）")
sys.exit(1 if fail else 0)
