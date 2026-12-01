#!/usr/bin/env python3
# 1108A 法拍追蹤：台北市中正區水源路153之1號1樓（青山園）臺北地院 114司執165110 甲標
# no_agent watchdog 模式：stdout 空＝不通知；stdout 有文字＝狀態改變告警（由 Hermes cron 投递）
# 三來源交叉：uhomes 詳情 / 104透明房訊 / 樹懶生活列表。快照存 state.json，變更才報。
import json
import os
import re
import subprocess
import sys

B = os.path.expanduser('~/TaskTaipei/data/watch_165110')
os.makedirs(B, exist_ok=True)
STATE = B + '/state.json'
LOG = B + '/history.jsonl'

SOURCES = {
    'uhomes': 'https://uhomes.com.tw/foreclosure/detail/13937',
    '104woo': 'https://www.104woo.com.tw/Sales/0918350012/172159',
    'treelazy': 'https://treelazy.com/real-estate/taipei/zhongzheng',
}


def fetch(url):
    try:
        r = subprocess.run(['curl', '-s', '-m', '25', url], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ''
    except Exception:
        return ''


def strip(html):
    t = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>', ' ', html)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t)


def norm_status(s):
    if not s:
        return None
    for k, v in (('待標中', '待標'), ('待拍', '待標'), ('拍定', '已拍定'), ('得標', '已拍定'),
                 ('流標', '流標'), ('撤回', '已撤回'), ('撤銷', '已撤回'), ('應買', '應買階段'),
                 ('承受', '債權人承受'), ('賣出', '已拍定')):
        if k in s:
            return v
    return s.strip()


def norm_round(s):
    if not s:
        return None
    s = s.replace(' ', '')
    if '應買' in s or '特賣' in s or '特拍' in s:
        return '應買/特拍'
    m = re.search(r'第?([一二三四五六1-6])拍', s)
    if m:
        return str({'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6}.get(m.group(1), m.group(1)))
    return None


def parse_uhomes(html):
    t = strip(html)
    d = {}
    m = re.search(r'開\s*標\s*結\s*果\s*(待標中|拍定|流標|撤回|撤銷|應買|債權人承受)', t)
    if m:
        d['status'] = norm_status(m.group(1))
    m = re.search(r'公\s*告\s*底\s*價\s*([0-9,]+)\s*萬', t)
    if m:
        d['price_w'] = int(m.group(1).replace(',', ''))
    m = re.search(r'開\s*標\s*日\s*([0-9]{4}/[0-9]{1,2}/[0-9]{1,2})', t)
    if m:
        d['date'] = m.group(1)
    m = re.search(r'拍\s*次\s*(第?[1-6一二三]拍|應買公告?)', t)
    if m:
        d['round'] = norm_round(m.group(1))
    return d


def parse_104woo(html):
    t = strip(html)
    d = {}
    m = re.search(r'底價\s*\**\s*([0-9,]+)\s*萬', t)
    if m:
        d['price_w'] = int(m.group(1).replace(',', ''))
    m = re.search(r'拍賣日\s*([0-9]{4}/[0-9]{1,2}/[0-9]{1,2})\s*(第?[一二三四五六1-6]拍|應買\S*)', t)
    if m:
        d['date'] = m.group(1)
        d['round'] = norm_round(m.group(2))
    # 「目前拍次」標記行含流標/拍定結果
    m = re.search(r'(第[一二三四]拍｜[^｜]*｜[^｜]*｜[^｜]*｜(拍定|流標|目前拍次|預估拍次))', t)
    if m:
        v = m.group(2)
        if v == '拍定':
            d['status'] = '已拍定'
        elif v == '目前拍次':
            d['status'] = '待標'
    return d


def parse_treelazy(html):
    d = {}
    for row in re.split(r'<tr', html):
        if '水源路153之1號' in row or '水源路153-1號' in row:
            t = strip(row)
            m = re.search(r'([0-9,]+)萬', t)
            if m:
                d['price_w'] = int(m.group(1).replace(',', ''))
            m = re.search(r'第\s*([1-6])\s*拍', t)
            if m:
                d['round'] = m.group(1)
            if '拍定' in t:
                d['status'] = '已拍定'
            elif '流標' in t:
                d['status'] = '流標'
            elif '待拍' in t:
                d['status'] = '待標'
            break
    return d


def main():
    verbose = '--verbose' in sys.argv
    got = {}
    for name, url in SOURCES.items():
        html = fetch(url)
        if not html:
            continue
        try:
            d = {'uhomes': parse_uhomes, '104woo': parse_104woo, 'treelazy': parse_treelazy}[name](html)
            if d:
                got[name] = d
        except Exception as e:
            if verbose:
                print(f'[parse fail {name}] {e}', file=sys.stderr)
    if not got:
        # 全部來源失敗：連續失敗計數，≥6 次（約3天）才報一次，避免網路瞬斷騷擾
        st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        nf = st.get('fetch_fail', 0) + 1
        st['fetch_fail'] = nf
        json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)
        if nf == 6:
            print('【1108A 法拍追蹤】水源路153之1號1樓：追蹤來源連續 6 次全部抓取失敗'
                  '（uhomes/104/樹懶），請人工查 aomp109.judicial.gov.tw 最新公告狀態。')
        return

    merged = {}
    for name in ('uhomes', '104woo', 'treelazy'):
        for k, v in got.get(name, {}).items():
            merged.setdefault(k, v)
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    st['fetch_fail'] = 0
    keys = ('status', 'round', 'price_w', 'date')
    cur = {k: merged.get(k) for k in keys}
    if verbose:
        print('parsed:', json.dumps(got, ensure_ascii=False))
        print('merged:', json.dumps(merged, ensure_ascii=False))
    if 'snap' not in st:
        st['snap'] = cur
        st['sources_seen'] = sorted(got)
        json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)
        if verbose:
            print('baseline saved:', cur)
        return

    old = st['snap']
    diffs = {k: (old.get(k), cur[k]) for k in keys if cur.get(k) and cur[k] != old.get(k)}
    with open(LOG, 'a') as f:
        f.write(json.dumps({'cur': cur, 'src': sorted(got)}, ensure_ascii=False) + '\n')
    if diffs:
        st['snap'] = {**old, **{k: v[1] for k, v in diffs.items()}}
        json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)
        lines = ['【1108A 法拍追蹤｜狀態改變】台北市中正區水源路153之1號1樓（青山園）'
                 '臺北地院 114年度司執字第165110號甲標']
        zh = {'status': '開標結果', 'round': '拍次', 'price_w': '底價(萬)', 'date': '開標日'}
        for k, (a, b) in diffs.items():
            lines.append(f'- {zh[k]}：{a} → {b}')
        s = cur.get('status')
        if s == '已拍定':
            lines.append('→ 本輪已拍定。如要接手只能等债权人承受/其他途徑，建議通知後確認是否停止追蹤。')
        elif s in ('流標', '應買階段'):
            lines.append('→ 可能進入下一拍/應買公告期，請留意新公告之拍次、底價與開標日（本看門狗會持續捕捉）。')
        elif s == '已撤回':
            lines.append('→ 案件遭撤回，請上法院公開資訊網 aomp109 確認原因。')
        lines.append('來源交叉：' + '、'.join(sorted(got)) + '；重大行動前請以 aomp109.judicial.gov.tw 官方公告為準。')
        print('\n'.join(lines))
    elif verbose:
        print('UNCHANGED', cur)


main()
