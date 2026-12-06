#!/usr/bin/env python3
# 合併 GitHub 快照(edwei-2021/taiwan-equity-backtest-data data-2026-11-27)有用表進 1201A 庫。
# 全部以 ghbt_ 前綴新建、不改動既有 bars/fut_daily/meta 表。冪等：先 DROP 同名 ghbt_ 表。
import sqlite3, datetime, os

SCRATCH = os.path.expanduser("~/.hermes/profiles/invest/cache/scratch")
DB = os.path.expanduser("~/.hermes/profiles/invest/data/market_data.db")
SRC = os.path.join(SCRATCH, "taiwan_backtest.sqlite3")
REL = "data-2026-11-27-m61a5a38b-o1109e71d-fa81fabc4-s7345a106-h8b80171f-rb74ae1a9-i37e3e362-c4839fde8"
SRC_SHA = "27f70f4092a7c41c9eb8705f1b9df09ec4a275ef77cd41fecba5fc621efe0714"  # .zst
DB_SHA = "428a80907012655e6d1bafe598e04c24200739004fa40d0351d762d26d662f9e"    # sqlite3

TABLES = [
    ("daily_prices", "全市場未調整日線 2004→2026（含退市；OHLC 可為 NULL＝無有效棒）"),
    ("market_index_daily", "TAIEX 指數日線（官方月報彙整）"),
    ("corporate_action_references", "除權除息參考價事件（TWSE 2004 起/TPEx 2008 起；參考價比例≠總報酬調整）"),
    ("capital_reduction_references", "TPEx 減資參考價（2013 起）"),
    ("security_delistings", "終止上市資料（849 筆）"),
    ("security_listing_events", "掛牌事件（含 2002-2004 上櫃年報釘選）"),
    ("valuation_observations", "有日期的 P/E、殖利率、P/B 觀測（回溯至 2007，抽樣）"),
    ("eps_observations", "EPS 首次觀測（point-in-time；回測用 available_on=觀察日+1）"),
    ("historical_eps_references", "回溯 EPS（MOPS 2013 起/上櫃 2009Q3 起，需再核公告時間）"),
    ("official_supplemental_price_bars", "官方月報補值價棒（早期 OTC 缺漏）"),
]
IDX = {
    "ghbt_daily_prices": [("CREATE INDEX IF NOT EXISTS ix_ghbt_dp_sym ON ghbt_daily_prices(symbol, trade_date)"),
                          ("CREATE INDEX IF NOT EXISTS ix_ghbt_dp_date ON ghbt_daily_prices(trade_date)")],
    "ghbt_market_index_daily": ["CREATE INDEX IF NOT EXISTS ix_ghbt_mid_date ON ghbt_market_index_daily(trade_date)"],
    "ghbt_corporate_actions": ["CREATE INDEX IF NOT EXISTS ix_ghbt_ca_sym ON ghbt_corporate_actions(symbol, ex_date)"],
    "ghbt_valuation_observations": ["CREATE INDEX IF NOT EXISTS ix_ghbt_val_sym ON ghbt_valuation_observations(symbol, trade_date)"],
}
RENAME = {"corporate_action_references": "ghbt_corporate_actions",
          "capital_reduction_references": "ghbt_capital_reductions"}

dst = sqlite3.connect(DB)
dst.execute("ATTACH DATABASE '%s' AS src" % SRC)
now = datetime.datetime.now().isoformat(timespec="seconds")
for t, note in TABLES:
    tgt = RENAME.get(t, "ghbt_" + t)
    dst.execute("DROP TABLE IF EXISTS main.%s" % tgt)
    if tgt != "ghbt_" + t:  # 改名情境
        cols = [r[1] for r in dst.execute("PRAGMA src.table_info(%s)" % t)]
        dst.execute("CREATE TABLE main.%s (%s)" % (tgt, ",".join(cols)))
        dst.execute("INSERT INTO main.%s SELECT * FROM src.%s" % (tgt, t))
    else:
        dst.execute("CREATE TABLE main.%s AS SELECT * FROM src.%s" % (tgt, t))
    for ddl in IDX.get(tgt, []):
        dst.execute(ddl)
    n = dst.execute("select count(*) from main.%s" % tgt).fetchone()[0]
    print(tgt, n)

dst.execute("CREATE TABLE IF NOT EXISTS ghbt_meta(k TEXT PRIMARY KEY, v TEXT)")
for k, v in [("release_tag", REL), ("zst_sha256", SRC_SHA), ("sqlite_sha256", DB_SHA),
             ("imported_at", now), ("notes", "來源 repo edwei-2021/taiwan-equity-backtest-data；未調整價、market 欄可為 NULL、普通股身分多未驗證")]:
    dst.execute("INSERT OR REPLACE INTO ghbt_meta VALUES(?,?)", (k, v))
dst.commit()
print("quick_check:", dst.execute("PRAGMA quick_check").fetchone())
print("db size MB:", os.path.getsize(DB) // 1048576)
