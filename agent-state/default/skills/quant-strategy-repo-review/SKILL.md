---
name: quant-strategy-repo-review
description: Use when 分析交易/ML策略 repo 或判斷「對X預測有沒有用」：repo健檢、Binance實證閘門.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [crypto, quant, research, review, backtest]
---

# Quant Strategy Repo Review

Review trading/ML strategy repos (freqtrade forks, quant notebook pipelines) and answer
"this would help <target task>?" with measured numbers, never theory. Crypto answers go
to the TG「加密貨幣投資」group; working files live under `~/CryptoResearch/`.

## Procedure

1. **Locate**: forks appear under `edwei-2021/<name>-<YYMMDD>`; find the upstream author
   with `gh repo list edwei-2021 | grep -i <kw>` + `gh search repos <name>`. Shallow-clone
   into `~/CryptoResearch/`.
2. **Read notebooks programmatically**: parse `.ipynb` with `json`, walk cells, extract
   source + outputs (`text` / `data['text/plain']`) into text — never read raw JSON
   wholesale. Compare README claims against actual cell outputs; README marketing vs
   notebook reality is where the truth lives.
3. **Run the健檢 checklist below**; quote the repo's own numbers (correlations, accuracy,
   per-class recall) as evidence.
4. **Answer "does it help <target metric>?" empirically**: reproduce the target event on
   BTC/ETH hourly data with `scripts/mr_feature_check.py` (Binance klines via curl
   `--doh-url`, paginated 1000/request). Report per-horizon correlations AND
   conditional-event-probability vs baseline — a feature can be useless for direction
   yet strong for event probability (vol-regime effect: oversold/overbought buckets
   roughly double ±0.5% touch rates while direction corr stays ≈0).
5. **Deliver**: full report as `~/CryptoResearch/<repo>_分析報告.md`; chat reply = numbers
   + verdict + a proposed go/no-go gate (e.g. fee-inclusive freqtrade backtest only if
   the stat survives on large caps out of sample). Never recommend importing a model or
   strategy for execution without that gate.

## When to Use

Ed shares/mentions a trading or ML strategy repo (freqtrade fork, quant notebooks, a
GitHub link with klines/features/backtest) or asks whether some indicator/feature/model
「有沒有用」「對X預測有沒有幫助」for crypto price moves. Not for pure market summaries
or price alerts (those are the crypto cron tasks).

## Repo健檢 checklist (each defect found → state it and discount the headline metric)

- **Fake time split**: frame sorted by (asset, date) then cut with `iloc[:80%]` splits
  ASSETS alphabetically, not time — the OOS accuracy claim is void. Correct = time split
  + purge/embargo ≥ label horizon.
- **Look-ahead standardization**: z-score using full-sample mean/std leaks the future;
  rolling windows only.
- **Overlapping labels** (e.g. 168h forward return computed every 1h bar) correlate
  neighbors across any split; require embargo.
- **Hidden personal inputs**: notebooks reading paths like `../../data/<user>/x.csv`
  that aren't in the repo → unreproducible; say so rather than trusting the outputs.
- **Misfiled papers**: verify a bundled PDF is actually the cited paper — open page 1
  (`read_file` extracts PDF text) and cross-check the citation with a web search; author-name
  overlap is not a match.
- **Imbalanced accuracy**: high accuracy with per-class recall ~0.2 on the tradeable
  classes = model predicts "flat"; useless as signal regardless of the accuracy number.
- **No cost model**: no fees/slippage/walk-forward → profitability unproven. Hourly
  touch-rate effects of ~0.1 correlation rarely survive 0.1% taker fees — check costs
  before enthusiasm.
- **Sign flips by regime/asset**: an effect measured on altcoins in one regime may have
  OPPOSITE sign on BTC/ETH in the last 12 months (momentum vs mean-reversion flips
  between sample windows). Never port a number across asset class or window; remeasure.
- Sample spans under ~1 year / single regime → flag as unvalidated.

## freqtrade local environment (verified 12-07)

- Fork `edwei-2021/freqtrade-261207` = upstream develop 1:1 (no custom code). Local: `~/CryptoResearch/freqtrade`, venv `~/CryptoResearch/ft-venv` (hermes toolchain py3.14.9; system python3.12 lacks ensurepip).
- Backtest-ready config minimum needs `pairlists`, `entry_pricing`, `exit_pricing` or startup dies with KeyError; run with `--userdir user_data`, fees via `--fee 0.001`.
- Binance public API reachable directly from this box (no doh needed for ccxt). Pin version 2026.11-dev-11a3d48 for reproducibility.
- Live trading is out of scope (needs keys + real money); freqtrade = backtest/validation layer only, alerting stays on 1206A. Its Telegram control must use a separate bot token, never the existing group.

## qlib findings (12-07)

- `edwei-2021/qlib-261207` = microsoft/qlib 1:1 fork. Source build fails without python3-dev (sudo needs password); **PyPI `pyqlib` wheel works on py3.12** (`~/CryptoResearch/qlib-venv312`); no cp314 wheel → platform verdict: don't adopt (equity cross-section design); absorb Alpha158 factor list + LGBM recipe into lightweight scripts.
- Empirics (2yr Binance 1h, honest 80/20 time split, predict next-hour ±0.5% touch): LGBM on ~30 Alpha158-style feats AUC 0.68–0.74 vs vol-only baseline 0.63–0.69; top-10% precision 43–49% vs base 16–24%. Most signal = vol regime; ML adds marginal lift.
- pandas 3.x: assigning features back with duplicate column names raises — merge via `pd.concat(...,axis=1)`.

## Pitfalls

- Don't answer the "useful?" question from the repo's own results or from theory — the
  deliverable Ed accepts is a fresh number on the target pair/horizon from the script.
- Separate the two questions in the report: P(event happens) vs P(direction). Improving
  the first (vol-regime conditioning of alert frequency estimates) is achievable while
  the second stays ≈0 at 1h horizons.
- Keep 5-min alert layers mechanical/statistical; ML direction signals belong in the
  daily 24–168h digest layer, not in per-push alerts.
