# 1119A 抽取寶山鄉 lvr 池：買賣(a)/純土地(a_land)/租賃(b)/預售(c)
import zipfile, csv, io, glob, os, json

def wk(s):  # 1150813 -> 2026-08-13
    s=(s or '').strip()
    if len(s)==7 and s.isdigit():
        return f'{int(s[:3])+1911:04d}-{int(s[3:5]):02d}-{int(s[5:7]):02d}'
    return s

out={'sale':[],'land':[],'rent':[],'rent_land':[],'presale':[]}
for z in sorted(glob.glob('/mnt/d/h-data/lvr-cache/season/*.zip')):
    b=os.path.basename(z)
    if '_c' in b: continue  # 租賃另有? 注意 _c 檔=實價(買賣)備援，跳过以 a 為準
    try: zf=zipfile.ZipFile(z)
    except Exception: continue
    with zf:
        for nm in zf.namelist():
            if not (nm.startswith('j_') and nm.endswith('.csv')): continue
            suf=nm[:-4].split('j_lvr_land_')[-1]
            bucket={'a':'sale','a_land':'land','b':'rent','b_land':'rent_land','c':'presale'}.get(suf)
            if bucket is None: continue
            raw=zf.read(nm)
            txt=None
            for enc in ('utf-8-sig','utf-8','big5hkscs','cp950'):
                try: txt=raw.decode(enc); break
                except Exception: pass
            if txt is None: continue
            for r in csv.DictReader(io.StringIO(txt)):
                if (r.get('鄉鎮市區') or '').strip()!='寶山鄉': continue
                rec={'季':b[:5],'檔':suf,
                     '地址':(r.get('土地位置建物門牌') or '').strip(),
                     '標的':(r.get('交易標的') or '').strip(),
                     '地號':(r.get('地號') or '').strip(),
                     '土地㎡':r.get('土地移轉總面積平方公尺'),'建物㎡':r.get('建物移轉總面積平方公尺'),
                     '總價':r.get('總價元'),'單價':r.get('單價元平方公尺'),
                     '日':wk(r.get('交易年月日')) or wk(r.get('起始年月') or '')+'~'+wk(r.get('终止年月') or ''),
                     '起始':wk(r.get('起始年月') or ''),'終止':wk(r.get('终止年月') or ''),
                     '租金月':r.get('租金元月') or r.get('租金元/月'),
                     '型態':(r.get('建物型態') or '').strip(),'總層':(r.get('總樓層數') or '').strip(),
                     '層':(r.get('移轉層次') or '').strip(),'完成':(r.get('建築完成年月') or '').strip(),
                     '建材':(r.get('主要建材') or '').strip(),
                     '都會分區':(r.get('都市土地使用分區') or '').strip(),
                     '非都分區':(r.get('非都市土地使用分區') or '').strip(),
                     '非都編定':(r.get('非都市土地使用編定') or '').strip(),
                     '備註':(r.get('備註') or '').strip(),'案號':(r.get('編號') or '').strip()}
                out[bucket].append(rec)
for k in out: print(k, len(out[k]))
json.dump(out, open(os.path.expanduser('~/Task1119A/data/lvr_baoshan.json'),'w'), ensure_ascii=False)
ed={k:[r for r in out[k] if '愛迪生' in r['地址']] for k in out}
print({k:len(v) for k,v in ed.items()})
for r in sorted(ed['sale'], key=lambda x:x['日']):
    print('S', r['日'], r['地址'][:40], r['土地㎡'], r['建物㎡'], r['總價'], r['單價'], r['型態'], r['總層'], r['層'], r['案號'])
