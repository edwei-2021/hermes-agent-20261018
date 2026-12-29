# 名片聯絡人管理系統（Contacts Ledger）

 Telegram 群「名片及聯絡人」的聯絡人匯集助理 H 之配套工具：Excel 式本機 web 介面，讀寫本機 JSON 帳本，支援 vCard／CSV 匯入匯出。

> ⚠️ **隱私鐵律**：本 repo **只放程式碼**。所有聯絡人資料（`contacts.json`、`categories.json`、`cards/` 名片影像、`backups/`、`data/`、`staging/`）一律由 `.gitignore` 排除，**永不推上 GitHub**。帳本只存在操作者本機 `~/Contacts/`。

## 檔案結構（本機 `~/Contacts/`）

```
~/Contacts/
├── contacts.json        # 正典帳本（104+ 筆，id 永久編號 C0001 起不重排）
├── categories.json      # 自訂類別（tab 歸類，一筆可屬多類）
├── cards/Cxxxx/         # 每張名片 front.jpg（中文面）/ back.jpg（外文面）
├── data/                # 另存新檔的工作檔
├── backups/             # 存檔前自動快照 auto-*.json ＋ 使用者自備份
└── scripts/
    └── contacts_web.py  # ★ 本 repo 的主程式（純 stdlib，無外部依賴）
```

## 執行

```bash
python3 ~/Contacts/scripts/contacts_web.py 8765
# 瀏覽器開 http://127.0.0.1:8765 （只綁本機，不外曝 LAN）
```

停服務：`ss -ltnp | grep ':8765'` 取 PID 再 `kill`（不要 `pkill -f`）。

## 功能

- **Excel 式表格介面**：底部 tab＝「原始資料」（唯一可增刪改）＋自訂類別 tab（勾選歸類、唯讀過濾視圖，改原始資料即時連動）。
- **檔案模型**：正式帳本／工作檔（另存新檔自動切換）／備份檔（唯讀，開檔瀏覽、存檔導向另存）；上方常駐顯示目前檔名與「已存檔／● 未存檔」狀態。
- **存檔**：寫入前自動快照到 `backups/auto-*.json`；atomic 寫入（先 `.tmp` 再 `os.replace`）；兩段式備份還原。
- **匯出**（瀏覽器下載）：
  - **vCard 3.0 (.vcf)**：UID=id、FN/N、ORG、TITLE、TEL(CELL/WORK/FAX 含分機)、EMAIL、ADR(WORK/HOME)、URL、X-TAXID 統編、X-SOCIALPROFILE（line/wechat/telegram/facebook/linkedin，其他 TYPE → 其他社群）、NOTE（EN公司/EN職稱）、X-OTHER、X-IMPORT-AT/FILE。
  - **CSV (.csv)**：UTF-8 含 BOM（Excel 直開不乱碼），34 欄含「類別」。
  - 有勾選→匯出選取；沒勾→匯出目前 tab 全部。
- **匯入**（.vcf / .csv）：
  - 自動去重：id(UID) → email → 電話（正規化）任一相符即跳過並回報原因。
  - 新人接帳本最大 id 續編；**只進畫面，按💾存檔才寫入**（重新整理即回滾）。
  - 每筆自動寫入 `imported_at`（匯入時間，ISO 到秒）＋ `import_file`（匯入檔名）＋ `source`。
- **「其他」欄 `other_extra`**：收錄對方通訊錄独有欄位（BDAY 生日、PHOTO 相簿、自訂 X- 欄等），一律以 tuples/JSON 形式 `{"原始欄位":"對應資料", ...}` 儲存、顯示、匯入匯出（>20k 大欄位只留標記）。

## API 端點

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/` | 單頁介面 |
| GET | `/api/all` `/api/files` `/api/load?file=` `/api/backups` | 讀帳本／檔案清單／載入／備份清單 |
| GET | `/backupraw/<名>` `/card/C\d{4}/(front|back).jpg` | 備份原文／名片影像 |
| POST | `/api/save` `/api/saveas` `/api/backup` | 存檔（自動快照）／另存／手動備份 |
| POST | `/api/export` `{fmt:'vcf'\|'csv',ids,db,cats}` | 回 attachment 下載檔 |
| POST | `/api/import?fmt=&name=`（body=原始文字） | 回 `{parsed,added,skipped,cats}`，**不落盤** |

## 資料欄位（contacts.json 每筆）

`id, name, name_en, company, company_en, title, title_en, department, mobile, tel, extension, fax, email, line, wechat, telegram, facebook, linkedin, other_social, other_extra, address, address_en, zip, tax_id, website, suffixes, notes, needs_review, review_reason, card{front,back,card_created_date,source_path,stored_dir}, added_at, source, imported_at, import_file, raw, last_verified`

## 開發流程：一律 PR（Ed 規定）

主分支 `main` 保持可随时部署；**任何更新不得直接 push main**，走：

```bash
git checkout -b feat/功能名        # 或 fix/、chore/
# …修改 scripts/contacts_web.py，本機重啟實測…
git add scripts/ && git commit -m "feat: 說明"
git push -u origin feat/功能名
gh pr create --fill
gh pr merge --squash --delete-branch   # 或開 PR 給 Ed 審
```

檢查清單（合併前）：
1. `git status` 確認**沒有**要提交的資料檔（contacts.json／cards／backups 出現即停）。
2. 改完在本機重啟服務並實測 API＋瀏覽器。
3. 合併後本機 `git pull`，重啟服務。

## 版本

- v1 搜尋介面 → v2 Excel 式 tab＋歸類 → v3 三層檔案模型 → v4 匯入／匯出 vcf／CSV → v5 「其他」tuples 欄＋匯入時間／檔名追蹤（本 repo 初始提交）

## 開機自動啟動（systemd user service）
- unit 檔範本：`systemd/contacts-web.service`（用 `
## 開機自動啟動（systemd user service）
- unit 檔範本：`systemd/contacts-web.service`（用 `%h` 展開家目錄）。
- 安裝：`cp systemd/contacts-web.service ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now contacts-web && loginctl enable-linger "$USER"`
- 注意：WSL 本身要起來服務才會跑（linger 讓使用者 systemd 隨 WSL 啟動自動拉起，不需登入 shell）。
