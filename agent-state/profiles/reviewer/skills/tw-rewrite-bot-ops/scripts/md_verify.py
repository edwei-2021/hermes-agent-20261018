#!/usr/bin/env python3
"""台灣化改寫成品覆核（Markdown 結構檔）：ASCII 骨架恆等、OpenCC 簡體金標準、結構計數、圍欄區塊位元組級相同、內部標記洩漏。
用法: python3 md_verify.py 原檔.md 成品.md [附加禁止字串 ...]；exit 0=PASS。
簡體金標準需 opencc: pip install opencc-python-reimplemented（缺則跳過並警告）。
"""
import re
import sys


def toks(t):
    return re.findall(r'[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*', t)


def counts(t):
    return (len(re.findall(r'(?m)^#{1,6} ', t)), t.count('\n|'), t.count('\n> '))


def main():
    src = open(sys.argv[1], encoding='utf-8').read()
    out = open(sys.argv[2], encoding='utf-8').read()
    banned = list(sys.argv[3:]) + ['FENCED_BLOCK', 'MERMAID_BLOCK', 'session_id',
                                   '————主要修改', '改寫稿全文', '__BODY__', '__N__']
    ok = True
    a, b = toks(src), toks(out)
    ident = a == b
    ok &= ident
    print(f'ASCII骨架(英文/數字): {len(a)}->{len(b)} 恆等={ident}')
    if not ident:
        import difflib
        for d in list(difflib.unified_diff(a, b, lineterm=''))[:40]:
            print(d)
    fa, fb = re.findall(r'```.*?```', src, re.S), re.findall(r'```.*?```', out, re.S)
    print(f'圍欄區塊: {len(fa)}->{len(fb)} 位元組級相同={fa == fb}')
    ok &= fa == fb
    try:
        from opencc import OpenCC
        conv = OpenCC('s2t').convert(out)
        pairs = (sorted({(x, y) for x, y in zip(out, conv) if x != y})
                 if len(conv) == len(out) else 'LEN_DIFF')
        LEGIT = {('台', '臺'), ('床', '牀'), ('才', '纔'), ('布', '佈'), ('群', '羣'),
                 ('了', '瞭'), ('只', '隻'), ('核', '覈')}
        residue = [p for p in pairs if p not in LEGIT] if pairs != 'LEN_DIFF' else pairs
        print(f'OpenCC s2t 差異(台灣正字偏好已白名單): {pairs} → 真簡體殘留: {residue}')
        ok &= residue == []
    except ImportError:
        print('WARN 無 opencc，簡體金標準未跑（pip install opencc-python-reimplemented）')
    ca, cb = counts(src), counts(out)
    print(f'結構(標題/表格行/引用行): {ca} -> {cb} 相符={ca == cb}')
    ok &= ca == cb
    leak = [m for m in banned if m in out]
    print('內部標記洩漏:', leak or '無')
    ok &= not leak
    print('RESULT:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


main()
