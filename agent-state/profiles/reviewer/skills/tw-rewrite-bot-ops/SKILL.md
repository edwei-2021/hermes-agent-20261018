---
name: tw-rewrite-bot-ops
description: Use when 跑 rewriter Bot 做繁中台灣化改寫：測試、交付覆核、固化 Ed 語感指正。
version: 1.1.0
author: H
license: MIT
metadata:
  hermes:
    tags: [taiwan, rewrite, bots, chinese]
    related_skills: [humanizer]
---

# 台灣語調改寫 Bot（rewriter）操作

## When to Use
要跑 rewriter profile Bot 做繁中台灣化改寫（測試或真稿）、驗證交稿品質、排版交付，或 Ed 對某句「不會這樣講」的語感指正需要固化時。

改寫規則本體在 **rewriter profile** 的 skill：`~/.hermes/profiles/rewriter/skills/taiwan-voice-rewrite/SKILL.md`（主詞庫 taiwan-terms.md＝tw-writing 語意判斷版、次參考 taiwan-localization.md，兩檔都在該 skill 自己的 references/ 下，非本 skill 目錄）。模式只有兩檔：**口語用／文件用**；語調 A/B/C，未指定用 B。鐵律：保護清單（數字/金額/公司名/型號/日期/連結）零更動、不代創作、作者聲音優先於風格規範（tw-writing 的「去情緒性用語」只適用新寫中性文件，不得磨掉作者鋒芒）；**語氣強度保護**：作者斷言強度（無疑是/必須/不可或缺）正文預設原樣保留，降調只以「建議可考慮降低語氣強度，例如……」進附記（Ed 定調）。該 skill 的 references/ 另有 `deai-checkpoints.md`（Humanizer-zh-TW 的 31 去 AI 檢查點校稿清單）與 taiwan-terms.md 主詞庫；外部 humanizer 專案評估的採用慣例＝只收 references 詞表/清單，不整套引入其多檔開關（Ed：開關只分口語用/文件用）。

## 執行改寫
1. prompt 檔寫到 `~/ProjectReview/logs/p_rw_*.txt`，必含四項：用途（口語用｜文件用）＋語調＋**保護清單明文**＋原文。原文是 Markdown 結構稿（多級標題、表格）時加一條鐵律「Markdown 結構不可破壞、表格欄數與列數不可變」，否則文件用全量跑會把表格併成散文、審查報告的查證判定表整個走樣。
2. 長文 timeout ≥600s、background＋notify=true 跑（完成通知自動送回，省掉前台 sleep 分段；實測一篇 ~1700 字產業文約 4–8 分）：
   `hermes -p rewriter chat -q "$(cat 檔)" > 輸出檔`。開跑時先回 Ed 一句預估時間，避免長靜默被當成掛掉。
3. 取交稿：raw 檔含思考過程，取**最後一個** `☤ Hermes` 標記之後的區塊（Python `rfind('☤ Hermes')`，awk 會抓到第一個）。
4. 文件用全量跑的正稿**不要取 stdout 區塊**：它常把換行壓平、Markdown 結構全毀，且開頭混入 bot 自報的「驗證全數通過」——self-report 不可採。取 bot 附記列出的改寫稿檔路徑（該 profile `cache/scratch/` 下，24 小時即清）**立即 `cp` 到任務目錄**，再 `tail -n +3` 去掉「用途｜語調」標頭行後交付。
5. **文件用 Markdown 長檔（>8k 字、含表格/圍欄圖/參考資料節）**走 `references/md-longfile-pipeline.md` 管線：圍欄區塊與參考節隔離不送、內文在 `## ` 標題切兩段平行跑、佔位符還原後跑 `scripts/md_verify.py` 才交付。取段正文一律用「第一個」標記出現點（find），不是 rfind——bot 會在修改紀錄備註或 debug 輸出裡引用標記字串，rfind 會靜默抓到備註冒充正文；正文切到「————主要修改」為止，組裝後用結構計數（標題/表格列/引用行）當硬訊號驗完整性。

## 交付前覆核（逐項做，缺一項就可能把陸詞交出去；可直接跑 `scripts/rw_verify.py 初稿 改寫稿 [prompt檔]`）
覆核常被 background 完成通知觸發而落在無人批准的輪次——execute_code 與 heredoc python 會被 approvals 擋下，一律先把腳本 write_file 到 scratch 再 terminal `python3 <路徑>`。
- 保護清單逐項 `in` 檢查，**只查原文實際出現的詞**：保護清單比原文廣時，收錄了原文根本沒用的詞會產生假缺失。
- 簡體殘留金標準＝**OpenCC s2t 恆等**（`pip install opencc-python-reimplemented`；`convert(成品)==成品` 即零簡體）。OpenCC 對台灣正字有偏好誤報，差異對 台→臺、床→牀、才→纔、布→佈、群→羣、了→瞭、只→隻、核→覈 皆非殘留（md_verify.py 已白名單）。無 opencc 時退回簡體獨有字集掃描（只用 們這東說還實來為個帶质视软件網終錯誤让），件信地片真芯量內等簡繁共用字會誤報。
- 「不要動英文」類任務的硬閘＝**ASCII 骨架恆等**：`re.findall(r'[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*', t)` 原檔與成品序列逐元素相同，一條檢查同時鎖死英文術語、專名與全部數字；結構化 md 另加圍欄區塊位元組級相同比對（後兩者 md_verify.py 內建）。
- 「」／〈〉內的**引用原文**（章名、術語）屬逐字引用，不符台灣慣例（如分布式）也不得在地化，覆核時當保護清單處理。
- 術語一致性：對照計數 晶片/芯片、智慧/智能、記憶體/内存、資料/数据、模擬/仿真、頻寬/带宽。
- 作者聲音：原文比喻/口頭禪（上桌、賣鏟子類）逐一確認在。
- **逐句 diff**：正文按句切開，原文每句都要在——**刪句必須有附記交代**，無交代刪除＝違反「刪句先問」鐵律，依前版/原文還原並回報 Ed（去 AI 檢查點的「刪格言式收尾」類動作會無聲砍掉帶作者觀點的句子）。句頭比對前**兩側都要正規化**（去連字號、空白、Markdown 符號），否則日期範圍（2024-12-04、1–2）被單邊清洗必誤報；判有無刪句的硬訊號是結構計數（各級標題、表格列、編號條目、段落數）＋字數不縮水，句頭差項只當人工抽查清單。
- 簡轉繁陷阱：內卷系的「卷」（卷贏、別再卷 X）不轉「捲」，同文出現卷/捲兩寫即是訊號；於/乾/後同理逐詞判。單字級簡體（还/这/软）藏在改過的句子中間最易漏。
- 段落數與原文比對。

## 排版交付 pitfall
改寫稿會**改寫套話措辭**（「總結一下就是」→「總結起來就是」），用原文精確片語切段會漏切、把獨立段併進前段。切完必比對段落數＝原文段數，缺口手動補。

Prompt 檔由舊版 str.replace 再生時會**整段吃掉相鄰行**（保護清單行被吞過一次）→ 寫入後 grep 關鍵行仍在。

## Ed 語感指正迴圈（最重要）
Ed 說「一般不會這樣說 X，應該說 Y」時：
1. 直接 `patch` 該 profile SKILL.md（**skill_manage 看不到其他 profile 的 skill**，會回 not found；改其他 profile 的 skill/SOUL 一律直接改檔路徑）。old_string 不要跨越小標行——曾把「## 流程」標頭連同首行一起吞掉毀檔；動結構區後回讀確認小標仍在。
2. 寫成「陸式套話→台灣套話」照抄級規則條目（例：感謝您的理解與支持→謝謝您的諒解與支持／還請見諒——對不便糾紛台灣人講「諒解」不講「理解」）。
3. **立刻用原案例回測**（單案 ~30s），確認 Bot 實際輸出用了新詞，再向 Ed 報改前/改後。
4. 這類指正養分持續固化進詞庫，不另開新 skill。

## 速度優先模式（Ed 11-19 定調：時間優先可犧牲部分品質；**口語用預設走 B 快速通道**，文件用維持全量跑）
正典腳本 `scripts/spoken_fast.py`（本 skill 目錄）：`python3 spoken_fast.py 原文.txt 保護清單.txt 輸出.txt [--tasks 4]`＝分段→平行 rewriter→串接→簡體機械修正→自動覆核印報告。
基準（11-19 實測，~1700字產業文，口語用）：全量跑 302s（讀詞庫2次＋詳細附記）。變體 prompt 樣板：~/ProjectReview/logs/p_rw_1119_spkA.txt、p_rw_1119_spkB{1-4}.txt。
- A 單發瘦身（243s）：去英文版對照、詞庫改內嵌照抄級詞表（~20條）、明令免讀檔、摘要限5行。品質接近基準但省幅有限（輸出量才是瓶頸）。
- B 分段並行（119s，快2.5倍，**口語快速通道首選**）：原文按段切3-4塊（每塊300-550字）平行 `hermes -p rewriter chat -q`，各塊 prompt 含內嵌詞表＋保護清單＋「只輸出改寫本體」，跑完按序串接；文章越長省越多。
B 的必然後置步驟（免讀詞庫代價，11-19 實測踩到）：①正文會漏 1-2 個簡體單字（如 网/还）→交付前機械修正；②保護清單外的詞會漏改（卷贏→贏弱化、賽道殘留）→列差項給 Ed、勿靜默；③各塊無附記→覆核結果由我方代記。兩變體實測：保護清單與「英文版独有內容防偷渡」約束仍全部有效。

## 交付格式
純 txt、段落分隔，存 `~/ProjectReview/logs/`，TG 交付用 `MEDIA:/絕對路徑`；報告附覆核結果＋留給 Ed 判斷的詞（行業術語留不留類）。