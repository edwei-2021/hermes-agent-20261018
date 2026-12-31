# humanization-playwright-1230 可用性評估（H，2026-12-31）

 repo 本體＝上游 `saksham-personal/humanization-playwright` v0.1.2 的複製（commit 707358e）。
 上游現況：24 顆星、2 fork、最後 push 2025-07-21（半年沒動）、2 個 open issue、單作者業餘專案。
 核心只有一個檔：`humanization/core.py`（260 行）＋ mock 測試。

## 結論
**直接拿去用：不可用。改造成 vendored 元件：可用，成本約半天。**
真正有價值的其實是它底下的 Patchright 隱身層，不是這 260 行 wrapper。

## 實測環境（本機 WSL）
- Python 3.14.9、既有 playwright 1.66.0、patchright 1.66.1（pip 裝得上、同世代共存 OK）
- patchright 修補版 chromium 1260 下載成功；headless／headed（WSLg）都跑得動

## 實測通過的部分
- mock 測試 5/5 過
- 手動正確啟動後：真人化點擊、打字（ASCII）、捲軸 —— headless＋headed 全過
- 貝塞爾鼠标路徑**事件確實送達網頁**（頁面自己的 listener 計數 8/8）
- Patchright 隱身基本盤：headed 模式 UA 乾淨（無 HeadlessChrome）、webdriver=false、plugins=5

## 致命缺陷（4 個，都有實測證據）
1. **門面 API 是壞的**：`undetected_launch()`（README 主打入口）
   - `async with async_playwright()` 寫法 → return 出去的 page 在 exit 後已死，實測 `TargetClosedError`
   - 寫死 `channel="chrome"` → 本機沒系統 Chrome 直接掛（要 `patchright install chrome`）
   - 就算裝了 Chrome，dead-page 這條還是必死
2. **打不出中文**：`type_at` 用 `keyboard.press(char)` 逐鍵 → 實測 `Unknown key: "台"`。
   對我們 591／信義掃關鍵字（台北市、公寓…）等於直接不可用。要改 `keyboard.type()`／insertText。
3. **不會捲到可視區**：`bounding_box` 是 viewport 座標，元素在螢幕外時照點不中、靜默失敗
   （實測捲動後對輸入框操作 → focus 斷言失敗）。Playwright 原生 `locator.click()` 會自動捲，它不會。
4. **headless=True 指紋髒**：patchright 預設走 headless-shell，UA 帶 "HeadlessChrome"。
   要乾淨指紋必須 headed（WSLg 可跑）或另想辦法。

## 次要問題
- `stealth_mode` 參數完全沒用到（死參數）；`random_delay()` 只回傳不 sleep
- README 範例 import 錯（`from Humanization import`，實際套件名 `humanization`）
- README 說 log 寫檔，程式碼根本沒掛 file sink
- PyPI 套件 pin `<3.13` → 3.14 上 `pip install` 直接拒（本機 code 本身 3.14 跑得無礙，
  `--ignore-requires-python` 裝起來功能正常）

## 整合注意（patchright 層）
- patchright 的 `page.evaluate` 跑在 isolated world，**讀不到頁面 JS 的 window 全域變數**
  （實測：頁面 script 寫 `window.__x`，evaluate 讀不到；改寫 DOM 屬性就讀得到）。
  我們管線若有靠 evaluate 讀頁面全域的斷言，換 patchright 會全霧。
- MIT 授權，可自由改。

## 建議
1. 上游已死＋門面 API 壞 → **不要當 pip 依賴裝**。
2. 若要用：把 core.py 260 行 vendored 進真人軌，自己修 4 個致命點
   （launch 寫法、中文改用 keyboard.type、補 scroll_into_view、headed/WSLg 或修 headless UA）。
3. 但我們真人軌（591 真人化 PR#30）已有一套humanization；這個 repo 真正的增量是
   **Patchright 隱身層**（Runtime.enable 洩漏修補等）。要吸收就吸收 patchright 這一層，
   真人化行為繼續用我們自己的。
4. 若 Ed 要試水溫：最小路徑是在真人軌開一條 patchright 旁路跑信義探測，比對 200 空殼率，
   再決定要不要換底。

## 佐證檔（本機）
- 測試腳本：`~/Task1231RepoReview/smoke_test.py`、`mm_check.py`
- venv：`~/Task1231RepoReview/venv`（patchright 1.66.1 + repo editable）
- 上游 blob：https://github.com/saksham-personal/humanization-playwright/blob/main/humanization/core.py
- Ed 複製版 blob：https://github.com/edwei-2021/humanization-playwright-1230/blob/707358e/humanization/core.py
