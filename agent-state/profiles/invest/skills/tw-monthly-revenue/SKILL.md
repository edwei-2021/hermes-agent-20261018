---
name: tw-monthly-revenue
description: 台股月營收與EPS：抓取、估算、分析師共識篩選。Use when 看月營收、估/查EPS、或篩選預估標的。
---

# 台股月營收與 EPS 分析

## 使用方式

```bash
# 自動抓上個月（每月10日後執行）
python3 ~/.hermes/profiles/invest/skills/tw-monthly-revenue/scripts/tw_monthly_revenue.py

# 指定月份（只接受 YYYY-MM；傳其他參數含 --help 會 ValueError 當機，查單檔請直接用下方 API）
python3 ~/.hermes/profiles/invest/skills/tw-monthly-revenue/scripts/tw_monthly_revenue.py 2026-03
```

## 查任意單檔（不在 WATCHLIST 的個股，分析時常用）

直接打 FinMind API，免 token，data_id 就是股票代號（不需 Yahoo 後綴）；YoY/MoM 自行計算：

```bash
curl -sS --doh-url https://1.1.1.1/dns-query -m 20 \
  "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id=2408&start_date=2025-01-01&token="
```

回傳 `data[]`，每筆含 `revenue_year`、`revenue_month`、`revenue`（單位：元）。用 Python 組 (year,month)→revenue 字典再算 YoY/MoM；對照新聞時注意單位（新聞慣用億元 = 元/1e8）。

## 資料來源

FinMind 免費 API（dataset=TaiwanStockMonthRevenue，免 token）：https://api.finmindtrade.com
（原始資料源為公開資訊觀測站 MOPS：https://mops.twse.com.tw）
- 上市公司 (sii)：台塑、南亞、台化、旺宏、材料-KY
- 台股月營收每月 10 日前公布（上月數字）
- 本機 DNS 間歇失效時，curl 加 `--doh-url https://1.1.1.1/dns-query` 繞過

## BEAT/MISS 定義

| 信號 | 年增率條件 |
|------|-----------|
| BEAT | YoY ≥ +10% |
| NEUTRAL | -10% < YoY < +10% |
| MISS | YoY ≤ -10% |

## 追蹤標的

修改腳本中的 `WATCHLIST` 字典來新增/移除標的。
目前追蹤：2337（旺宏）、4763（材料-KY）、1301（台塑）、1303（南亞）、1326（台化）

## EPS／分析師共識（進階深度見 references/eps-sources-and-error.md）
- 官方 EPS 僅季頻，**每月 EPS 不存在**→季中用「累計月營收×利潤率」估算；誤差分級實測：穩定型 ±10~20%、週期型 ±50%起（詳 reference）。
- 免 token 財報數據集＝`TaiwanStockFinancialStatements`（長格式，按 type 欄 pivot：Revenue/GrossProfit/OperatingIncome/EquityAttributableToOwnersOfParent/EPS，上市+上櫃）；`TaiwanStockIncomeStatement` 已改需 token，勿再用。
- 共識篩選重跑：`python3 ~/.hermes/profiles/invest/scripts/eps_consensus_screen.py`（股票池＝market_data.db ghbt 成交值 Top130 → FinMind 單季EPS + Yahoo 今/明年共識 → 輸出 macro/eps_consensus_screen.json）。
- 報告口徑（使用者定案）：按明年共識成長率降序；公司名+股號、累計EPS/YoY、今/明年共識EPS(成長%、家數)、PE 今→明；標「低基期」「預估家數少」；附大盤法人資金流塊（tw-market-flow）；週期股共識 strong 須附下修風險註記；不給綜合分數。

## 輸出格式

```json
{
  "period": "2026-03",
  "stocks": {
    "2337": {
      "name": "旺宏",
      "revenue_m": 1234567,
      "yoy_pct": 26.0,
      "mom_pct": 12.2,
      "cumulative_yoy": 18.5,
      "signal": "BEAT"
    }
  }
}
```
