# 0102 信義詳情解析層：sinyi_details.jsonl(raw_gz 雙存) →__NEXT_DATA__ contentData → sinyi_parsed.jsonl
# 口徑：詳情頁可開＝在售；404 記錄＝下架。detail totalPrice 單位=萬，統一轉元。
import gzip, json, re
from pathlib import Path
TASK = Path.home() / "Task0101A"
OUT = TASK / "sinyi_parsed.jsonl"

def content_of(rawp):
    h = gzip.open(rawp, "rt", encoding="utf-8", errors="ignore").read()
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))["props"]["initialReduxState"]["buyReducer"]["contentData"]
    except Exception:
        return None

seen = set()
n_ok = n_404 = n_noparse = 0
with open(OUT, "w", encoding="utf-8") as out:
    for ln in open(TASK / "sinyi_details.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        pk = str(r.get("pk") or "")
        if not pk or pk in seen:
            continue
        seen.add(pk)
        if r.get("not_found"):
            rec = {"pk": pk, "sold": False, "why": "404下架"}
            n_404 += 1
        elif r.get("raw_gz"):
            cd = content_of(r["raw_gz"])
            if cd is None:
                rec = {"pk": pk, "sold": None, "why": "解析失敗"}
                n_noparse += 1
            else:
                tp = cd.get("totalPrice")
                try:
                    tp_yuan = float(tp) * 10000 if tp else None
                except Exception:
                    tp_yuan = None
                rec = {"pk": pk, "sold": True, "why": "",
                       "dp_total": tp_yuan, "dp_name": cd.get("name"),
                       "dp_addr": cd.get("address"), "dp_zip": cd.get("zipName"),
                       "dp_age": cd.get("age"), "dp_floor": cd.get("floor"),
                       "dp_floors": cd.get("floors"), "dp_layout": cd.get("totalLayout"),
                       "dp_areaB": cd.get("areaBuilding"), "dp_areaL": cd.get("areaLand"),
                       "dp_lat": cd.get("latitude"), "dp_lon": cd.get("longitude"),
                       "dp_first": cd.get("firstDisplay"),
                       "list_total": r.get("list_fields", {}).get("totalPrice")}
            n_ok += 1
        else:
            continue
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
print(f"解析完成: 在售頁 {n_ok}｜404下架 {n_404}｜解析失敗 {n_noparse}｜共 {len(seen)}")
