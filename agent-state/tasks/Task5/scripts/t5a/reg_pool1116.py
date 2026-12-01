import json, os
P = os.path.expanduser('~/.hermes/data/pool_registry.json')
d = json.load(open(P, encoding='utf-8'))
d['pools']['591目前刊登租盤池'] = {
    'path': '/home/kevin/Task5/data/t5a/rent_live_pool.jsonl',
    'what': '591租屋網 大同/中山/松山 目前刊登中租盤 3,114 件（id/月租/格局/坪/型態/路段/pin座標/刊登天數）',
    'vintage': '2026-11-16 抓取',
    'status': 'POINT_IN_TIME',
    'rule': '刊登狀態是即時快照；禁止沿用舊池作「目前刊登」判定，引用前须重扫或覆核下架；pin 为 591 物件座標（positionRound），距离一律 pin↔pin 直线',
    'updated_by': 'H 2026-11-16（任務5A 租金參考改版）'
}
d['updated'] = '2026-11-16'
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('registry updated:', list(d['pools'].keys()))
