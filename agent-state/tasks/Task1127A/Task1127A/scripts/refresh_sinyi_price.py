#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""信義銷售池現價覆核（Ed 12-03：報告資訊要定期更新；5152MB 2480→2450 事故）。
fetch_sinyi/fetch_park_sinyi 詳情快取只补不刷新→價格凍結。本腳本每期對
sale_sinyi.json＋park_sinyi.json 全部 code 重抓詳情頁現價：
  有變→更新總價萬＋重算單價/每坪；已售出/下架→移出池（watch 層自然走下架偵測）；
  429/超時→保留現值並計數（勿當成下架）。
"""
import json
import re
import time
import requests

D = '/home/kevin/Task1127A/data/'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36'}
SOLD_WORDS = ('已售出', '已成交', '此物件已')


def cur_wan(code):
    """回傳 (狀態, 現價萬)。狀態: ok / gone / sold / retry"""
    try:
        r = requests.get('https://www.sinyi.com.tw/buy/house/' + code, headers=UA, timeout=25)
    except Exception:
        return 'retry', None
    if r.status_code == 404:
        return 'gone', None
    if r.status_code == 429 or r.status_code >= 500:
        return 'retry', None
    if r.status_code != 200:
        return 'retry', None
    t = r.text
    if len(t) < 50000:  # 正常詳情頁 ~350KB，短頁=錯誤/跳頁
        return 'retry', None
    m = re.search(r'"price"\s*:\s*(\d{5,})', t)
    if m:
        return 'ok', round(int(m.group(1)) / 10000)
    m = re.search(r'總價\s*([\d,]+)\s*萬', t)
    if m:
        return 'ok', int(m.group(1).replace(',', ''))
    if any(w in t for w in SOLD_WORDS):
        return 'sold', None
    return 'ok', None  # 200 大頁但無價（特殊刊登）→保留現值


def run(fname, price_key, unit_keys):
    try:
        rows = json.load(open(D + fname, encoding='utf-8'))
    except FileNotFoundError:
        print(fname, '缺檔跳過')
        return
    keep, upd, gone, retry = [], 0, 0, 0
    for i, r in enumerate(rows):
        code = str(r.get('code') or '')
        if not code:
            keep.append(r)
            continue
        st, wan = cur_wan(code)
        time.sleep(0.45)
        if st == 'retry':
            retry += 1
            keep.append(r)
            continue
        if st in ('gone', 'sold'):
            gone += 1
            print('下架移出', fname, code, r.get(price_key), flush=True)
            continue
        old = r.get(price_key)
        if wan and old and abs(wan - old) >= 1:
            r[price_key] = wan
            pg = r.get('權狀坪') or r.get('坪')
            if pg:
                pu = round(wan / pg, 2)
                if '單價' in unit_keys:
                    r['單價'] = str(pu) + ' 萬/坪'
                if '每坪' in unit_keys:
                    r['每坪'] = int(wan * 10000 / pg)
            r['價格覆核日'] = time.strftime('%Y-%m-%d')
            upd += 1
            print('調價', code, old, '→', wan, flush=True)
        keep.append(r)
        if (i + 1) % 50 == 0:
            json.dump(keep, open(D + fname, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)  # 增量落盤，防中途 timeout 丟更新
        if (i + 1) % 60 == 0:
            print(fname, '覆核進度', i + 1, len(rows), flush=True)
    json.dump(keep, open(D + fname, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(fname, '共', len(rows), '調價', upd, '下架移出', gone, '限流保留', retry, flush=True)


run('sale_sinyi.json', '總價萬', ('單價',))
run('park_sinyi.json', '總價萬', ('單價',))
print('SINYI_REFRESH_DONE', flush=True)
