# 任務5A 11-21 資料橋接：把 t5a1120 工作區產出轉成「基準渲染器 t5a_pdf1113.py」的既有輸入介面（檔名/欄位=11-13/16 原樣），渲染器零改動
import json, os, shutil

D0 = os.path.expanduser('~/Task5/data/t5a')       # 11-13/16 舊資料（只讀）
D1 = os.path.expanduser('~/Task5/data/t5a1120')   # 11-20/21 新管線產出
D2 = os.path.expanduser('~/Task5/data/t5a1121')   # 本次渲染輸入（全新）
os.makedirs(D2, exist_ok=True)


def L(p):
    return json.load(open(p, encoding='utf-8'))


def W(p, o):
    json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


main = L(D1 + '/main.json')
sel5 = L(D1 + '/sel5.json')
main.sort(key=lambda x: (x.get('band') or 99, x['price']))
sel5.sort(key=lambda x: (x.get('band') or 99, x['price']))
W(D2 + '/main.json', main)
W(D2 + '/sel5.json', sel5)
W(D2 + '/final.json', main)
W(D2 + '/final5.json', sel5)
for f in ('verify.json', 'excluded.json', 'excl5.json', 'auc_ch.json', 'auc34_zone.json', 'rents_live.json'):
    shutil.copyfile(D1 + '/' + f, D2 + '/' + f)
# 附錄四：本輪覆核下架件（欄位 id/addr/grp 同舊名規格）
W(D2 + '/gone_in_report_1113.json', L(D1 + '/gone_in_report_1120.json'))
# 信義房屋同規則掛牌（附錄五用）
W(D2 + '/sinyi_items.json', L(D1 + '/sinyi_items.json'))

# 池級雙向 diff（11-13 基線 ↔ 11-20 快照）＋【新增】名單
def pool_ids(p):
    s = set()
    for ln in open(p, encoding='utf-8'):
        try:
            d = json.loads(ln)
            s.add(str(d.get('houseid') or d['id']))
        except Exception:
            pass
    return s


p1113 = pool_ids(D0 + '/台北市_1113.jsonl')
p1120 = pool_ids(D0 + '/台北市_1120.jsonl')
added = sorted(p1120 - p1113)
gone_n = len(p1113 - p1120)
W(D2 + '/added_ids_1113.json', added)
gone_dead = 78  # 本輪 m.591＋桌面頁雙通道覆核確認下架
W(D2 + '/pool_diff_1113.json', {'added_n': len(added), 'gone_n': gone_n,
                                'gone_dead': gone_dead, 'gone_alive': max(gone_n - gone_dead, 0)})
print('BRIDGE_OK', 'added_n', len(added), 'gone_n', gone_n,
      'main', len(main), 'sel5', len(sel5))
