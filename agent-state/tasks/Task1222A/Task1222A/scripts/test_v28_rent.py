#!/usr/bin/env python3
"""v28 租盤軌單元測試（純離線：假 env＋假 state＋假 http_get，零網路）。
驗收（Ed 12-31 令「台南 591 租盤全市」）：
 1) 租軌端點／表頭＝core rows_rent_591 正典（v3/web/rent/list、rent Referer＋Origin）
 2) trip_rows 租形（items/total）；缺鍵必 raise
 3) conv_row_rent 欄位契約（萬/月×10000、rent detail URL、tx_kind=rent）
 4) 端到端假掃：空頁跳頁續掃、page/firstRow 雙鍵、租參數不帶售鍵、
    citydone_rent 旗標與 off 帳 key 和售軌隔離
 5) 403 → 熔斷照常拉（租售同一套），不误標完成
 6) deliver 檔名 591rent-…、meta source=591-rent-<city>-all
 7) 售軌回歸：預設仍走 v1 sale、house_list 形、type!=2 拒收
 8) 收件端：591rent 入庫 rent:<pk> 鍵；與售同 pk 不碰撞
"""
import gzip
import importlib.util
import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

RC = 0
def chk(name, cond, extra=""):
    global RC
    print(("PASS " if cond else "FAIL " + name + (f"｜{extra}" if extra else ""))) if not cond else print("PASS " + name)
    if not cond:
        RC = 1

MOD = Path.home() / "Task1222A" / "scripts" / "mobile" / "phone_591_sale.py"

def load_mod(env):
    for k in list(os.environ):
        if k.startswith("PHONE591_"):
            os.environ.pop(k)
    os.environ.update(env)
    spec = importlib.util.spec_from_file_location("p591_" + str(len(os.environ)), MOD)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def rent_env():
    sd = tempfile.mkdtemp(prefix="v28_")
    return {"PHONE591_STATE": sd, "PHONE591_OUT": sd + "/out",
            "PHONE591_CITY": "tn", "PHONE591_RID": "15",
            "PHONE591_CITYNAME": "台南市", "PHONE591_CAP": "50",
            "PHONE591_TOKEN_FILE": sd + "/no_token"}

# ── 1) 端點與表頭正典 ─────────────────────────────────────────────
m = load_mod(rent_env())
m.TX = "rent"
chk("租軌 URL", m._url_tx() == "https://bff-house.591.com.tw/v3/web/rent/list")
h = m._hdrs_tx()
chk("租軌 Referer/Origin", h["Referer"] == "https://rent.591.com.tw/"
    and h["Origin"] == "https://rent.591.com.tw")
chk("租軌表頭不裸（UA/Accept 齊）", "User-Agent" in h and h.get("Accept"))

# ── 2) trip_rows 租形 ────────────────────────────────────────────
lst, total = m.trip_rows({"data": {"items": [{"id": 1}], "total": 7}})
chk("trip_rows items/total", lst == [{"id": 1}] and total == 7)
try:
    m.trip_rows({"data": {"house_list": [], "total": 1}})
    chk("租形缺 items 必 raise", False)
except ValueError:
    chk("租形缺 items 必 raise", True)

# ── 3) conv_row_rent 契約 ────────────────────────────────────────
r = m.conv_row_rent({"id": 88, "price": "1.5", "price_unit": "萬/月",
                     "title": "t", "address": "a", "region_name": "東區",
                     "type": 0, "cover": "x.jpg!w", "houseage": "30"}, "台南市")
chk("萬/月 ×10000", r["price"] == 15000.0, str(r["price"]))
chk("租 detail URL", r["url"] == "https://rent.591.com.tw/detail/0-88")
chk("tx_kind=rent＋city", r["tx_kind"] == "rent" and r["city"] == "台南市")
chk("photo 去 ! 後綴", r["photo"] == "x.jpg")
chk("缺 id 拒收", m.conv_row_rent({"title": "x"}, "台南市") is None)

# ── 4) 端到端假掃（含空頁跳頁） ──────────────────────────────────
m = load_mod(rent_env())
m.TX = "rent"
m.egress_ip = lambda: "9.9.9.9"
m.pace_sleep = lambda n: None
calls = []
def items(n, start):
    return [{"id": start + i, "price": str(5000 + i), "price_unit": "元/月",
             "region_name": "東區", "type": 0} for i in range(n)]
def fake_http_get(params):
    calls.append(dict(params))
    off = params["firstRow"]
    if off == 60:   # 窗口空洞：空頁但 total>0 → 應跳頁續掃
        return 200, json.dumps({"data": {"items": [], "total": 120}}).encode()
    lstp = items(30, off) if off < 120 else []
    return 200, json.dumps({"data": {"items": lstp, "total": 120}}).encode()
m.http_get = fake_http_get
res = m.scan()
chk("租軌 scan 完成", res.get("rows") == 90 and not res.get("skipped"), str(res))
st = m.load_state()
day = date.today().strftime("%Y%m%d")
chk("citydone_rent 旗標", st.get("citydone_rent_tn") and "citydone_tn" not in st)
chk("off 帳 key 租售隔離", f"off_{day}_rent_all_tn" in st and f"off_{day}_all_tn" not in st)
chk("租參數 page/firstRow 雙鍵", all(c.get("page") == c["firstRow"] // 30 + 1 for c in calls))
chk("租參數 group=0 無售鍵", all(c.get("group") == 0 and "type" not in c and "category" not in c for c in calls))
chk("timestamp 現算", all(isinstance(c.get("timestamp"), int) for c in calls))
chk("空頁有跳頁", sum(1 for c in calls if c["firstRow"] == 60) == 1)
rows_file = Path(m.ENV_OUT if hasattr(m, "ENV_OUT") else os.environ["PHONE591_OUT"]) / f"rows-rent-{day}.jsonl"
chk("租軌落檔隔離 rows-rent-", rows_file.exists())
lines = [json.loads(l) for l in rows_file.read_text().split("\n") if l.strip()]
chk("90 列 tx_kind 全 rent", len(lines) == 90 and all(x["tx_kind"] == "rent" for x in lines))

# ── 5) 403 熔斷（租售同一套） ────────────────────────────────────
m2 = load_mod(rent_env())
m2.TX = "rent"
m2.egress_ip = lambda: "9.9.9.9"
m2.pace_sleep = lambda n: None
def http403(params):
    return 403, b""
m2.http_get = http403
res2 = m2.scan()
st2 = m2.load_state()
chk("403 拉熔斷 L1", st2.get("breaker_level") == 1 and st2.get("breaker_until", 0) > 0, str(st2))
chk("403 不误標 citydone", not st2.get("citydone_rent_tn"))

# ── 6) deliver 檔名／meta（假 token＋假 urlopen，零真網路） ───────
tok = Path(m.TOKEN_FILE); tok.write_text("dummy:token")
class FakeUR:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return json.dumps({"ok": True}).encode()
m.urllib.request.urlopen = lambda req, timeout=60: FakeUR()
name = m.deliver()
out = Path(m.OUT_DIR)
gz = sorted(out.glob("591rent-*.jsonl.gz"))
chk("交件檔名 591rent-", len(gz) == 1, str([g.name for g in gz]))
if gz:
    with gzip.open(gz[0], "rt", encoding="utf-8") as g:
        meta = json.loads(g.readline())
    chk("meta source=rent", meta["source"] == "591-rent-tn-all", str(meta))
    chk("last_gz 錨點寫入", (out / "last_gz.txt").read_text().endswith(".jsonl.gz"))

# ── 7) 售軌回歸 ─────────────────────────────────────────────────
m3 = load_mod(rent_env())
chk("預設售軌 URL", m3._url_tx().endswith("/v1/web/sale/list"))
l3, t3 = m3.trip_rows({"data": {"house_list": [{"houseid": 5, "type": "2"}], "total": 1}})
chk("售形 house_list", l3[0]["houseid"] == 5 and t3 == 1)
chk("售 type!=2 拒收", m3.conv_row({"houseid": 5, "type": "1"}, "台北市") is None)

# ── 8) 收件端：rent 入庫＋鍵命名空間 ─────────────────────────────
rc = importlib.util.spec_from_file_location(
    "recv", Path.home() / "Task1222A" / "scripts" / "receive_phone_drop.py")
rv = importlib.util.module_from_spec(rc)
os.environ["PHONE_RELAY_DB"] = tempfile.mkdtemp(prefix="v28db_")
os.environ["PHONE_RELAY_INBOX"] = tempfile.mkdtemp()
rc.loader.exec_module(rv)
rv.BASE = Path(os.environ["PHONE_RELAY_INBOX"])
rv.INBOX, rv.PROC, rv.REPS = rv.BASE / "inbox", rv.BASE / "processed", rv.BASE / "reports"
rv.INBOX.mkdir(parents=True), rv.PROC.mkdir(parents=True), rv.REPS.mkdir(parents=True)

def mk_batch(name, tx, pk):
    meta = {"kind": "batch-meta", "device": "phone-a",
            "ts_utc": "20261231T000000Z", "source": f"591-{tx}-tn-all",
            "rows": 1, "pages": 1, "egress": "mobile", "schema": "t03-591-row-v1"}
    row = {"pk": pk, "tx_kind": tx, "title": "x", "city": "台南市",
           "url": f"https://{tx}.591.com.tw/"}
    p = rv.INBOX / name
    with gzip.open(p, "wt", encoding="utf-8") as g:
        g.write(json.dumps(meta) + "\n" + json.dumps(row) + "\n")
    return p

f1 = mk_batch("591sale-phone-a-20261231T000000Z.jsonl.gz", "sale", "123")
f2 = mk_batch("591rent-phone-a-20261231T000001Z.jsonl.gz", "rent", "123")
s1 = rv.ingest(f1)
s2 = rv.ingest(f2)
chk("售租同 pk 皆入庫", s1["ingested"] == 1 and s2["ingested"] == 1
    and s2["bad_rows"] == 0, f"{s1['ingested']}/{s2['ingested']} bad {s2['bad_rows']}")
from datacore import Datacore
dc = Datacore(os.environ["PHONE_RELAY_DB"])
keys = {r["key"] for r in dc.query("t03_591phone", "SELECT key FROM records")}
chk("rent 鍵命名空間", {"123", "rent:123"} <= keys, str(keys))

print("RESULT:", "ALL GREEN" if RC == 0 else "FAILURES PRESENT")
sys.exit(RC)
