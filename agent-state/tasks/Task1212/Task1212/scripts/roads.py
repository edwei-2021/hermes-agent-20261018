import zipfile, re, collections, json, os, csv

SEASONS = ['113S1','113S2','113S3','114S1','114S2','114S3','115S1','115S2','115S3']
SEASON_DIR = '/mnt/d/h-data/lvr-cache/season'

def road_lane(addr):
    a = addr.replace('臺北市','台北市')
    a = re.sub(r'^新竹市?|^北區|^東區|^香山區|^新竹', '', a)
    m = re.match(r'(.+?(?:路|街|道|段|坡|間|平))(?:之\d+)?(?:([0-9一二三四五六七八九十]+)巷)?', a)
    if not m: return None, None
    road = m.group(1)
    lane = (m.group(2) + '巷') if m.group(2) else ''
    return road, road + lane

road_addrs = collections.defaultdict(list)
n = 0
for s in SEASONS:
    zp = f'{SEASON_DIR}/{s}.zip'
    if not os.path.exists(zp):
        print('缺', s); continue
    z = zipfile.ZipFile(zp)
    for nm in z.namelist():
        if not (nm.startswith('o_') and nm.endswith('_land_a.csv')): continue
        import io
        with z.open(nm) as fh:
            f = io.TextIOWrapper(fh, encoding='utf-8', errors='replace')
            rd = csv.reader(f)
            try: hdr = next(rd)
            except StopIteration: continue
            if '土地位置建物門牌' not in hdr: continue
            iaddr = hdr.index('土地位置建物門牌')
            for r in rd:
                if len(r) <= iaddr: continue
                addr = r[iaddr].strip()
                road, lane = road_lane(addr)
                if road:
                    road_addrs[lane].append(addr)
                    if lane != road:
                        road_addrs[road].append(addr)
                n += 1
print('實登筆數', n, '唯一路段鍵', len(road_addrs))
json.dump({k: v[:5] for k, v in road_addrs.items()},
          open('/home/kevin/Task1212/data/lvr_roads.json','w'), ensure_ascii=False)
print('水田 開頭的鍵:', [k for k in road_addrs if '水田' in k][:15])
