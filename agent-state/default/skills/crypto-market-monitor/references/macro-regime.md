# Fed rate regime → BTC macro context recipe

## Data
FRED FEDFUNDS monthly average, no API key:
```bash
curl -sS --http1.1 "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS"
```
Default UA only (custom `-A` gets the HTTP/2 stream killed). Rows are `YYYY-MM-DD,value`; value `"."` = current month not yet published — drop it.

## Classification rules
- Regime from the 3-month change: ≥ +0.10 = 升息循環, ≤ −0.10 = 降息循環, else 利率持平. (0.10 ≈ one 25bp step spread in a monthly average.)
- Cycle start: walk backwards from the last month; accept months whose monthly delta matches the regime sign, skip flat months, stop at the first opposite-sign delta. For 持平: start = last month with |Δ| ≥ 0.10.
- Always label the line "月均滯後最新決議約1個月".

## Empirical stats (BTC monthly, 2017-08→2026-12, FRED × Binance monthly closes)
- 升息 months: mean −1.5%, median −3.8%, 61% down. 持平 months: mean +6.2%, median +2.9%, 43% down. 降息 months: mean +2.9%, median +1.2%, 50% down — cuts are NOT automatically bullish.
- Monthly return vs same-month ΔFFR r≈−0.09; vs ΔFFR one month prior r≈−0.17 (harm concentrates in the following month); vs FFR level r≈−0.05.
- Turning-point events (BTC cumulative): 2018-01 cycle → −67%/12mo; 2022-03 first hike → −56%/3mo; 2023-07 LAST hike → +121%/12mo; 2024-09 first cut → +80%/12mo; 2025-10 late cuts → −28%/3mo; 2026-09 hike restart → −30%/3mo and worsening.
- Durable interpretation: the first 6–12 months of an anti-inflation hiking cycle are the worst phase for BTC (2018/2022/2026); the strongest runs follow the LAST hike and post-crisis easing; late-cycle cuts made from a high (economy breaking) do not rescue risk assets. What drives BTC is real rates + dollar liquidity, not the hike/cut word itself.

## Reusable pieces
- Full analysis script: `~/CryptoResearch/btc_fed_analysis.py` (regime buckets, lag correlations, event studies; run with `ft-venv/bin/python`).
- Live one-liner in reports: `fed_context()` in `crypto_report.py` — 24h cache, falls back to stale cache on fetch failure, drops the line entirely if no cache (never blocks the report).
