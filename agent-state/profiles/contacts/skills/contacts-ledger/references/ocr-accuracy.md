# 名片 OCR 準確率改善管線

## 引擎（方案 A）
- 舊錯漏主因：rapidocr 預設 PP-OCRv4/v5 **mobile＋簡體** rec 模型。升級＝PP-OCRv5 **server**＋繁體：
  `OCRVersion.PPOCRV5, lang_rec=LangRec.CHINESE_CHT, model_type=ModelType.SERVER`（det 同 PPOCRV5 ch server；cls 留 PPOCRV4 ch）。
- server rec 模型（~80MB onnx）首次執行自動從 modelscope 下載，放網上下載時間。
- 前處理：`max(h,w)>3500` 原圖直跑，否則 2× INTER_CUBIC＋CLAHE(2.0, 8x8)。小字 email/網址在 2000px 掃描上 1× 必漏字母。
- 併行：`multiprocessing` Pool 每 worker 一 RapidOCR 實例；CPU 32 核約 1 分鐘/面級。

## 規則檢核（方案 C，直接抓帳本既有錯）
- **統編＝8 碼純數字**，財政部檢核見 SKILL.md「統編校驗」節與 `ocr_pilot_diff.py:tax_ok`（權重 [1,2,1,2,1,2,4,1]、和除 5、第 7 碼 7 特例）。別再用舊「字母＋7碼」身分證制演算法驗公司統編（會全數誤報）。
- 統編跨卡同值是**正常**的（同公司分公司/營業所共用），別報異常；只有跨不同集團才可疑。
- email：正則全形比對＋「帳本域名是否出現在 OCR 行」反查（抓 iii→ii 之類漏字）。手機放寬 `+886-0?9xxxxxxxxx` 與中國大陸 `+86 1[3-9]xxxxxxxxx`。
- **繁簡歸一**：v5 rec 偶爾輸出簡體變體（黃→黄），欄位比對前先繁簡歸一再比，否則誤報 missing。

## 三方比對（A×B×現帳）
- 正規化去空白／連字號／「轉 ext.」；電話用純數字序列比對；英文欄常因 det 斷行讀不到整欄 → 判定為 similar 而非 missing（用互為包含關係）；單字符增減＋編輯距離 1＋混淆字符表（l/i→1、o→0、z→2、s→5、b→8、g→9）判 similar。
- verdict：`exact / similar / missing / skip(帳本空)`；vision 有值但帳本缺 → 標「帳本缺、vision有」交 Ed。
- 產出 `staging/pilot_v2/diff_report.json`＋控制台摘要；基線 `ledger_baseline.json` 記帳本 sha，diff 前後核 sha 未動＝沒蓋帳。

## 全數重跑與入帳合併器（staging/full_rerun/）
- `scripts/ocr_full_rerun.py`：104 張全套重 OCR（同試點參數），每張atomic輸出 `ocr_<id>.json`，已存在即跳過＝可中斷續跑。約 64 分鐘/104 張（8 併行）。
- `scripts/ocr_full_merge.py`：預設 dry-run 只出 `merge_report.json`；`--apply` 先 copy 到 `backups/pre-fullmerge-<ts>.json` 再 atomic 寫帳。入帳後**必重跑 dry-run 驗證＝擬改 0 欄**（幂等檢查）。
- 帳本結構是 **flat**：`contacts.json` 頂層 `{version,...,contacts:[...]}`，欄位在每筆最外層（不是嵌 `fields`）；vision 欄名 `tel` ＝帳本欄名 `phone`，讀寫都要 alias。
- 合併裁決（Vision 主、OCR 錨、規則閘門）：
  1. 帳本值≡vision值（norm/純數字比對）→ 不動。
  2. vision null（看不到）→ 保留帳本，**絕不刪值**。
  3. 帳本缺、vision 有且過規則閘門 → 補。
  4. 帳本值有 OCR 原句撐腰（exact/similar）而 vision 值在 OCR 完全不見 → 保留帳本＋標「vision疑誤」交人工，不自動改。
  5. 其餘不一致 → 改採 vision（結構欄未過規則閘門則不寫、列人工）。
  6. notes 只補空、不覆蓋既有備註。
- **規則閘門只做「擋自動改」，永不強改帳本既有值**；regex 必須放寬到現場合法短格式（分機＝`(ext\.?\s*|#)?\d{1,6}`；多號電話、遮罩電話屬帳本常態，只保留不合規標記），否则人工清單全是噪音。
- **依現狀入帳**：Ed 等不及全數據時會喊「暫停，依現狀提供資料更新」→ 立刻 kill 看守、以現有 chunk 跑 `--apply`（缺 vision 的卡合併器本來就保守不動）；「缺料拒寫」只卡 OCR 缺，不卡 vision 缺。後到的 vision chunk 落地後先 dry-run 出 diff 報給 Ed，他點頭才做第二批。
- 看守模式（背景、跨回合）：`while [ $(ls staging/full_rerun/vision_chunk*.json|wc -l) -lt N ]; do sleep 60; done; python3 scripts/ocr_full_merge.py --apply`，background＋notify＋persist_on_release；要提前入帳先 kill 看守再 apply，免得它事後拿新帳本二次觸發。
