#!/usr/bin/env python3
# 交付前覆核：保護清單(只查原文出現詞)/簡體殘留/陸詞術語/結構計數/正規化句頭差項
# 用法: python3 rw_verify.py 初稿 改寫稿 [prompt檔或保護清單檔] ；exit 0＝硬訊號全過
import re, sys

def norm(s):
    return re.sub(r'[-–—－\s|#*`>＊]', '', s)

SIMPLIFIED_ONLY = '们这东说还实来为个带质视软件网终错误让记读数据'
TERM_BAD = ['芯片', '智能', '内存', '仿真', '带宽']

draft = open(sys.argv[1], encoding='utf-8').read()
rw = open(sys.argv[2], encoding='utf-8').read()
fail = []

if len(sys.argv) > 3:
    p = open(sys.argv[3], encoding='utf-8').read()
    m = re.search(r'保護清單.{0,20}】(.*?)(?:【原文|原文如下)', p, re.S)
    body = m.group(1) if m else p
    toks = [t.strip() for t in re.split(r'[|｜／\n]', body) if t.strip()]
    checked = [t for t in toks if t in draft]
    nrw0 = norm(rw)
    missing = [t for t in checked if norm(t) not in nrw0]
    print('PROT checked=%d missing=%s' % (len(checked), missing))
    if missing:
        fail.append('保護清單缺詞')

nrw = norm(rw)
hits = {c: rw.count(c) for c in SIMPLIFIED_ONLY if rw.count(c)}
print('SIMP_HITS', hits)
if hits:
    fail.append('簡體殘留')
for w in TERM_BAD:
    n = rw.count(w)
    if n:
        print('TERM_BAD', w, n)
        fail.append('陸詞 ' + w)

def stats(t):
    return (len(re.findall(r'(?m)^#{1,4} ', t)),
            len([l for l in t.split('\n') if l.strip().startswith('|')]),
            len([l for l in t.split('\n') if l.lstrip().startswith(('- ', '* '))]),
            len(norm(t)))

ds, rs = stats(draft), stats(rw)
print('STRUCT draft(heads,rows,bullets,chars)=', ds, ' rw=', rs)
if ds[:3] != rs[:3]:
    fail.append('結構計數不符')
if rs[3] < ds[3]:
    fail.append('字數縮水')

miss = [norm(s)[:18] for s in re.split(r'[。；;]', draft)
        if len(norm(s)) >= 10 and norm(s)[:14] not in nrw]
print('SENT_HEAD_MISSING', len(miss), '（人工抽查清單，非 fail）')
for x in miss[:20]:
    print('  MISS>', x)

print('FAILS', fail if fail else 'NONE — 通過')
sys.exit(1 if fail else 0)
