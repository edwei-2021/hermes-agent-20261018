---
name: gov-plan-review
description: Use when Ed 丢研究计画/申请书要审：抽全文、逐笔查证的、致命问题先报。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [research-review, gov, citations, taiwan]
---

# 政府研究计画（申请书）审查

## When to Use
Ed 丢研究计画／申请书／标案计画书（多为 docx/pdf）要求分析或审查。立场：找出会让计画失败的缺陷，每条给可行动的改善方向；只审不代笔。

## 流程
1. **全文抽取落档**：大型 docx/pdf 不要直接 read_file——回传的抽取文字会被 context 压缩器砍掉中段（表面 truncated:false，实际只剩头尾），分析前必先进档再分段读：terminal 以 zipfile 读 `word/document.xml`、`re.sub(r'<[^>]+>','',xml)` 去标签、反转义 entities，写 `~/ProjectReview/logs/<case>_text.txt`（python-docx 可用时逐段更干净），再 read_file 分段。
2. **引用全部变查证清单**：标准编号＋版次、法条、市场数据、软体版本与 EOL、文献，逐笔 web 查证并记判定（通过／不精确／查证失败）。iso.org 的搜索结果页直接给版次、发布日、stage 码与摘要——**读摘要里的 self-exclusion 声明**（如 ISO 18646 系列「not applicable for the verification or validation of safety requirements」），防止计画把性能标准误用作安全验证依据。软体生命周期查 endoflife.date。查证日期与计画申请日期要互对：计画引当年新发布标准可能比审查者记忆新，搜过再判「过时」。
3. **数字重算**：以文件引用的两端点自行重算 CAGR／倍数（比值^(1/N)-1）；重算与文件自报的倍数一致但与绝对值矛盾 → 数量级错误线索，回查该来源用倍数去锚正确量级。表格项次实际点数一遍，对正文宣称数。
4. **市场数据归因**：每笔定 publisher 与统计范围（台数≠金额；不同口径可差 3 倍）；报告用三列表（申请书引用／查证结果／判定）。无出处的引用「内部自洽」≠来源真实——自洽与「找到出处」是两个判定。
5. **形式要件与物理自洽**：预算栏、主持人资料、勾选框、期程格式——空白即致命程序缺陷；一年期政府案逐季查点对齐采购物理（客製精密仪器交期 3–9 个月＋公开招标程序，第一分季完成「采购作业」基本不成立）。
6. **隐含假设表**：把未写出的前提逐条列成表，标成立／存疑／很可能不成立。
7. **报告结构**：正常报告体（Ed 未要求就不套致命／重要／建议分级标尺，但顺序照致命在前）；每个缺陷附「改善：」具体动作；开头先一段公道话点出真优点；引计画原文带出處段落；全文以一句话总评收尾。
8. **送出前洩露面清點**（文件將流出團體外時必做，三層）：檔性中繼資料（docProps core.xml＋app.xml 的作者／最後修改者／標題欄——標題欄常是內部文件名）、內嵌 word/media 圖片逐張 vision 目視（有無個資、簽名、機構 Logo）、過程產出物（審查報告、抽取稿、log）確認不隨附件流出。命中但 Ed 授權只到審查或改引用時→**不清除、不動，列報由 Ed 決定**（最小變動原則）。場域照片要辨實拍與 3D 渲染／AI 生成（光線過滑、細節不真實）：渲染圖不構成「場域既存」證據，要求實拍照或租約。
9. **交付**：初稿存 `~/ProjectReview/logs/`，文件用模式全量跑 rewriter（见 skill tw-rewrite-bot-ops；Markdown 结构草稿的保护铁律照该 skill），取回后交付前覆核——保护清单至少含计画名称、人名、机构名、金额、日期、法条编号；开跑时先给 Ed 一段「初稿结论抢先看」＋预估时间，避免长静默。正稿取 bot 落档的改写稿文件、不用 stdout 区块（会被压平毁掉 Markdown）；覆核一律自己跑（bot 自报「验证通过」是 self-report），逐项脚本见 tw-rewrite-bot-ops 的 `scripts/rw_verify.py`。

## Pitfalls
- Ed 要求「修稿」時：只在授權範圍內用 Word 追蹤修訂（w:ins／w:del，做法見 docx skill 的 references/revisions-and-comments.md §Creating run-level tracked edits）改目標字串，結構、其他段落、中繼資料一概不動；「合理但無法驗證」的引用不是錯誤，不碰；「來源查證失敗」的句子用 del＋ins【查證註記】讓申請方自行決定，不靜默刪數字、不代填假來源。交付前 reject-all／accept-all 雙路徑驗證必跑。
- 內嵌大圖送 vision 目視前先縮到長邊 ≤1400px（PIL）：多 MB PNG 會 timeout；超時圖縮減後換精簡 prompt 重試一次再判定，別把 timeout 當成圖有問題。
- 查证失败就写查证失败，绝不编造文献、数据、法规，也不凭印象放行查不到的引用。
- 审查发现分两类陈述：「我查证的」（附出处）与「我的概估」（明标非报价），两者不得混写。
- 计画的自我定位宣称（「填补国内空白」之类）要先盘政府内既有同域计划与检测体系（如 BSMI 既有 CNS 与检测能量、部会分工），重复建设是委员必砍点。
