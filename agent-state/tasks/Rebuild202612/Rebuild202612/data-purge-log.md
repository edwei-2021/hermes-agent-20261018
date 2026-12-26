## 2026-12-19 人工核准刪除（Ed TG DM msg 3649「清掉」）
- 池 tlvr_lvr：DELETE records WHERE key='lvr:115S3:a:serial number'（deleted=1，讀回 key_left=0，池 total=5803）
- 根因：首輪掃描 plvr CSV 雙表頭，英文表頭列被誤當資料；parser 已修（commit 4d93c92）
- 依据：L1 SPEC §0-1（無 delete API，硬刪除＝人工核准流程）；刪除前確認 writer_lease 無活躍寫者
- revisions 保留 1 筆未動（§0-3 稽核鏈只 append）
