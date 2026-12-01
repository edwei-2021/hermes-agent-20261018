# -*- coding: utf-8 -*-
"""跨層單位守衛（每坪單價 scale 自适应）。

背景（5B 事故 2026-11-12）：選股層 unit=price/qz 單位是「萬/坪」，
渲染層直接當「元/坪」印出 → 單價縮小一萬倍且無任何報錯；
分帶 gap 以元為設定時在萬尺度下永不切帶（整章只剩 1 帶）。

規則：
- unit_yuan(v)：<1000 → 萬/坪，×10000 轉元；>=100000 → 已是元/坪，原樣返回；
  1000~100000 之間對台北市住宅為不合理每坪價 → 直接 raise（模糊地帶禁止靜默渲染）。
- unit_wan(v)：一律返萬/坪，供分帶 gap（3 萬/坪）使用。
- selfcheck_units(items, field='unit')：渲染前逐件斷言 5萬~300萬 元/坪，失敗即中止出報。
"""


def unit_yuan(v):
    v = float(v)
    if v < 1000:
        return v * 10000
    if v >= 100000:
        return v
    raise ValueError(f'unit scale ambiguous: {v!r}（既不像萬/坪也不像元/坪，拒絕渲染）')


def unit_wan(v):
    return unit_yuan(v) / 10000


def selfcheck_units(items, field='unit'):
    bad = []
    for x in items:
        v = x.get(field)
        if v is None:
            continue
        y = unit_yuan(v)
        if not (50000 <= y <= 3000000):
            bad.append((x.get('id'), v))
    if bad:
        raise ValueError(f'每坪單價超出合理範圍(5萬~300萬/坪)：{bad[:5]}')
    return True
