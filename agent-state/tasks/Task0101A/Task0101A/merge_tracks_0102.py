# 01-02 雙軌合流器：591(finalize_0101a) × 信義(finalize_sinyi_0101a) → 統一報告輸入＋交付 CSV
# 同源欄位模式（Ed 01-02 指示：禁止兩套算法分叉）——佇列/合流一律以本檔函數為準。
import json, csv, sys
from pathlib import Path
TASK = Path.home() / "Task0101A"

def jl(p):
    try:
        return json.load(open(TASK / p, encoding="utf-8"))
    except FileNotFoundError:
        return []

def load_parsed(pk_file):
    return jl(pk_file)

r591 = load_parsed("final_rows.json")
p591 = load_parsed("pending.json")
x591 = load_parsed("rejected.json")
rsin = load_parsed("final_rows_sinyi.json")
psin = load_parsed("pending_sinyi.json")
soff = load_parsed("sold_off_sinyi.json")

for r in r591: r.setdefault("src", "591售")
for r in p591: r.setdefault("src", "591售")
for r in x591: r.setdefault("src", "591售")
for r in rsin: r.setdefault("src", "信義售")
for r in psin:
    r.setdefault("src", "信義售")
    r.setdefault("reason", r.get("geo_verify") or "信義待查證")

# 主軸 pk 不相交檢查（591 數字碼 vs 信義字母碼，理論不重疊；重疊即報錯停）
pk5 = {str(r["pk"]) for r in r591}
pks = {str(r["pk"]) for r in rsin}
assert not (pk5 & pks), f"主軸 pk 重疊: {list(pk5 & pks)[:5]}"

rows_all = sorted(r591 + rsin, key=lambda x: x.get("dist_m") or 10**9)
pend_all = p591 + psin
rej_all  = x591
gone_all = [{"pk": g.get("pk"), "why": "404下架", "src": "591售"} for g in jl("gone.json")] + soff

json.dump(rows_all, open(TASK/"final_rows_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(pend_all, open(TASK/"pending_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(rej_all,  open(TASK/"rejected_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(gone_all, open(TASK/"gone_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 交付 CSV（欄序沿用 01-02 交付版＋來源欄）
hdr = ["掛牌代碼","來源","形態","總價(萬)","坪","每坪(萬)","樓層","屋齡","格局","距中心(m)","定位方法","地址","連結"]
with open(TASK/"0101A_銷售主軸_雙軌_今日.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr)
    for r in rows_all:
        url = r.get("url") or ""
        w.writerow([r.get("pk"), r.get("src",""), r.get("form",""),
                    round(r["price_wan"]) if r.get("price_wan") else "",
                    r.get("ping") or "", r.get("uprice_wan_ping") or "",
                    r.get("floor") or "", r.get("houseage") or "",
                    r.get("layout") or "", r.get("dist_m") or "",
                    r.get("loc_method") or "", r.get("addr") or "", url])
print(f"合流: 主軸 {len(rows_all)}（591 {len(r591)}＋信義 {len(rsin)}）｜待查證 {len(pend_all)}（591 {len(p591)}＋信義 {len(psin)}）｜下架 {len(gone_all)}（信義404 {len(soff)}）")
