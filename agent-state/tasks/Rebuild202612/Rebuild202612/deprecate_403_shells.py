"""把 12-22 誤存的 403 殼快照標記作廢（非破壞：改名＋帳本標記，不刪檔）。

背景：受管瀏覽器渲染 591 詳情被站方擋成 403 頁（6 檔同 sha＝同一殼），
新口徑已改存 L1 payload json.gz。舊殼檔加 .deprecated-403shell 後綴、
帳本 err 標記，留原檔供稽核。
"""
import sqlite3
from pathlib import Path

ROOT = Path("/mnt/d/h-data/snapshots")
n = 0
for f in ROOT.glob("591/*.html.gz"):
    f.rename(f.with_name(f.name + ".deprecated-403shell"))
    n += 1
c = sqlite3.connect(ROOT / "snapshots.db", timeout=20)
cur = c.execute(
    "UPDATE snaps SET err='作廢：存到的是 403 拒绝访问殼（1222 口徑更正）',"
    " html_path=NULL, html_sha=NULL WHERE source='591' AND html_path IS NOT NULL")
c.commit()
print(f"改名 {n} 檔；帳本標記 {cur.rowcount} 筆")
