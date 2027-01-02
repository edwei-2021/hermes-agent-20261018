"""591售詳情頁解析正典（fetch_details_0101a 與手機收件 ingest_sale_0101a 共用，改一處两边同步生效）"""
import json
import re

LABEL_PAIRS = re.compile(
    r'attribute-title[^>]*>([^<]{1,20})</[^>]+>\s*(?:<[^>]+>)*\s*<[^>]*attribute-(?:text|more)[^>]*>([^<]{1,60})<')

def extract_all(html):
    """全欄直通：ld+json 整節＋n-decorate-works 屬性＋所有 detail-house-key 標籤對。"""
    out = {}
    # 1) ld+json Apartment 節點整包（含 geo/floorSize/numberOfRooms/address...）
    for blk in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        for g in d.get("@graph", []):
            t = g.get("@type")
            types = t if isinstance(t, list) else [t]
            if any(x in ("Residence", "ResidentialBuilding", "Apartment", "Product") for x in types):
                out["ld_apartment"] = g
                break
    # 2) 格局：n-decorate-works room/hall/bath/size
    m = re.search(r"<n-decorate-works([^>]{1,400})>", html)
    if m:
        at = dict(re.findall(r'([a-z-]+)="([^"]{1,40})"', m.group(1)))
        if at.get("room") and at.get("hall"):
            out["廳房數量"] = f'{at["room"]}房{at["hall"]}廳'
        if at.get("bath"):
            out["衛浴數量"] = f'{at["bath"]}衛'
        if at.get("size"):
            out["decorate_size"] = at["size"]
        if at.get("region-id"):
            out["region_id"] = at["region-id"]
    # 3) detail-house-key 標籤→值（值有隔字空格，去空格）
    for mm in re.finditer(r'detail-house-key"[^>]*>([^<$]{2,12})</', html):
        label = re.sub(r"\s+", "", mm.group(1)).replace("：", "")
        if not label or label.startswith("$"):
            continue
        seg = "<" + html[mm.end():mm.end() + 500]  # 標籤正規表達式的 </ 吃掉了 <
        txt = re.sub(r"<[^>]+>", "|", seg)
        if "：" not in txt and ":" not in txt:
            continue
        after = re.split(r"[：:]", txt, 1)[1]
        # 值＝「：」後第一個有意義片段（隔字渲染：每個字可能各佔一行，單字片段需併字）
        chunks = [re.sub(r"\s+", "", c) for c in re.split(r"\|{1,}|(?:\s{2,})", after)]
        val = ""
        started = False
        for c in chunks:
            if not c:
                continue
            if not started:
                if not re.search(r"[\u4e00-\u9fff0-9]", c):
                    continue
                val, started = c[:40], True
                if len(c) > 1:
                    break
                continue
            # val 開頭為單字：併後續單字片段直到多字片段
            if len(c) == 1 and re.match(r"[\u4e00-\u9fff0-9]", c) and len(val) < 4:
                val += c
                continue
            break
        if val and label not in out:
            out[label] = val
    # 4) 兜底文字格局 + keyNo + title
    t = re.sub(r"<[^>]+>", " ", html)
    if "廳房數量" not in out:
        m = re.search(r"(\d+)\s*房\s*(\d+)\s*廳", t) or re.search(r"(\d+)室(\d+)廳", t)
        if m:
            out["廳房數量"] = f"{m.group(1)}房{m.group(2)}廳"
    m = re.search(r'"keyNo"\s*:\s*"?(\d{6,10})', html)
    if m:
        out["keyNo"] = m.group(1)
    m = re.search(r"<title>([^<]{1,80})", html)
    if m:
        out["title_tag"] = m.group(1).strip()
    return out
