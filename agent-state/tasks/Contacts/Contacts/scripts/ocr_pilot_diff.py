# Pilot diff: OCR-v2(2x upscale) vs vision LLM vs 現帳本 + 規則檢核(C)
# 輸出 staging/pilot_v2/diff_report.json ＋ 控制台摘要。不寫帳本。
import json, os, re, glob

BASE = os.path.expanduser("~/Contacts/staging/pilot_v2")
IDS = ["C0007","C0021","C0038","C0047","C0048","C0059","C0061","C0071","C0085","C0101"]
KEYS = ['name','name_en','company','company_en','title','title_en','department','mobile','tel','extension','fax','email','address','address_en','tax_id','website']

def norm(s):
    if s is None: return ""
    s = str(s)
    return re.sub(r'[\s\-–—()（）轉 ext.]+', '', s).lower()

def digit_norm(s):
    return re.sub(r'\D', '', str(s or ''))

def confusable_equal(a, b):
    """考慮常見 OCR 混淆字符的宽松相等"""
    M = {'l':'1','i':'1','o':'0','o':'0','z':'2','s':'5','b':'8','g':'9','，':',','O':'0'}
    na = ''.join(M.get(ch, ch) for ch in norm(a))
    nb = ''.join(M.get(ch, ch) for ch in norm(b))
    if na == nb: return True
    # 編輯距離 1（單字符漏/錯）
    if abs(len(na)-len(nb)) <= 1 and len(na) >= 4:
        shorter, longer = (na, nb) if len(na) <= len(nb) else (nb, na)
        i = 0
        while i < len(shorter) and shorter[i] == longer[i]: i += 1
        if shorter[i:] == longer[i + (len(longer)-len(shorter)):]:
            return True
    return False

# 統編：8 碼純數字（財政部 112/4 新制）：權重 1,2,1,2,1,2,4,1，乘積各位數和總和可被 5 整除
# 特例：第 7 碼為 7 時該位貢獻可視為 0 或 1
def tax_ok(v):
    if not v: return None
    v = re.sub(r'[\s\-]', '', str(v))
    if not re.fullmatch(r'[0-9]{8}', v):
        return "格式異常（應為 8 碼純數字）"
    w = [1, 2, 1, 2, 1, 2, 4, 1]
    ds = lambda p: p // 10 + p % 10
    base = sum(ds(int(d) * k) for d, k in zip(v, w))
    if base % 5 == 0: return "OK"
    if v[6] == '7':
        c = ds(7 * 4)
        if (base - c) % 5 in (0, 4): return "OK"
    return "檢查位不符（可能打錯/辨識錯一碼）"

email_pat = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')

def ocr_lines(cid):
    fp = os.path.join(BASE, f"ocr_{cid}.json")
    if not os.path.exists(fp): return None
    j = json.load(open(fp, encoding="utf-8"))
    lines = []
    for side in ("front","back"):
        s = j["sides"].get(side)
        if s:
            for ln in s["lines"]:
                lines.append(ln["text"])
    return lines

def field_in_ocr(val, lines):
    """回傳: 'exact' / 'similar'(近似但不同字) / 'missing' / 'nodata'"""
    if not val: return "skip"
    nv = norm(val)
    for t in lines:
        nt = norm(t)
        if nv and nv in nt: return "exact"
    # 數字欄用數字序列比對
    dv = digit_norm(val)
    if len(dv) >= 6:
        for t in lines:
            if dv in digit_norm(t): return "exact"
            if confusable_equal(dv, digit_norm(t)) if len(digit_norm(t)) >= 6 else False: return "similar"
    for t in lines:
        if confusable_equal(val, t): return "similar"
        # 長欄位（地址/公司）：包含關係反查
        nt = norm(t)
        if len(nv) >= 8 and nt and nt in nv: return "similar"
    return "missing"

report = {}
for cid in IDS:
    lines = ocr_lines(cid)
    base = json.load(open(os.path.join(BASE, "ledger_baseline.json"), encoding="utf-8"))
    led = base["cards"].get(cid, {})
    vis = None
    for chunk in ("A","B"):
        fp = os.path.join(BASE, f"vision_chunk{chunk}.json")
        if os.path.exists(fp):
            for c in json.load(open(fp, encoding="utf-8")):
                if c.get("id") == cid: vis = c
    row = {"ledger_vs_ocr": {}, "vision_vs_ledger": {}, "rule_flags": {}, "ocr_lines": len(lines) if lines else 0}
    if lines:
        for k in KEYS:
            row["ledger_vs_ocr"][k] = field_in_ocr(led.get(k), lines)
    if vis:
        for k in KEYS:
            lv, vv = led.get(k), vis.get(k)
            if not vv and not lv: continue
            if not vv: row["vision_vs_ledger"][k] = "vision未見"
            elif not lv: row["vision_vs_ledger"][k] = "帳本缺、vision有：" + str(vv)
            elif norm(lv) == norm(vv) or (digit_norm(lv) and digit_norm(lv) == digit_norm(vv)):
                row["vision_vs_ledger"][k] = "一致"
            else:
                row["vision_vs_ledger"][k] = f"不一致 帳[{lv}] vs vision[{vv}]"
    # 規則檢核（對帳本值）
    em = led.get("email")
    if em and not email_pat.fullmatch(em.strip()):
        row["rule_flags"]["email"] = "格式異常: " + em
    mb = led.get("mobile")
    if mb and not re.match(r'^(\+886[-\s]?0?9|09)\d{2}[-\s]?\d{3}[-\s]?\d{3}$|^(\+86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}$', mb.strip()):
        row["rule_flags"]["mobile"] = "格式異常: " + mb
    tx = led.get("tax_id")
    if tx:
        r = tax_ok(tx)
        if r != "OK": row["rule_flags"]["tax_id"] = f"{tx}: {r}"
    if lines and em:
        dom = em.split("@")[-1].lower()
        if not any(dom in t.lower() for t in lines):
            row["rule_flags"]["email_domain_ocr"] = "帳本 email 域名未見於 OCR 文字: " + dom
    report[cid] = row

json.dump(report, open(os.path.join(BASE, "diff_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 摘要
print(f"{'id':6} {'OCR缺欄(帳本有但OCR看不見)':38} {'vision不一致':28} 規則")
for cid, r in report.items():
    miss = [k for k, v in r["ledger_vs_ocr"].items() if v == "missing"]
    sim  = [k for k, v in r["ledger_vs_ocr"].items() if v == "similar"]
    vbad = [k for k, v in r["vision_vs_ledger"].items() if v not in ("一致","vision未見")]
    print(f"{cid:6} miss={','.join(miss) or '-':35} sim={','.join(sim) or '-':20} vdiff={','.join(vbad) or '-':22} rule={r['rule_flags'] or '-'}")
print("\nvision 覆盖:", sum(1 for r in report.values() if r['vision_vs_ledger']), "/10")
