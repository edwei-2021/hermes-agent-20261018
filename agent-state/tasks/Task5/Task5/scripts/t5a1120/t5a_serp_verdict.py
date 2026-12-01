# SERP 命中再判定：案件級才算（hit 的 title/url 需含地址的主幹道+巷號），行政區頁丟棄
import json, re

B = '/home/kevin/Task5/data/t5a1120'
CN = {'一': '1', '二': '2', '三': '3', '四': '4', '五': '5', '六': '6', '七': '7', '八': '8', '九': '9'}
def norm(s):
    return re.sub(r'([一二三四五六七八九])段', lambda m: CN[m.group(1)] + '段', s)

def road_keys(addr):
    """從 591 地址與 hit 文字各抽 (主幹道含段, 巷號) 供比對"""
    t = norm(addr)
    m = re.search(r'(?:市|區)(.+)$', t)
    tail = m.group(1) if m else t
    mm = re.match(r'([\u4e00-\u9fa5A-Za-z0-9]+?(?:路|街|道|巷)(?:\d+段)?)(\d+巷)?(\d+弄)?', tail)
    if not mm:
        return None
    road = mm.group(1)
    if not re.search(r'\d+段$', road):
        road = re.sub(r'(路|街|道)$', '', road)
    lane = mm.group(2) or ''
    return road, lane

def hit_level(h, addr):
    """hit 是否案件級：文字需含同主幹道；有巷號則巷號也需一致"""
    txt = norm(h['t'] + ' ' + h['u'])
    k = road_keys(addr)
    if not k:
        return False
    road, lane = k
    road_core = re.sub(r'\d+段$', '', road)
    if road not in txt:
        # 主幹道需整段一致（含段），或主幹道名（不含段）在 text 且 text 未出現其他段
        if road_core not in txt:
            return False
    if lane:
        return lane in txt
    # 無巷號的地址：要求 text 出現該路名＋「號」才算案件級
    return bool(re.search(re.escape(road) + r'.{0,12}號', txt) or re.search(re.escape(road_core) + r'\d+號', txt))

out = {'AUCTION_CLUE': {}, 'CLEAN': []}
for ln in open(B + '/serp.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    strong = [h for h in r['hits'] if hit_level(h, r['addr'])]
    if strong:
        out['AUCTION_CLUE'][r['id']] = {'addr': r['addr'], 'hits': strong[:2]}
    else:
        out['CLEAN'].append(r['id'])
json.dump(out, open(B + '/serp_verdict.json', 'w'), ensure_ascii=False, indent=1)
print('已判:', len(out['AUCTION_CLUE']) + len(out['CLEAN']), '| 案件級法拍線索', len(out['AUCTION_CLUE']), '| 無事', len(out['CLEAN']))
for k, v in out['AUCTION_CLUE'].items():
    print('CLUE', k, v['addr'], '|', v['hits'][0]['t'][:55])
