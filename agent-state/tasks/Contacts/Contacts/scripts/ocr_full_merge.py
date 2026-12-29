# 全數重跑入帳合併器：OCR-v2(錨) × Vision(主) × 規則檢核 → 更新 ~/Contacts/contacts.json
# 用法：python3 scripts/ocr_full_merge.py            # dry-run，只出 staging/full_rerun/merge_report.json
#       python3 scripts/ocr_full_merge.py --apply    # 先 auto backup，再 atomic 寫入帳本
# 鐵律：vision null 不刪帳本值；結構欄不过規則不寫；寫前 auto backup；atomic 替換。
import json, os, re, sys, glob, shutil, hashlib, datetime

BASE = os.path.expanduser("~/Contacts/staging/full_rerun")
LEDGER = os.path.expanduser("~/Contacts/contacts.json")
BACKUPS = os.path.expanduser("~/Contacts/backups")
APPLY = "--apply" in sys.argv
KEYS = ['name','name_en','company','company_en','title','title_en','department',
        'mobile','tel','extension','fax','email','address','address_en','tax_id','website',
        'line','wechat','telegram','facebook','linkedin']
STRUCT = {'tax_id','email','mobile','tel','fax','extension'}  # 有硬規則的欄位，不过規則一律不自動改
LED_ALIAS = {'tel': 'phone'}  # 帳本欄名 phone ＝ vision 欄名 tel

def norm(s):
    if s is None: return ""
    return re.sub(r'[\s\-–—()（）轉 ext.]+', '', str(s)).lower()

def digit_norm(s):
    return re.sub(r'\D', '', str(s or ''))

def confusable_equal(a, b):
    M = {'l':'1','i':'1','o':'0','z':'2','s':'5','b':'8','g':'9','，':',','O':'0'}
    na = ''.join(M.get(ch, ch) for ch in norm(a))
    nb = ''.join(M.get(ch, ch) for ch in norm(b))
    if na == nb: return True
    if abs(len(na)-len(nb)) <= 1 and len(na) >= 4:
        shorter, longer = (na, nb) if len(na) <= len(nb) else (nb, na)
        i = 0
        while i < len(shorter) and shorter[i] == longer[i]: i += 1
        if shorter[i:] == longer[i + (len(longer)-len(shorter)):]:
            return True
    return False

def tax_ok(v):
    if not v: return None
    v = re.sub(r'[\s\-]', '', str(v))
    if not re.fullmatch(r'[0-9]{8}', v):
        return "格式異常（應為 8 碼純數字）"
    w = [1,2,1,2,1,2,4,1]
    ds = lambda p: p // 10 + p % 10
    base = sum(ds(int(d)*k) for d, k in zip(v, w))
    if base % 5 == 0: return "OK"
    if v[6] == '7':
        c = ds(7*4)
        if (base - c) % 5 in (0, 4): return "OK"
    return "檢查位不符"

email_pat = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
mobile_pat = re.compile(r'^(\+886[-\s]?0?9|09)\d{2}[-\s]?\d{3}[-\s]?\d{3}$|^(\+86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}$')

def rule_check(k, v):
    """回傳 None=可自動寫；字串=拒寫原因"""
    if v is None or str(v).strip() == "": return None
    s = str(v).strip()
    if k == 'tax_id' and tax_ok(s) not in (None, "OK"): return "統編非純數字/檢查位不符"
    if k == 'email' and not email_pat.fullmatch(s): return "email 格式異常"
    if k == 'mobile' and not mobile_pat.match(s): return "手機格式異常"
    if k in ('tel','fax') and not re.fullmatch(r'[0-9+\-() ]{4,20}', s): return "電話格式異常"
    if k == 'extension' and not re.fullmatch(r'(ext\.?\s*|#)?\d{1,6}', s): return "分機格式異常"
    return None

def ocr_lines(cid):
    fp = os.path.join(BASE, f"ocr_{cid}.json")
    if not os.path.exists(fp): return None
    j = json.load(open(fp, encoding="utf-8"))
    lines = []
    for side in ("front","back"):
        s = j["sides"].get(side)
        if s:
            lines += [ln["text"] for ln in s["lines"]]
    return lines

def in_ocr(val, lines):
    if not val or lines is None: return "nodata"
    nv = norm(val)
    for t in lines:
        if nv and nv in norm(t): return "exact"
    dv = digit_norm(val)
    if len(dv) >= 6:
        for t in lines:
            if dv in digit_norm(t): return "exact"
            if len(digit_norm(t)) >= 6 and confusable_equal(dv, digit_norm(t)): return "similar"
    for t in lines:
        if confusable_equal(val, t): return "similar"
        nt = norm(t)
        if len(nv) >= 8 and nt and nt in nv: return "similar"
    return "missing"

# ── 載入 ──
led_raw = json.load(open(LEDGER, encoding="utf-8"))
cards = led_raw["contacts"] if isinstance(led_raw, dict) and "contacts" in led_raw else (
        led_raw["cards"] if isinstance(led_raw, dict) else led_raw)
by_id = {c["id"]: c for c in cards}
sha_before = hashlib.sha256(open(LEDGER,'rb').read()).hexdigest()[:16]

vision = {}
for fp in sorted(glob.glob(os.path.join(BASE, "vision_chunk*.json"))):
    try:
        for c in json.load(open(fp, encoding="utf-8")):
            if c.get("id"): vision[c["id"]] = c
    except Exception as e:
        print(f"!! {os.path.basename(fp)} 解析失敗: {e}")

report, manual, changes = {}, [], 0
for cid, led in sorted(by_id.items()):
    lines = ocr_lines(cid)
    vis = vision.get(cid)
    row = {"changes": [], "kept": [], "manual": [], "no_vision": vis is None, "no_ocr": lines is None}
    for k in KEYS:
        lk = LED_ALIAS.get(k, k)
        lv, vv = led.get(lk), (vis or {}).get(k) if vis else None
        if vis is None:
            # 無 vision：只在「帳本值違規 且 OCR 有合規近似值」時才敢動 → 太危險，一律人工
            if lv and k in STRUCT and rule_check(k, lv):
                row["manual"].append(f"{k}: 帳本值[{lv}]違規但無 vision 可改")
                manual.append((cid, k, lv, "無vision"))
            continue
        if lv and vv and (norm(lv) == norm(vv) or (digit_norm(lv) and digit_norm(lv) == digit_norm(vv))):
            continue  # 一致
        if not vv:
            if lv and k in STRUCT and rule_check(k, lv):
                row["manual"].append(f"{k}: 帳本值[{lv}]違規、vision 也看不到")
                manual.append((cid, k, lv, "vision未見"))
            elif lv:
                row["kept"].append(f"{k}: vision未見，保留帳本")
            continue
        bad = rule_check(k, vv)
        if bad:
            row["manual"].append(f"{k}: vision值[{vv}] {bad}，不自動入帳")
            manual.append((cid, k, vv, bad))
            continue
        if not lv:
            row["changes"].append({"field": k, "from": lv, "to": vv, "why": "補缺(vision)"})
            continue
        lb, vb = in_ocr(lv, lines), in_ocr(vv, lines)
        if lb in ("exact","similar") and vb == "missing":
            row["kept"].append(f"{k}: 帳本[{lv}]有OCR撐腰、vision[{vv}]OCR不見→保留")
            row["manual"].append(f"{k}: vision疑誤[{vv}]")
            continue
        row["changes"].append({"field": k, "from": lv, "to": vv, "why": f"改採vision(帳OCR={lb}/visionOCR={vb})"})
    # notes 只補空，不覆蓋
    if vis and vis.get("notes") and not led.get("notes"):
        row["changes"].append({"field": "notes", "from": None, "to": vis["notes"], "why": "補空notes"})
    if row["changes"] or row["manual"]:
        report[cid] = row
        changes += len(row["changes"])

json.dump(report, open(os.path.join(BASE, "merge_report.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print(f"vision chunks: {len(vision)} 張｜OCR: {sum(1 for c in by_id if ocr_lines(c))} 張｜"
      f"擬改欄位: {changes}｜人工複核: {len(manual)}｜帳本 sha {sha_before}")

if not APPLY:
    print("（dry-run；加 --apply 才寫帳本）")
    sys.exit(0)

need = [c for c in by_id if ocr_lines(c) is None]
if need:
    print(f"!! 資料未到齊（缺 OCR）：{sorted(set(need))}\n拒絕寫入。")
    sys.exit(2)

ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
os.makedirs(BACKUPS, exist_ok=True)
shutil.copy2(LEDGER, os.path.join(BACKUPS, f"pre-fullmerge-{ts}.json"))
for cid, row in report.items():
    led = by_id[cid]
    for ch in row["changes"]:
        k = ch["field"]
        if k == "notes":
            led["notes"] = ch["to"]
        else:
            led[LED_ALIAS.get(k, k)] = ch["to"]  # flat 結構：欄位在最外層；tel→phone
tmp = LEDGER + ".tmp"
json.dump(led_raw, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace(tmp, LEDGER)
sha_after = hashlib.sha256(open(LEDGER,'rb').read()).hexdigest()[:16]
print(f"✅ 已入帳：改 {changes} 欄｜sha {sha_before} → {sha_after}｜backup: backups/pre-fullmerge-{ts}.json")
