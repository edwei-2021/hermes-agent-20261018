# 驗證 3D 重掃版 PDF 內容 + 產出逐筆排除對帳表
from pypdf import PdfReader
import json, os

r = PdfReader(os.path.expanduser(
    "~/HousePurchase/任務3D-高雄市-夢時代近距-透天40年內1800萬-14件-重掃版-2026-11-07.pdf"))
t = "\n".join(p.extract_text() or "" for p in r.pages)
print("pages", len(r.pages), "chars", len(t))
for k in ("20943657", "20948748", "複掛代碼", "結算對帳", "20960525", "明正", "1,800"):
    print(k, k in t)

B = os.path.expanduser('~/Task3/data/d3r')
a = json.load(open(B + '/audit.json'))
lines = ['任務3D 重掃版 結算對帳表（2026-11-07，高雄市 0-2000萬全量掃描 16,494 件）', '=' * 60, '']
lines.append(f"終選 {a['終選']} 件｜候選 {a['候選']} 件｜詳情成功 {a['詳情成功']}｜失敗 {a['詳情失敗']}")
lines += ['', '【排除明細（每筆帶原因碼）】']
for k, v in sorted(a['排除明細'].items(), key=lambda z: z[1]):
    lines.append(f'{k}  {v}')
lines += ['', '【複審：樓層/坪數可疑（非整棟或權狀不足，未入選）】']
for x in a['複審-樓層/坪數可疑']:
    lines.append(f"{x[0]}  {x[1]}" if isinstance(x, list) else str(x[0]))
lines += ['', '【複審：別墅/洋房（任務口徑限透天厝，未入選）】']
for x in a['複審-別墅洋房']:
    lines.append(f"{x[0]}  {x[1]}" if isinstance(x, list) else str(x[0]))
lines += ['', '【複審：屋齡異常】']
for x in a['複審-屋齡異常']:
    lines.append(f"{x[0]}  {x[1]}" if isinstance(x, list) else str(x[0]))
lines += ['', '【複審：距離超過3km（列最近10件）】']
for x in a['複審-超3km(最近10件)']:
    lines.append(f"{x[0]}  {x[1]} km")
lines += ['', '【人工覆審仲裁紀錄】',
          '21136932 旗津瑞竹街4巷：pin 疑飄入水道，瑞竹街位於旗津島西南，實距>3km → 排除 E6',
          '17316914 國光路106巷8號／20898546 五甲二路278巷：DoorDB 門牌命中與標題（草衙道／五甲商圈Y21）互斥，採 591 詳情 pin → 保留',
          '20981837／20856052：標題標示已收訂 → 排除 E1b（20981837 為 11-06 舊清單件）',
          '20792510／21107174：11-06 舊清單件，11-07 全量掃描不在架 → 下架/售出']
p = os.path.expanduser('~/HousePurchase/任務3D-重掃版-結算對帳表-2026-11-07.txt')
open(p, 'w', encoding='utf-8').write('\n'.join(lines))
print('對帳表', len(lines), 'lines →', p)
