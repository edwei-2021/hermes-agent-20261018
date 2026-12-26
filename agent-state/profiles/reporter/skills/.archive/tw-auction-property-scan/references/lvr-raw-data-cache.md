# lvr 實價登錄 raw season-zip cache & rebuildability

## Canonical raw layer
`/mnt/d/h-data/lvr-cache/season/{112S4..115S3}.zip` — 12 季、全縣市、買賣＋租賃同檔，~188MB。
來源：`plvr.land.moi.gov.tw/DownloadSeason?season=<季>&type=zip&fileName=lvr_landcsv.zip`（免登入）。
MOI 僅留存滾動約 3 年 → 過季即不可重抓，這些 zip 是最後一份原始資料：只准更新、禁止刪除（Ed 資料池政策）；跑 lvr 相關任務時向 Ed 提議外部備份（Ed 曾緩辦備份，緩辦≠豁免提醒）。

## Zip 內部結構（新 feed，不同於舊逐季 _i_/_q_ CSV 命名）
- 一個 zip 含全部 22 縣市；檔名＝**字母前綴**：`<L>_lvr_land_<kind>.csv`（如 `e_lvr_land_c.csv`＝高雄市）。用舊式 `_e_` 去搜會得 0 筆而誤判資料遺失。
- 字母表：a台北/b台中/d台南/e高雄/f新北/h桃園（共 22 個代號，非全字母）。
- 每縣市 11 檔：`_a`/`_b`＝買賣（欄：交易年月日/總價元/單價元平方公尺/移轉層次；`_b` 另有建案名稱/解約情形），`_c`＝租賃（欄：租賃年月日/租賃筆棟數/出租型態/總額元/租賃期間/有無附傢俱），`_build`/`_land`/`_park` 後綴＝依附表（屋齡/土地/車位），以編號欄串接。
- **檔名 a/b/c 語義與舊 feed 不同，內容型別一律讀 CSV 表頭第一行判定**（租賃有「租賃年月日」、買賣有「總價元」），不可由檔名推定。
- `season/ext/` 解壓目錄為空屬正常——正典腳本（rent_ks_lvr2.py 等）以 `zipfile` 直讀 zip，不需要解壓層；看到空目錄勿判「資料被清」。

## 可重建性查核程序（被問「池 X 能否由快取 Y 重建」時）
1. 逐檔完整性：`zipfile.ZipFile(z).testzip() is None`（12 季全過才算齊）。
2. 內容型別抽驗：`zf.read(成員名).decode('utf-8-sig').splitlines()[0]` 讀表頭，確認重建目標池所需的欄位真的在（租賃池需租賃年月日/總額元/出租型態）。
3. 對正典建置腳本 grep 其讀取路徑，確認它吃的正是這批檔案（路徑＋檔名逐字比對）。
三項全中才可回報「可重建」；任何一項不符就明講缺口。
- 工具：`unzip` binary 不存在，一律 Python `zipfile`。
- 搜檔勿對整碟 `/mnt/d` 跑 find（>180s 必 timeout），自 `/mnt/d/h-data` maxdepth 4 起搜即可。

## 由此層建出的已知池
- `~/.hermes/cache/geo_pool/ks_rent.pkl` — 高雄租賃門牌級池（rent_ks_lvr2.py，~/Task3/scripts/tsmc5/）。
- `/mnt/d/h-data/lvr-cache/*.pkl` — 買賣 lvr_{tn,ks}.pkl、租賃 lvr_rent_{tn,ks,cy}.pkl（3b_extra 資料源）；舊 k 字母檔為髒資料勿用。
- `~/.hermes/cache/geo_pool/{tn,ks}_bld.pkl`（geonear 實價池）— lvr 更新後必重建，見 SKILL.md 3B 節。
- 1.6GB 舊 `*-v2.json` 原始解析層已佚（未經同意消失事件），Ed 定案不重建——season zip 即同級原始資料。
