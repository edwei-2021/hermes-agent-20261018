# -*- coding: utf-8 -*-
"""名片資料庫 — Excel 式本機網頁介面（只綁 127.0.0.1，個資不離機）。
tab 模型：「原始資料」為唯一可編輯源；類別 tab 唯讀篩選視圖（同一 id 可屬多類）。
檔案模型（畫面右上顯示目前檔名）：
  - 正式帳本 CANONICAL = ~/Contacts/contacts.json + categories.json
  - 工作檔 dataset     = ~/Contacts/data/<名>.json（單檔含 db+cats，另存新檔產生）
  - 備份檔 backup      = ~/Contacts/backups/<名>.json（唯讀來源）
存檔前一律自動快照到 backups/auto-*.json。
匯入/匯出：.vcf (vCard 3.0) 與 .csv（UTF-8 BOM，Excel 可開）；匯入以 id/email/電話去重。
「其他」欄 other_extra：收錄對方通訊錄独有欄位（BDAY 生日、PHOTO 相簿、自訂 X- 欄等；>20k 大欄位只留標記）。
每筆匯入記錄自動寫入 imported_at（匯入時間）與 import_file（匯入檔名）。
用法: python3 contacts_web.py [port]  預設 8765
"""
import json, os, re, sys, time, csv as csvmod, io, urllib.parse, datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

BASE = os.path.expanduser('~/Contacts')
DB = os.path.join(BASE, 'contacts.json')
CATS = os.path.join(BASE, 'categories.json')
CARDS = os.path.join(BASE, 'cards')
BACKUPS = os.path.join(BASE, 'backups')
DATA = os.path.join(BASE, 'data')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

FIELDS = [
    ('name', '姓名'), ('name_en', '英文名'), ('company', '公司'), ('company_en', '公司(英)'),
    ('title', '職稱'), ('title_en', '職稱(英)'), ('department', '部門'),
    ('mobile', '手機'), ('tel', '市話'), ('extension', '分機'), ('fax', '傳真'),
    ('email', 'Email'), ('line', 'LINE'), ('wechat', '微信'), ('telegram', 'Telegram'),
    ('facebook', 'Facebook'), ('linkedin', 'LinkedIn'), ('other_social', '其他社群'),
    ('address', '地址'), ('address_en', '地址(英)'), ('zip', '郵遞'), ('tax_id', '統編'),
    ('website', '網址'), ('suffixes', '頭銜'), ('notes', '備註'), ('other_extra', '其他'),
    ('last_verified', '最後覆核'), ('source', '來源'), ('imported_at', '匯入時間'),
    ('import_file', '匯入檔名'), ('added_at', '建檔日'),
]
LABEL2KEY = {l: k for k, l in FIELDS}
SOCIAL_KEYS = ['line', 'wechat', 'telegram', 'facebook', 'linkedin']


def atomic_write(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_contacts():
    with open(DB, encoding='utf-8') as f:
        return json.load(f)


def load_cats():
    if os.path.isfile(CATS):
        with open(CATS, encoding='utf-8') as f:
            return json.load(f)
    return {'categories': {}}


def safe_name(name):
    name = re.sub(r'[^\w\u4e00-\u9fff .-]', '_', (name or '').strip())[:80].strip('.')
    return name


def data_path(name):
    name = safe_name(name)
    if not name:
        raise ValueError('檔名不合法')
    if not name.endswith('.json'):
        name += '.json'
    fp = os.path.join(DATA, name)
    if os.path.dirname(os.path.realpath(fp)) != os.path.realpath(DATA):
        raise ValueError('路徑不合法')
    return fp


def backup_path(name):
    name = safe_name(name)
    if not name:
        name = time.strftime('backup-%Y%m%d-%H%M%S')
    if not name.endswith('.json'):
        name += '.json'
    return os.path.join(BACKUPS, name)


def list_json(d):
    os.makedirs(d, exist_ok=True)
    return sorted([f for f in os.listdir(d) if f.endswith('.json') and not f.endswith('.tmp')], reverse=True)


def auto_backup(snapshot):
    stamp = datetime.datetime.now().strftime('auto-%Y%m%d-%H%M%S')
    with open(os.path.join(BACKUPS, stamp + '.json'), 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, ensure_ascii=False)
    return stamp + '.json'


def validate(db, cats):
    ids = [c['id'] for c in db['contacts']]
    if len(ids) != len(set(ids)):
        raise ValueError('id 重複')
    if not all(re.match(r'^C\d{4}$', i) for i in ids):
        raise ValueError('id 格式錯誤')
    idset = set(ids)
    for cname, members in cats.get('categories', {}).items():
        bad = [m for m in members if m not in idset]
        if bad:
            raise ValueError(f'類別「{cname}」有已不存在的 id：{bad[:5]}')
    return ids


# ---------- vCard ----------

def vcf_escape(s):
    return (str(s).replace('\\', '\\\\').replace('\n', '\\n').replace(',', '\\,').replace(';', '\\;'))


def vcf_unescape(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            nxt = s[i + 1]
            out.append('\n' if nxt in ('n', 'N') else nxt)
            i += 2
        else:
            out.append(s[i]); i += 1
    return ''.join(out)


def is_cjk(s):
    return any('\u4e00' <= ch <= '\u9fff' for ch in s)


def to_vcard(c):
    L = ['BEGIN:VCARD', 'VERSION:3.0', 'UID:' + c['id']]
    name, name_en = c.get('name') or '', c.get('name_en') or ''
    fn = ' '.join(x for x in (name, name_en) if x) or c['id']
    L.append('FN:' + vcf_escape(fn))
    if name_en and not is_cjk(name_en):
        parts = name_en.rsplit(' ', 1)
        fam, giv = (parts[1], parts[0]) if len(parts) == 2 else (name_en, '')
        L.append(f'N:{vcf_escape(fam)};{vcf_escape(giv)};;;')
    elif name:
        L.append(f'N:{vcf_escape(name[:1])};{vcf_escape(name[1:])};;;')
    else:
        L.append(f'N:{vcf_escape(fn)};;;;')
    if c.get('suffixes'):
        L.append('X-SUFFIX:' + vcf_escape(c['suffixes']))
    org = c.get('company') or ''
    if c.get('department'):
        org = org + ';' + c['department']
    if org:
        L.append('ORG:' + vcf_escape(org))
    title = c.get('title') or c.get('title_en')
    if title:
        L.append('TITLE:' + vcf_escape(title))
    if c.get('mobile'):
        L.append('TEL;TYPE=CELL:' + vcf_escape(c['mobile']))
    if c.get('tel'):
        ext = f';EXT={vcf_escape(c["extension"])}' if c.get('extension') else ''
        L.append(f'TEL;TYPE=WORK,VOICE{ext}:' + vcf_escape(c['tel']))
    if c.get('fax'):
        L.append('TEL;TYPE=WORK,FAX:' + vcf_escape(c['fax']))
    if c.get('email'):
        L.append('EMAIL;TYPE=INTERNET:' + vcf_escape(c['email']))
    if c.get('address'):
        zipv = vcf_escape(c.get('zip') or '')
        L.append('ADR;TYPE=WORK:;;' + vcf_escape(c['address']) + f';;;{zipv};')
    if c.get('address_en'):
        L.append('ADR;TYPE=HOME:;;' + vcf_escape(c['address_en']) + ';;;;')
    if c.get('website'):
        url = c['website']
        if not url.startswith('http'):
            url = 'https://' + url
        L.append('URL:' + url)
    for k in SOCIAL_KEYS:
        if c.get(k):
            L.append(f'X-SOCIALPROFILE;TYPE={k}:' + vcf_escape(c[k]))
    osoc = c.get('other_social')
    if isinstance(osoc, dict):
        for k, v in osoc.items():
            if k in SOCIAL_KEYS:
                continue
            L.append(f'X-SOCIALPROFILE;TYPE={vcf_escape(k)}:' + vcf_escape(v))
    if c.get('tax_id'):
        L.append('X-TAXID:' + vcf_escape(c['tax_id']))
    note_bits = [b for b in (c.get('notes'), c.get('company_en') and f'EN公司:{c["company_en"]}',
                             c.get('title_en') and f'EN職稱:{c["title_en"]}') if b]
    if note_bits:
        L.append('NOTE:' + vcf_escape('；'.join(note_bits)))
    oe = c.get('other_extra')
    if isinstance(oe, dict) and oe:
        L.append('X-OTHER:' + vcf_escape(json.dumps(oe, ensure_ascii=False)))
    if c.get('imported_at'):
        L.append('X-IMPORT-AT:' + vcf_escape(str(c['imported_at'])))
    if c.get('import_file'):
        L.append('X-IMPORT-FILE:' + vcf_escape(c['import_file']))
    L.append('END:VCARD')
    return '\r\n'.join(L) + '\r\n'


def parse_vcard(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'\n[ \t]', '', text)  # unfold 折行
    c = {}
    for line in text.split('\n'):
        m = re.match(r'^([A-Za-z0-9-]+)((?:;[^:=]+=(?:"[^"]*"|[^:;"\n]*))*)\:(.*)$', line)
        if not m:
            continue
        prop, params, val = m.group(1).upper(), m.group(2) or '', vcf_unescape(m.group(3)).strip()
        if not val or prop in ('BEGIN', 'END', 'VERSION'):
            continue
        pmap = {}
        for pm in re.finditer(r';([A-Za-z0-9-]+)=("[^"]*"|[^;:"]+)', params):
            pmap[pm.group(1).upper()] = pm.group(2).strip('"')
        ptypes = (pmap.get('TYPE', '') or '').upper()
        if prop == 'UID':
            if re.match(r'^C\d{4}$', val):
                c['id'] = val
        elif prop == 'FN':
            c['name'] = val
        elif prop == 'N':
            parts = val.split(';') + ['', '']
            fam, giv = parts[0], parts[1]
            if is_cjk(fam + giv):
                joined = (fam + giv).strip()
                if joined:
                    c.setdefault('name', joined)
            else:
                joined = (giv + ' ' + fam).strip()
                if joined:
                    c['name_en'] = joined
        elif prop == 'TITLE':
            c['title'] = val
        elif prop == 'ORG':
            seg = val.split(';')
            c['company'] = seg[0]
            if len(seg) > 1 and seg[1]:
                c['department'] = seg[1]
        elif prop == 'TEL':
            if 'FAX' in ptypes:
                c['fax'] = val
            elif 'CELL' in ptypes:
                c['mobile'] = val
            else:
                c['tel'] = val
                if pmap.get('EXT'):
                    c['extension'] = pmap['EXT']
        elif prop == 'EMAIL':
            c.setdefault('email', val)
        elif prop == 'ADR':
            parts = val.split(';')
            street = parts[2] if len(parts) > 2 else ''
            if not street:
                continue
            if 'HOME' in ptypes:
                c['address_en'] = street
            else:
                c['address'] = street
                if len(parts) > 5 and parts[5]:
                    c['zip'] = parts[5]
        elif prop == 'URL':
            c['website'] = re.sub(r'^https?://', '', val)
        elif prop == 'NOTE':
            c['notes'] = val
        elif prop == 'X-TAXID':
            c['tax_id'] = val
        elif prop == 'X-SUFFIX':
            c['suffixes'] = val
        elif prop == 'X-SOCIALPROFILE':
            t = (pmap.get('TYPE', '') or 'other').lower()
            if t in SOCIAL_KEYS:
                c[t] = val
            else:
                c.setdefault('other_social', {})[t] = val
        elif prop == 'X-OTHER':
            try:
                oe = json.loads(val)
                if isinstance(oe, dict):
                    c.setdefault('other_extra', {}).update(oe)
            except ValueError:
                for p in val.split(';'):  # 相容舊格式 k=v;k=v
                    i = p.find('=')
                    if i > 0:
                        c.setdefault('other_extra', {})[p[:i].strip()] = p[i + 1:].strip()
        elif prop == 'X-IMPORT-AT':
            c['imported_at'] = val
        elif prop == 'X-IMPORT-FILE':
            c['import_file'] = val
        elif prop == 'CATEGORIES':
            c['_cats'] = [x.strip() for x in val.split(',') if x.strip()]
        else:
            # 對方通訊錄独有欄位（BDAY 生日、PHOTO 相簿、ANNIV、CUSTOM 等）→「其他」
            key = re.sub(r'[=;\n]', '_', prop + (params or ''))[:60]
            v = val if len(val) <= 20000 else f'[略過大欄位 {len(val)} chars：{prop}]'
            c.setdefault('other_extra', {})[key] = v
    return c


# ---------- CSV ----------

def to_csv_bytes(rows, cats):
    out = io.StringIO()
    w = csvmod.writer(out, lineterminator='\r\n')
    w.writerow(['id'] + [l for _, l in FIELDS] + ['類別'])
    for c in rows:
        row = [c.get('id', '')]
        for k, _ in FIELDS:
            v = c.get(k)
            if isinstance(v, dict):
                v = json.dumps(v, ensure_ascii=False)  # tuples 形式 {"原始欄位":"資料",...}
            row.append('' if v is None else str(v))
        row.append('|'.join(cn for cn in cats.get('categories', {}) if c['id'] in cats['categories'].get(cn, [])))
        w.writerow(row)
    return ('\ufeff' + out.getvalue()).encode('utf-8')


def parse_other(s):
    s = (s or '').strip()
    if not s:
        return None
    try:
        o = json.loads(s)
        if isinstance(o, dict):
            return o
    except Exception:
        pass
    o = {}
    for p in re.split(r'[;,、]', s):
        i = p.find(':')
        if i > 0:
            o[p[:i].strip()] = p[i + 1:].strip()
        elif p.strip():
            o['other_%d' % len(o)] = p.strip()
    return o or None


def parse_csv(text):
    text = text.lstrip('\ufeff')
    rdr = csvmod.DictReader(io.StringIO(text))
    if not rdr.fieldnames:
        raise ValueError('CSV 沒有欄位標題列')
    out = []
    for raw in rdr:
        c = {}
        for h, v in raw.items():
            if h is None or v is None or str(v).strip() == '':
                continue
            h = h.strip()
            v = str(v).strip()
            if h == 'id':
                if re.match(r'^C\d{4}$', v):
                    c['id'] = v
            elif h == '類別':
                c['_cats'] = [x.strip() for x in re.split(r'[|,、]', v) if x.strip()]
            elif h in LABEL2KEY:
                k = LABEL2KEY[h]
                c[k] = parse_other(v) if k in ('other_social', 'other_extra') else v
        if any(k for k in c if k not in ('id', '_cats')):
            out.append(c)
    return out


def norm_phone(v):
    return re.sub(r'\D', '', str(v or ''))


def import_records(existing, recs, source_name, fmt_label):
    """去重規則：id / email / 電話(手機或市話前8碼以上相符) 命中即跳過。回傳 (added[(contact,cats)], skipped[])"""
    by_id = {c['id'] for c in existing}
    by_email = {str(c.get('email', '')).lower().strip() for c in existing if c.get('email')}
    by_phone = set()
    for c in existing:
        for k in ('mobile', 'tel'):
            p = norm_phone(c.get(k))
            if len(p) >= 8:
                by_phone.add(p)
    maxn = max([int(c['id'][1:]) for c in existing] or [0])
    added, skipped = [], []
    today = datetime.date.today().isoformat()
    now = datetime.datetime.now().isoformat(timespec='seconds')
    for r in recs:
        cats_list = r.pop('_cats', None)
        email = str(r.get('email', '')).lower().strip()
        phones = {p for p in (norm_phone(r.get('mobile')), norm_phone(r.get('tel'))) if len(p) >= 8}
        rid = r.get('id')
        if rid and rid in by_id:
            skipped.append({'id': rid, 'why': 'id 已存在', 'name': r.get('name', '')}); continue
        if email and email in by_email:
            skipped.append({'id': rid or '', 'why': f'email 重複 ({email})', 'name': r.get('name', '')}); continue
        hit = phones & by_phone
        if hit:
            skipped.append({'id': rid or '', 'why': f'電話重複 ({" ".join(sorted(hit))})', 'name': r.get('name', '')}); continue
        if not any(r.get(k) for k in ('name', 'company', 'email', 'mobile', 'tel')):
            skipped.append({'id': rid or '', 'why': '無姓名/公司/聯絡方式', 'name': ''}); continue
        if not rid:
            maxn += 1
            rid = 'C%04d' % maxn
        c = {'id': rid, 'card': None, 'raw': None, 'needs_review': False, 'review_reason': None,
             'last_verified': None, 'added_at': today, 'source': f'匯入 {fmt_label} {source_name}',
             'other_social': None}
        c.update({k: v for k, v in r.items() if k != 'id'})
        # 匯入追蹤欄永遠以「這次匯入」為準（來源檔案自帶的旧值不覆蓋）
        c['imported_at'] = now
        c['import_file'] = source_name
        if c.get('name_en') and is_cjk(c['name_en']) and not c.get('name'):
            c['name'] = c.pop('name_en')
        added.append((c, cats_list))
        by_id.add(rid)
        if email:
            by_email.add(email)
        by_phone |= phones
    return added, skipped


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body, ctype='application/json; charset=utf-8', extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(n))

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path
        if p == '/':
            self._send(200, PAGE, 'text/html; charset=utf-8')
        elif p == '/api/files':
            self._send(200, json.dumps({'datasets': list_json(DATA), 'backups': list_json(BACKUPS)[:50]}, ensure_ascii=False))
        elif p == '/api/load':
            ref = urllib.parse.parse_qs(u.query).get('file', ['CANONICAL'])[0]
            try:
                if ref == 'CANONICAL':
                    out = {'db': load_contacts(), 'cats': load_cats(),
                           'current': {'kind': 'canonical', 'name': 'CANONICAL', 'label': '正式帳本 contacts.json'}}
                elif ref.startswith('dataset:'):
                    fp = data_path(ref[len('dataset:'):])
                    if not os.path.isfile(fp):
                        raise FileNotFoundError(fp)
                    j = json.load(open(fp, encoding='utf-8'))
                    out = {'db': j['db'], 'cats': j.get('cats', {'categories': {}}),
                           'current': {'kind': 'dataset', 'name': os.path.basename(fp), 'label': '工作檔 ' + os.path.basename(fp)}}
                elif ref.startswith('backup:'):
                    fp = backup_path(ref[len('backup:'):])
                    if not os.path.isfile(fp):
                        raise FileNotFoundError(fp)
                    j = json.load(open(fp, encoding='utf-8'))
                    out = {'db': j['db'], 'cats': j.get('cats', {'categories': {}}),
                           'current': {'kind': 'backup', 'name': os.path.basename(fp), 'label': '備份(唯讀) ' + os.path.basename(fp)}}
                else:
                    raise ValueError('不認識的檔案來源')
                self._send(200, json.dumps(out, ensure_ascii=False))
            except Exception as e:
                self._send(404, json.dumps({'error': f'讀檔失敗：{e}'}))
        elif re.match(r'^/card/C\d{4}/(front|back)\.jpg$', p):
            fp = os.path.join(CARDS, p[len('/card/'):])
            if os.path.isfile(fp):
                with open(fp, 'rb') as f:
                    self._send(200, f.read(), 'image/jpeg')
            else:
                self._send(404, b'not found', 'text/plain')
        else:
            self._send(404, b'not found', 'text/plain')

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        p = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        try:
            if p == '/api/save':
                body = self._body()
                db, cats = body['db'], body['cats']
                target = body.get('target') or {'kind': 'canonical'}
                ids = validate(db, cats)
                if target['kind'] == 'canonical':
                    snap_name = auto_backup({'db': load_contacts(), 'cats': load_cats()})
                    atomic_write(DB, db)
                    atomic_write(CATS, cats)
                elif target['kind'] == 'dataset':
                    fp = data_path(target['name'])
                    snap = json.load(open(fp, encoding='utf-8')) if os.path.isfile(fp) else None
                    snap_name = auto_backup(snap) if snap else None
                    atomic_write(fp, {'db': db, 'cats': cats, 'saved_at': datetime.datetime.now().isoformat(timespec='seconds')})
                else:
                    self._send(400, json.dumps({'error': '備份檔是唯讀來源，請用「另存新檔」'})); return
                self._send(200, json.dumps({'ok': True, 'count': len(ids), 'auto_backup': snap_name}))
            elif p == '/api/saveas':
                body = self._body()
                db, cats = body['db'], body['cats']
                ids = validate(db, cats)
                fp = data_path(body.get('name', ''))
                os.makedirs(DATA, exist_ok=True)
                atomic_write(fp, {'db': db, 'cats': cats, 'saved_at': datetime.datetime.now().isoformat(timespec='seconds')})
                self._send(200, json.dumps({'ok': True, 'count': len(ids), 'name': os.path.basename(fp), 'path': fp}))
            elif p == '/api/backup':
                body = self._body()
                snap = {'db': body['db'], 'cats': body['cats']} if body.get('from_client') else {'db': load_contacts(), 'cats': load_cats()}
                fp = backup_path(body.get('name', ''))
                os.makedirs(BACKUPS, exist_ok=True)
                with open(fp, 'w', encoding='utf-8') as f:
                    json.dump(snap, f, ensure_ascii=False, indent=1)
                self._send(200, json.dumps({'ok': True, 'path': fp}))
            elif p == '/api/export':
                body = self._body()
                fmt = body.get('fmt', 'vcf')
                ids = set(body.get('ids') or [])
                db = body['db']
                rows = [c for c in db['contacts'] if not ids or c['id'] in ids]
                name = safe_name(body.get('name') or 'contacts')
                if fmt == 'vcf':
                    data = '\r\n'.join(to_vcard(c) for c in rows).encode('utf-8')
                    fn, ctype = name + '.vcf', 'text/vcard; charset=utf-8'
                else:
                    data = to_csv_bytes(rows, body.get('cats') or {})
                    fn, ctype = name + '.csv', 'text/csv; charset=utf-8'
                quoted = urllib.parse.quote(fn)
                self._send(200, data, ctype, extra={
                    'Content-Disposition': f"attachment; filename*=UTF-8''{quoted}"})
            elif p == '/api/import':
                fmt = qs.get('fmt', ['csv'])[0]
                fname = qs.get('name', ['檔案'])[0][:60]
                n = int(self.headers.get('Content-Length', 0))
                raw = self.rfile.read(n)
                try:
                    text = raw.decode('utf-8-sig')
                except UnicodeDecodeError:
                    text = raw.decode('big5tw', errors='replace')
                if fmt == 'vcf':
                    cards = []
                    for blk in re.split(r'BEGIN:VCARD', text)[1:]:
                        c = parse_vcard('BEGIN:VCARD' + blk)
                        if c:
                            cards.append(c)
                else:
                    cards = parse_csv(text)
                db = load_contacts()
                added, skipped = import_records(db['contacts'], cards, fname, fmt.upper())
                new_contacts = [c for c, _ in added]
                new_cats = {}
                for c, cats_list in added:
                    for cn in (cats_list or []):
                        new_cats.setdefault(cn, []).append(c['id'])
                self._send(200, json.dumps({'ok': True, 'parsed': len(new_contacts) + len(skipped),
                                            'added': new_contacts, 'skipped': skipped, 'cats': new_cats}))
            else:
                self._send(404, b'not found', 'text/plain')
        except Exception as e:
            self._send(500, json.dumps({'error': str(e)}))

PAGE = r"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>名片資料庫</title><style>
:root{--bg:#0f1218;--card:#171c26;--line:#242c3a;--tx:#dfe6f0;--mut:#8b98ad;--acc:#5aa9ff;--grn:#7fc47f;--red:#ff7b7b;--amber:#ffb45a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.5 -apple-system,"Microsoft JhengHei",sans-serif;display:flex;flex-direction:column;height:100vh}
header{padding:8px 12px;border-bottom:1px solid var(--line);display:flex;gap:8px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0;color:var(--acc)}
#curfile{background:#10141c;border:1px solid var(--line);border-radius:7px;padding:4px 10px;color:var(--grn);font-size:12px;max-width:320px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#curfile.ro{color:var(--amber)}
button{background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:7px;padding:5px 11px;font-size:13px;cursor:pointer}
button:hover{border-color:var(--acc)}button.warn{color:var(--red)}button.pri{background:#1d3a5c;border-color:var(--acc)}
input{background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:7px;padding:5px 9px;font-size:13px;outline:none}
input:focus{border-color:var(--acc)}
#q{width:220px}
#filein{display:none}
#wrap{flex:1;overflow:auto}
table{border-collapse:collapse;white-space:nowrap}
th,td{border:1px solid var(--line);padding:4px 8px;max-width:300px;overflow:hidden;text-overflow:ellipsis}
th{position:sticky;top:0;background:#141926;z-index:3;font-weight:600}
th.sortable{cursor:pointer}th.sorted:after{content:' ▾';color:var(--acc)}
td.edit{cursor:text}td.edit:hover{outline:1px solid var(--acc);outline-offset:-1px}
td .cellin{width:100%;min-width:140px}
td.imgcell{padding:2px;cursor:zoom-in}td.imgcell img{height:52px;border-radius:4px;display:block;background:#fff}
tr.sel td{background:#1c2a3d}tr.need .nm{box-shadow:inset 3px 0 0 var(--amber)}
#tabs{display:flex;align-items:center;gap:2px;padding:6px 10px;background:#10141c;border-top:1px solid var(--line);overflow-x:auto}
.tab{padding:6px 14px;border:1px solid var(--line);border-bottom:none;border-radius:8px 8px 0 0;background:var(--card);color:var(--mut);cursor:pointer;white-space:nowrap}
.tab.on{background:var(--bg);color:var(--acc);border-color:var(--acc);font-weight:700}
.tab .x{margin-left:6px;color:var(--mut)}.tab .x:hover{color:var(--red)}
.tab .cnt{color:var(--mut);font-size:11px;margin-left:4px}
#status{margin-left:auto;color:var(--mut);font-size:12px;white-space:nowrap}
#status.dirty{color:var(--amber)}
#menu{position:fixed;background:var(--card);border:1px solid var(--acc);border-radius:10px;padding:8px;z-index:30;display:none;min-width:240px;max-height:70vh;overflow:auto}
#menu label{display:flex;gap:8px;align-items:center;padding:4px 6px;cursor:pointer}
#toast{position:fixed;bottom:60px;left:50%;transform:translateX(-50%);background:#1d3a5c;border:1px solid var(--acc);padding:8px 18px;border-radius:10px;z-index:40;display:none;max-width:85vw}
#big{position:fixed;inset:0;background:rgba(0,0,0,.9);display:none;align-items:center;justify-content:center;z-index:50;cursor:zoom-out;padding:20px}
#big.on{display:flex}#big img{max-width:96vw;max-height:92vh;border-radius:8px}
#cmp{position:fixed;inset:0;background:rgba(0,0,0,.88);display:none;align-items:center;justify-content:center;z-index:55;padding:16px}
#cmp.on{display:flex}
.cbox{background:#141a24;border:1px solid var(--line);border-radius:12px;max-width:96vw;max-height:94vh;width:1200px;display:flex;flex-direction:column;overflow:hidden}
.chead{display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line);font-size:15px}
#cmpclose{cursor:pointer;font-size:18px;padding:2px 10px;border-radius:6px}
#cmpclose:hover{background:#2a3546}
.cimgs{display:flex;gap:10px;padding:10px;justify-content:center;flex-wrap:wrap}
.cimgs figure{margin:0;text-align:center}
.cimgs figcaption{color:var(--mut);font-size:12px;margin-top:4px}
.cimgs img{max-width:46vw;max-height:52vh;border-radius:8px;cursor:zoom-in;background:#000}
.craw{border-top:1px solid var(--line);padding:8px 14px;overflow:auto;max-height:26vh}
.crawt{color:var(--mut);font-size:12px;margin-bottom:4px}
#cmpraw{white-space:pre-wrap;word-break:break-all;font-size:12px;line-height:1.5;color:#cdd7e5;margin:0;font-family:ui-monospace,Consolas,monospace}
#catnote{padding:4px 12px;color:var(--mut);font-size:12px;border-bottom:1px solid var(--line)}
td.idcell{cursor:pointer;color:var(--acc);white-space:nowrap}
td.idcell:hover{text-decoration:underline}
</style></head><body>
<header>
<h1>📇 名片資料庫</h1>
<span id="curfile" title="目前資料檔案">載入中…</span>
<input id="q" placeholder="搜尋（姓名/公司/email/電話…）" autocomplete="off">
<button id="btnCat" class="pri">🏷 歸類所選</button>
<button id="btnAdd">＋新增名片</button>
<button id="btnDel" class="warn">🗑 刪除所選</button>
<button id="btnSave" class="pri">💾 存檔</button>
<button id="btnSaveAs">🆕 另存新檔</button>
<button id="btnOpen">📂 讀檔案</button>
<button id="btnBak">📦 備份</button>
<button id="btnImp">📥 匯入</button>
<button id="btnExp">📤 匯出</button>
<input type="file" id="filein" accept=".vcf,.csv,text/vcard,text/csv">
<span id="status"></span>
</header>
<div id="catnote"></div>
<div id="wrap"><table id="tbl"></table></div>
<div id="tabs"></div>
<div id="menu"></div>
<div id="toast"></div>
<div id="big" onclick="this.classList.remove('on')"><img id="bigimg"></div>
<div id="cmp"><div class="cbox"><div class="chead"><b id="cmptitle"></b><span id="cmpclose">✕ 關閉</span></div>
<div class="cimgs"><figure><img id="cmpfront" alt="正面"><figcaption>正面（點放大）</figcaption></figure><figure><img id="cmpback" alt="反面"><figcaption>反面（點放大）</figcaption></figure></div>
<div class="craw"><div class="crawt">OCR 原始文字（辨識原樣，比對用）</div><pre id="cmpraw"></pre></div></div></div>
<script>
const $=s=>document.querySelector(s), $$=s=>document.querySelectorAll(s);
let DB=null, CATS=null, CURRENT={kind:'canonical',name:'CANONICAL',label:'正式帳本 contacts.json'}, sel=new Set(), tab=null, dirty=false, sortK=null, sortAsc=true;
const FIELDS=[["name","姓名"],["name_en","英文名"],["company","公司"],["company_en","公司(英)"],["title","職稱"],["title_en","職稱(英)"],["department","部門"],["mobile","手機"],["tel","市話"],["extension","分機"],["fax","傳真"],["email","Email"],["line","LINE"],["wechat","微信"],["telegram","Telegram"],["facebook","Facebook"],["linkedin","LinkedIn"],["other_social","其他社群"],["address","地址"],["address_en","地址(英)"],["zip","郵遞"],["tax_id","統編"],["website","網址"],["suffixes","頭銜"],["notes","備註"],["other_extra","其他"],["last_verified","最後覆核"],["source","來源"],["imported_at","匯入時間"],["import_file","匯入檔名"],["added_at","建檔日"]];
function esc(s){return (s??'').toString().replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function toast(m){const t=$('#toast');t.textContent=m;t.style.display='block';clearTimeout(t.h);t.h=setTimeout(()=>t.style.display='none',5000)}
function setDirty(v){dirty=v;const s=$('#status');s.textContent=v?'● 未存檔':`共 ${DB.contacts.length} 筆 · 已存檔`;s.className=v?'dirty':''}
function renderCur(){const c=$('#curfile');c.textContent='📄 '+CURRENT.label;c.className=CURRENT.kind==='backup'?'ro':''}
async function load(){const r=await fetch('/api/load?file=CANONICAL');const j=await r.json();DB=j.db;CATS=j.cats;CURRENT=j.current;sel.clear();setDirty(false);renderCur()}
function catNames(){return Object.keys(CATS.categories)}
function inCat(id,c){return (CATS.categories[c]||[]).includes(id)}
function fmt(v){if(v==null)return '';if(typeof v==='object')return JSON.stringify(v);return ''+v}
function parseOther(s){s=(s||'').trim();if(!s)return null;try{const o=JSON.parse(s);if(o&&typeof o==='object')return o}catch(e){}const o={};s.split(/[,;、]/).forEach(p=>{const i=p.indexOf(':');if(i>0)o[p.slice(0,i).trim()]=p.slice(i+1).trim();else if(p.trim())o['other_'+Object.keys(o).length]=p.trim()});return o}
function openCmp(c){
  $('#cmptitle').textContent=c.id+'　'+fmt(c.name||'')+(c.company?'｜'+c.company:'');
  const f=c.card&&c.card.front, b=c.card&&c.card.back;
  $('#cmpfront').src=f?'/card/'+c.id+'/front.jpg':''; $('#cmpfront').style.display=f?'':'none';
  $('#cmpback').src=b?'/card/'+c.id+'/back.jpg':''; $('#cmpback').style.display=b?'':'none';
  let t=c.raw?(typeof c.raw==='string'?c.raw:JSON.stringify(c.raw,null,1)):'（本筆無 OCR 原始文字紀錄）';
  if(c.other_extra&&Object.keys(c.other_extra).length)t+='\n—— 「其他」欄 ——\n'+JSON.stringify(c.other_extra,null,1);
  $('#cmpraw').textContent=t;
  $('#cmp').classList.add('on');
}
function closeCmp(){$('#cmp').classList.remove('on')}
$('#cmpclose').onclick=closeCmp;
$('#cmp').onclick=e=>{if(e.target.id==='cmp')closeCmp()};
$('#cmpfront').onclick=$('#cmpback').onclick=e=>{if(e.target.src){$('#bigimg').src=e.target.src;$('#big').classList.add('on')}};
document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeCmp();$('#big').classList.remove('on');$('#menu').style.display='none'}});
function viewRows(){
  let rows=DB.contacts.slice();
  if(tab!==null) rows=rows.filter(c=>inCat(c.id,tab));
  const q=$('#q').value.trim().toLowerCase();
  if(q){const terms=q.split(/\s+/);rows=rows.filter(c=>{const hay=FIELDS.map(([k])=>fmt(c[k])).join(' ').toLowerCase();return terms.every(t=>hay.includes(t))})}
  if(sortK){rows.sort((a,b)=>((''+fmt(a[sortK])).localeCompare(''+fmt(b[sortK]),'zh-Hant-TW'))*(sortAsc?1:-1))}
  return rows;
}
function renderTabs(){
  let h=`<div class="tab ${tab===null?'on':''}" data-t="__raw">📄 原始資料<span class="cnt">${DB.contacts.length}</span></div>`;
  for(const c of catNames()){
    h+=`<div class="tab ${tab===c?'on':''}" data-t="${esc(c)}">📁 ${esc(c)}<span class="cnt">${(CATS.categories[c]||[]).length}</span><span class="x" data-rm="${esc(c)}" title="刪除類別（不刪資料）">✕</span></div>`;
  }
  h+=`<button id="addtab">＋ 新類別</button>`;
  $('#tabs').innerHTML=h;
  $$('.tab').forEach(t=>t.onclick=e=>{
    if(e.target.dataset.rm!==undefined){e.stopPropagation();const n=e.target.dataset.rm;if(confirm(`刪除類別「${n}」？（名片資料不會被刪）`)){delete CATS.categories[n];tab=null;setDirty(true);renderAll()}return}
    tab = t.dataset.t==='__raw'?null:t.dataset.t; sel.clear(); renderAll();
  });
  $('#addtab').onclick=()=>{const n=prompt('新類別名稱');if(n&&n.trim()){const k=n.trim();if(CATS.categories[k])return toast('已有同名類別');CATS.categories[k]=[];tab=k;setDirty(true);renderAll()}};
  const raw=(tab===null);
  $('#btnAdd').style.display=raw?'':'none';
  $('#btnDel').style.display=raw?'':'none';
  $('#catnote').textContent = raw?'「原始資料」＝唯一可編輯的來源；其他類別 tab 唯讀、自動反映這裡的內容。雙擊欄位可編輯；勾選後按「歸類所選」。':'目前類別「'+tab+'」＝唯讀視圖（只顯示、可勾選歸類）；編輯請回「原始資料」tab。';
}
function renderTable(){
  const rows=viewRows();
  const editable = tab===null && CURRENT.kind!=='backup';
  let h='<thead><tr><th><input type="checkbox" id="selall"></th><th>id</th><th class="imgcell">正面</th>';
  for(const [k,l] of FIELDS) h+=`<th class="sortable ${sortK===k?'sorted':''}" data-k="${k}">${l}</th>`;
  h+='</tr></thead><tbody>';
  for(const c of rows){
    const cats=catNames().filter(n=>inCat(c.id,n));
    h+=`<tr data-id="${c.id}" class="${sel.has(c.id)?'sel':''} ${c.needs_review?'need':''}">`;
    h+=`<td><input type="checkbox" class="rowck" data-id="${c.id}" ${sel.has(c.id)?'checked':''}></td>`;
    h+=`<td class="idcell" title="點選：正反面原圖＋OCR 原文對照">${c.id}</td>`;
    h+=`<td class="imgcell" data-img="${c.id}/front"><img loading="lazy" src="/card/${c.id}/front.jpg"></td>`;
    for(const [k] of FIELDS){
      let v=c[k], s=fmt(v), cls=editable?'edit':'';
      if(k==='name'&&c.needs_review)s=`<span class="nm" style="color:var(--amber)">⚠ ${esc(s)}</span>`;
      else s=esc(s);
      if(k==='email'&&v)s=`<a href="mailto:${esc(v)}" onclick="event.stopPropagation()">${esc(v)}</a>`;
      if(k==='notes'&&cats.length)s+=` <span style="color:var(--grn)">[${cats.join(' ')}]</span>`;
      h+=`<td class="${cls}" data-k="${k}">${s}</td>`;
    }
    h+='</tr>';
  }
  h+='</tbody>';
  $('#tbl').innerHTML=h;
  $('#selall').onclick=e=>{viewRows().forEach(c=>e.target.checked?sel.add(c.id):sel.delete(c.id));renderTable()};
  $$('.rowck').forEach(ck=>ck.onclick=e=>{const id=e.target.dataset.id;e.target.checked?sel.add(id):sel.delete(id);e.target.closest('tr').classList.toggle('sel',e.target.checked)});
  $$('th.sortable').forEach(t=>t.onclick=()=>{const k=t.dataset.k;if(sortK===k)sortAsc=!sortAsc;else{sortK=k;sortAsc=true}renderTable()});
  $$('td.imgcell[data-img]').forEach(td=>td.onclick=()=>{$('#bigimg').src='/card/'+td.dataset.img+'.jpg';$('#big').classList.add('on')});
  $$('td.idcell').forEach(td=>td.onclick=()=>{const c=DB.contacts.find(x=>x.id===td.closest('tr').dataset.id);if(c)openCmp(c)});
  if(editable)$$('td.edit').forEach(bindEdit);
}
function bindEdit(td){
  td.ondblclick=()=>{
    if(td.querySelector('input'))return;
    const id=td.closest('tr').dataset.id, k=td.dataset.k;
    const c=DB.contacts.find(x=>x.id===id);
    const inp=document.createElement('input');inp.className='cellin';inp.value=fmt(c[k]);
    td.textContent='';td.appendChild(inp);inp.focus();inp.select();
    const commit=(keep)=>{
      if(keep){
        let v=inp.value.trim();
        if(k==='other_social'||k==='other_extra')v=parseOther(v);
        if(v==='')v=null;
        if(JSON.stringify(c[k])!==JSON.stringify(v)){c[k]=v;setDirty(true)}
      }
      renderTable();
    };
    inp.onblur=()=>commit(true);
    inp.onkeydown=e=>{if(e.key==='Enter')commit(true);if(e.key==='Escape')commit(false)};
  };
}
function renderAll(){renderCur();renderTabs();renderTable()}
function showMenu(anchor,html){
  const m=$('#menu');m.innerHTML=html;m.style.display='block';
  const r=anchor.getBoundingClientRect();m.style.left=Math.min(r.left,innerWidth-270)+'px';m.style.top=(r.bottom+6)+'px';
}
$('#btnCat').onclick=e=>{
  if(!sel.size)return toast('先勾選要歸類的名片');
  let h=`<div style="color:var(--mut);margin-bottom:6px">將選取 ${sel.size} 筆加入/移出類別：</div>`;
  for(const c of catNames()){
    const ids=[...sel];const all=ids.every(i=>inCat(i,c));
    h+=`<label><input type="checkbox" data-c="${esc(c)}" ${all?'checked':''} onchange="toggleCat(this)"> ${esc(c)} <span style="color:var(--mut)">${CATS.categories[c].length}</span></label>`;
  }
  h+=`<div style="border-top:1px solid var(--line);margin-top:6px;padding-top:6px"><input id="newcatin" placeholder="新類別名"><button id="newcatbtn">＋加入新類別</button></div>`;
  showMenu(e.target,h);
  $('#newcatbtn').onclick=()=>{
    const n=$('#newcatin').value.trim();if(!n)return;
    CATS.categories[n]=CATS.categories[n]||[];
    sel.forEach(id=>{if(!CATS.categories[n].includes(id))CATS.categories[n].push(id)});
    setDirty(true);toast(`已將 ${sel.size} 筆加入「${n}」`);$('#menu').style.display='none';renderAll();
  };
};
function toggleCat(ck){
  const c=ck.dataset.c;
  if(ck.checked)sel.forEach(id=>{if(!CATS.categories[c].includes(id))CATS.categories[c].push(id)});
  else sel.forEach(id=>{CATS.categories[c]=CATS.categories[c].filter(x=>x!==id)});
  setDirty(true);renderTable();
}
document.addEventListener('click',e=>{if(!e.target.closest('#menu')&&!e.target.closest('#btnCat')&&!e.target.closest('#btnExp'))$('#menu').style.display='none'});
$('#btnAdd').onclick=()=>{
  if(tab!==null)return toast('只能在「原始資料」tab 新增');
  if(CURRENT.kind==='backup')return toast('備份檔唯讀 — 請先「另存新檔」');
  const maxN=DB.contacts.reduce((m,c)=>Math.max(m,+c.id.slice(1)||0),0);
  const nc={id:'C'+String(maxN+1).padStart(4,'0'),source:'web 手動新增',added_at:new Date().toISOString().slice(0,10),last_verified:null,needs_review:false,review_reason:null,raw:null,card:null,other_social:{}};
  DB.contacts.push(nc);setDirty(true);renderTable();
  const tr=document.querySelector(`tr[data-id="${nc.id}"]`);if(tr)tr.scrollIntoView({block:'center'});
  toast(`已新增 ${nc.id}（雙擊欄位填資料，填完按💾存檔）`);
};
$('#btnDel').onclick=()=>{
  if(tab!==null)return toast('只能在「原始資料」tab 刪除');
  if(CURRENT.kind==='backup')return toast('備份檔唯讀');
  if(!sel.size)return toast('先勾選要刪除的名片');
  if(!confirm(`確定從「原始資料」刪除 ${sel.size} 筆？（會一併從所有類別移出）`))return;
  DB.contacts=DB.contacts.filter(c=>!sel.has(c.id));
  for(const c of catNames())CATS.categories[c]=CATS.categories[c].filter(id=>!sel.has(id));
  toast(`已刪除 ${sel.size} 筆 — 按💾存檔才生效`);
  sel.clear();setDirty(true);renderAll();
};
async function save(){
  if(CURRENT.kind==='backup'){toast('備份檔唯讀，改用「另存新檔」');return saveAs()}
  const r=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({db:DB,cats:CATS,target:{kind:CURRENT.kind,name:CURRENT.name}})});
  const j=await r.json();
  if(j.error)return toast('❌ '+j.error);
  setDirty(false);
  toast(j.auto_backup?`已存檔 ${j.count} 筆 → ${CURRENT.label}（自動備份 ${j.auto_backup}）`:`已存檔 ${j.count} 筆 → ${CURRENT.label}`);
}
$('#btnSave').onclick=save;
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();save()}});
async function saveAs(){
  const n=prompt('另存新檔名（存到 ~/Contacts/data/，之後存檔會存到這個新檔）',CURRENT.kind==='dataset'?CURRENT.name.replace(/\.json$/,''):'');
  if(n===null||!n.trim())return;
  const r=await fetch('/api/saveas',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n.trim(),db:DB,cats:CATS})});
  const j=await r.json();
  if(j.error)return toast('❌ '+j.error);
  CURRENT={kind:'dataset',name:j.name,label:'工作檔 '+j.name};
  setDirty(false);renderCur();
  toast(`已另存 ${j.count} 筆 → ${j.path}（目前檔已切換為 ${j.name}；切回正式帳本用「📂 讀檔案」）`);
}
$('#btnSaveAs').onclick=saveAs;
$('#btnOpen').onclick=async()=>{
  if(dirty&&!confirm('有未存檔修改！讀檔會丟棄它們，繼續？'))return;
  const j=await (await fetch('/api/files')).json();
  const lines=['0. ★ 正式帳本 (contacts.json)'];
  j.datasets.forEach((f,i)=>lines.push(`${i+1}. 📄 ${f}`));
  const off=j.datasets.length+1;
  j.backups.slice(0,20).forEach((f,i)=>lines.push(`${off+i}. 📦 ${f}（備份，唯讀）`));
  if(j.datasets.length===0&&j.backups.length===0)return toast('目前只有正式帳本');
  const pick=prompt('輸入編號或檔名：\n'+lines.join('\n'),'0');
  if(pick===null)return;
  let ref='CANONICAL';const t=pick.trim();const idx=parseInt(t);
  if(t==='0'||(!isNaN(idx)&&idx===0))ref='CANONICAL';
  else if(!isNaN(idx)&&idx>=1&&idx<=j.datasets.length)ref='dataset:'+j.datasets[idx-1];
  else if(!isNaN(idx)&&idx>=off)ref='backup:'+j.backups[idx-off];
  else if(/\.json$/i.test(t)&&j.backups.includes(t))ref='backup:'+t;
  else ref='dataset:'+t;
  const r=await fetch('/api/load?file='+encodeURIComponent(ref));
  if(!r.ok)return toast('❌ '+(await r.json()).error);
  const d=await r.json();
  DB=d.db;CATS=d.cats;CURRENT=d.current;tab=null;sel.clear();setDirty(false);renderAll();
  toast(`已讀取：${d.current.label}（${d.db.contacts.length} 筆）`);
};
$('#btnBak').onclick=async()=>{
  const n=prompt('備份檔名（存到 ~/Contacts/backups/，留空＝自動時間名）','');if(n===null)return;
  const r=await fetch('/api/backup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n,from_client:true,db:DB,cats:CATS})});
  const j=await r.json();toast(j.ok?'已備份目前畫面 → '+j.path:'❌ '+j.error);
};
// ---------- 匯出 vcf / csv ----------
$('#btnExp').onclick=e=>{
  const nSel=sel.size;
  const scoped=nSel?nSel:viewRows().length;
  const scopeTxt=nSel?`選取的 ${nSel} 筆`:`目前${tab?'類別「'+esc(tab)+'」':'「原始資料」'}全部 ${scoped} 筆`;
  const h=`<div style="color:var(--mut);margin-bottom:6px">匯出：${scopeTxt}<br>（下載到瀏覽器下載資料夾）</div>
   <button id="expVcf" style="width:100%;margin-bottom:6px">📇 vCard (.vcf)</button>
   <button id="expCsv" style="width:100%">📊 CSV (.csv，Excel 可開)</button>`;
  showMenu(e.target,h);
  $('#expVcf').onclick=()=>doExport('vcf');
  $('#expCsv').onclick=()=>doExport('csv');
};
async function doExport(fmt){
  $('#menu').style.display='none';
  const ids=sel.size?[...sel]:viewRows().map(c=>c.id);
  if(!ids.length)return toast('沒有可匯出的資料');
  const base=(tab||'原始資料')+'_'+new Date().toISOString().slice(0,10);
  const r=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fmt,ids,name:base,db:DB,cats:CATS})});
  if(!r.ok)return toast('❌ 匯出失敗 '+(((await r.json()).error)||r.status));
  const blob=await r.blob();
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=`${base}.${fmt==='vcf'?'vcf':'csv'}`;
  document.body.appendChild(a);a.click();a.remove();
  toast(`已匯出 ${ids.length} 筆 → ${a.download}（請看瀏覽器下載）`);
}
// ---------- 匯入 vcf / csv ----------
$('#btnImp').onclick=()=>{
  if(CURRENT.kind==='backup')return toast('備份檔唯讀 — 請先「另存新檔」再匯入');
  $('#filein').value='';$('#filein').click();
};
$('#filein').onchange=async()=>{
  const f=$('#filein').files[0];if(!f)return;
  const ext=f.name.toLowerCase().endsWith('.vcf')?'vcf':'csv';
  const text=await f.text();
  const r=await fetch(`/api/import?fmt=${ext}&name=${encodeURIComponent(f.name)}`,{
    method:'POST',headers:{'Content-Type':'text/plain; charset=utf-8'},body:text});
  const j=await r.json();
  if(j.error)return toast('❌ '+j.error);
  if(!j.added.length)return toast(`解析 ${j.parsed} 張：全部重複跳過（無新增）`);
  const have=new Set(DB.contacts.map(c=>c.id));
  j.added.forEach(c=>{if(!have.has(c.id))DB.contacts.push(c)});
  for(const cn of Object.keys(j.cats||{})){
    CATS.categories[cn]=CATS.categories[cn]||[];
    j.cats[cn].forEach(id=>{if(!CATS.categories[cn].includes(id))CATS.categories[cn].push(id)});
  }
  setDirty(true);renderAll();
  let msg=`匯入完成：新增 ${j.added.length} 筆`;
  if(j.skipped.length)msg+=`、跳過重複 ${j.skipped.length} 筆（${j.skipped.slice(0,3).map(s=>(s.name||s.id||'?')+'：'+s.why).join('；')}${j.skipped.length>3?'…':''}）`;
  toast(msg+' — 按💾存檔寫入「'+CURRENT.label+'」');
};
$('#q').oninput=()=>renderTable();
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
load().then(renderAll);
</script></body></html>"""

def main():
    os.makedirs(BACKUPS, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    if not os.path.isfile(CATS):
        atomic_write(CATS, {'categories': {}})
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    print(f'contacts web (excel+files+vcard) → http://127.0.0.1:{PORT}')
    srv.serve_forever()

if __name__ == '__main__':
    main()
