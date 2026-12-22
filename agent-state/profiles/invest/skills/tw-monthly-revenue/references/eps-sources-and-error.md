# 台股 EPS 資料源與「營收×利潤率」估算誤差（1222 實測）

## 關鍵事實
- **每月 EPS 不存在**：EPS 官方最低頻率＝季（季後 2 個月內申報）。季中只能「累計月營收 × 利潤率」估算。
- 當年度累計 EPS＝各季 EPS 加總（MOPS 申報值，財報出後才定案）。

## 實測可用的免費端點（免鑰匙）
| 用途 | 端點 | 備註 |
|---|---|---|
| 單季 EPS＋損益科目（逐季歷史，上市+上櫃） | FinMind `dataset=TaiwanStockFinancialStatements&data_id=XXXX&start_date=YYYY-MM-DD` | type 欄 pivot：Revenue/GrossProfit/OperatingIncome/EquityAttributableToOwnersOfParent/EPS；已到 2026Q3 |
| 月營收（歷史） | FinMind `dataset=TaiwanStockMonthRevenue` | 本 skill 主端點 |
| 全市場最新季 EPS 快照 | `https://openapi.twse.com.tw/v1/opendata/t187ap14_L` | 一次 1,091 筆；**不含金控** |
| 全市場最新季毛利率/營益率/淨利率 | 同基底 `t187ap17_L` | 不含金控 |
| 上市公司月營收彙總 | 同基底 `t187ap05_L` | 1222 實測 200 可取 |
| 財測達成情形 | 同基底 `t187ap15_L`/`t187ap16_L` | 有財測公司優於利潤率估算 |
| 官方單季損益表 | 同基底 `t187ap06_L_ci`（後綴 ci/basi/bd/fh/ins/mim） | 無後綴版已失效回 HTML |
| 加值型（需登入） | ToAlpha MCP `financials`/`estimates` | EPS 已还原股數變動、含分析師預估衍生值 |
| Yahoo TTM EPS | `quoteSummary?modules=summaryDetail,defaultKeyStatistics` | trailing 四季口径 |

注意：本機 DNS 間歇失效 → 一律加 `--doh-url https://1.1.1.1/dns-query`。TPEx OpenAPI 網域實測無法解析（1222），上櫃財報走 FinMind/MOPS。

## 誤差實測（1222，9 檔 146 季，FinMind vs 官方申報）
方法：當季營收已知、EPS 未出時，用前一期利潤率估當季稅後淨利。
- 整體：上季淨利率 MAE 29%（中位 -1.2%，無系統偏差）；近4季均值 31%；去年同季 39%。
- 依公司屬性（MAE / p90，上季淨利率法）：
  - 穩定型：台積電 5%/14%、聯發科 9%/17%、瑞昱 12%/21% → 可用區間 ±10~20%
  - 中度：日月光投控 17%/37%
  - 週期/變動劇烈：南亞科 32%/77%、台光電 45%/179%、光聖 47%/143%、長榮 59%/126% → 只能粗估 ±50%起
  - 強季節性（統一）：改用去年同季淨利率 MAE 21%（優於上季法 45%）
- 毛利率法會數學 collapse 成淨利率法（估毛利×淨/毛比＝淨利率）；營益率×0.85 稅後係數法 MAE 33%，對業外損益大/節稅公司失真。
- 季節性直覺修正：Q4 旺季公司用「上季」會低估、Q1 淡季用「上季(Q4)」會高估 → 淡旺季交界季改 E2 或 E3。
- 6442 光聖 FinMind 數據品質存疑（見 price_zones 禁用教訓），其誤差數字僅供參考。

誤差回溯方法如上述（FinMind FinancialStatements 逐季 EPS×營收），scratch 檔會清理，必要時按此重寫。

## Yahoo 分析師共識（quoteSummary，實測可通）
- 三段認證：`curl -c <cookie檔> https://fc.yahoo.com` → 同 cookie 打 `query1.finance.yahoo.com/v1/test/getcrumb` → `v10/finance/quoteSummary/<code>.TW?modules=earningsTrend%2Cprice%2CdefaultKeyStatistics&crumb=<crumb>`。cookie 檔放 profile/scratch 目錄，勿放系統 temp（WSL 下 temp 可能在 session 中途消失）。
- 市場後綴：上市 `.TW`、上櫃 `.TWO`（market 由 market_data.db 的 ghbt_eps_observations 欄定）。
- v10 每個 trend 項的欄位是 `earningsEstimate`（avg/numberOfAnalysts/growth）——按舊格式讀 `earnings` 會全為 None；`epsTrend.current` vs `30daysAgo`＝近30天共識修正方向。
- .TW 小型股常無分析師覆蓋（130 檔僅約 84 家有 ≥3 家），篩選一律先過濾預估家數。

## 共識篩選流程（persistent：profile scripts/eps_consensus_screen.py）
1. 股票池：data/market_data.db `ghbt_daily_prices` 近期成交值(close×volume_shares) Top130；官方累計 EPS 直接讀 `ghbt_eps_observations`（取最新 observed_on 的 fiscal_year/quarter；此庫另有 2009 起 TPEx 歷史 eps 表）。
2. 每檔 FinMind FinancialStatements → 單季 EPS → 算 Q1–Q3 同口徑累計 YoY＋最新單季 YoY（單季缺漏時 cumulative_yoy 回 None，改列單季值，勿硬湊）。
3. 每檔 Yahoo → 0y/+1y 共識 EPS、成長率、家數、30 天修正。
4. 通過條件（全客觀）：家數≥3、今/明年共識 EPS 為正且年增、累計 EPS YoY≥0、近30天未下修逾3%；按明年成長率降序。
5. 報告：「低基期」（YoY>300% 或去年同季近損）與「預估家數少」（≤4家）旗標；記憶體/航運類明年共識大正需附歷史下修風險註記；極低 PE（<5）在週期股是反身性警訊非便宜證明。
