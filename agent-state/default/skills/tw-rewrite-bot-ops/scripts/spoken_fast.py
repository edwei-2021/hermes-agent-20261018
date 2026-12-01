#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口語用快速改寫通道（Ed 11-19 定案：口語用預設走本腳本，時間優先）。
用法: python3 spoken_fast.py <原文.txt> <保護清單.txt> <輸出.txt> [--tasks N] [--profile rewriter]
- 原文.txt: 段落以換行分隔（一段一行）
- 保護清單.txt: 一行一項，逐項鎖住零更動
- 自動: 按字數平衡切塊平行跑 → 串接 → 正文簡體機械修正 → 覆核報告印 stdout，改寫稿寫輸出檔
後置人工步驟不可省: 覆核報告列出的「軟性詞漏改」須轉列給 Ed，勿靜默。
"""
import re, sys, subprocess, tempfile, os
from concurrent.futures import ThreadPoolExecutor

GLOSS = '''【快速詞表(直接照抄級)】芯片→晶片、智能→智慧、內存→記憶體、仿真→模擬、帶寬→頻寬、接口→介面、實時→即時、視頻→影片、硬件→硬體、算法→演算法、信息→資訊、數據→資料、服務器→伺服器、兼容→相容、實訓→實地訓練、乾貨→能用的東西、死鏈→壞掉的連結、一手貨→一手資料、啥→什麼、這事兒→這件事、兄弟→朋友、工位→工站、老齡化→高齡化、兒化音全消、「卷贏/別再卷」的卷不轉捲、「干滿」轉「幹滿」。'''

SIMP = '们这东说还实来为个带质视软件网据拟宽标准国机厂产亿万场写仅暂贴让关间题样种'.replace('件','')  # 只用簡體獨有字；地/件等簡繁共用字會誤報，禁加入
FIXMAP = dict(zip('写仅暂贴场实龄带国机厂万还网', '寫僅暫貼場實齡帶國機廠萬還網'))


def chunk_paras(paras, ntasks):
    total = sum(len(p) for p in paras)
    target = max(300, total // ntasks + 1)
    chunks, cur, clen = [], [], 0
    for p in paras:
        if cur and clen + len(p) > target and len(chunks) < ntasks - 1:
            chunks.append(cur); cur, clen = [], 0
        cur.append(p); clen += len(p)
    if cur: chunks.append(cur)
    return chunks


def run_chunk(args):
    i, prompt, profile, tmpdir = args
    out = os.path.join(tmpdir, f'c{i}.txt')
    with open(out, 'w', encoding='utf-8') as f:
        subprocess.run(['hermes', '-p', profile, 'chat', '-q', prompt],
                       stdout=f, stderr=subprocess.DEVNULL, timeout=900)
    raw = open(out, encoding='utf-8', errors='replace').read()
    p = raw.rfind('☤ Hermes')
    if p >= 0:
        nl = raw.find('\n', p); raw = raw[nl + 1:]
    j = raw.find('Resume this session with')
    if j > 0:
        k = raw.rfind('─', 0, j); raw = raw[:k]
    raw = '\n'.join(l for l in raw.strip().split('\n') if l.strip('─═ '))
    return raw.strip()


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('prot'); ap.add_argument('dst')
    ap.add_argument('--tasks', type=int, default=4)
    ap.add_argument('--profile', default='rewriter')
    a = ap.parse_args()

    paras = [p.strip() for p in open(a.src, encoding='utf-8').read().split('\n') if p.strip()]
    prot = [x.strip() for x in open(a.prot, encoding='utf-8').read().split('\n') if x.strip()]
    prot_line = '【保護清單(零更動)】' + '、'.join(prot)
    chunks = chunk_paras(paras, a.tasks)
    prompts = []
    for i, ch in enumerate(chunks):
        prompts.append(f'''【任務】把下面段落改寫成台灣口語（演講稿調、語調 B；用途：口語用）。速度優先：不讀任何檔案、不附任何說明，只輸出改寫後的段落文字本身（段與段之間空一行），不寫編號、不寫標題。
{GLOSS}
{prot_line}
規則：逐句保留、不刪句、不新增內容；保護清單詞一個字都不能動。
【待改寫段落】
{chr(10).join(ch)}
''')
    import time
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        with ThreadPoolExecutor(max_workers=len(chunks)) as ex:
            parts = list(ex.map(run_chunk, [(i, p, a.profile, td) for i, p in enumerate(prompts)]))
    secs = int(time.time() - t0)
    full = '\n\n'.join(parts)
    fixed = ''.join(FIXMAP.get(c, c) for c in full)
    body_simp = sorted({c for c in fixed if c in SIMP})
    with open(a.dst, 'w', encoding='utf-8') as f:
        f.write(f'【rewriter 口語快速通道｜{len(chunks)}塊並行｜{secs}秒】\n\n' + fixed + '\n')

    src_text = '\n'.join(paras)
    miss = [p for p in prot if p in src_text and p not in fixed]  # 只查原文真的出現的項
    term = {t: fixed.count(t) for t in ['芯片', '智能', '带寬', '带宽', '仿真', '接口', '實時', '視頻', '硬件', '數據', '實訓', '賽道', '閉環', '信息'] if fixed.count(t)}
    print(f'== 覆核 == 用時{secs}s｜段落{len(paras)}→{len(chunks)}塊→正文段落{len(fixed.split(chr(10)+chr(10)))}')
    print('保護清單 missing:', miss or 'NONE')
    print('簡體機械修正後殘留(需人工判斷):', body_simp or 'NONE')
    print('陸詞殘留(軟性漏改，轉列給Ed):', term or 'NONE')
    print('卷:', fixed.count('卷'), '捲(應0):', fixed.count('捲'), '| 交付:', a.dst)


if __name__ == '__main__':
    main()
