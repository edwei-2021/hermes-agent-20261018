import zipfile, csv, glob, json, os, re
OUT={}
for zp in sorted(glob.glob('/mnt/d/h-data/lvr-cache/season/115S*.zip')+glob.glob('/mnt/d/h-data/lvr-cache/season/11[34]S*.zip')):
    season=os.path.basename(zp).split('.')[0]
    with zipfile.ZipFile(zp) as zz:
        names=[n for n in zz.namelist() if n.endswith('j_lvr_land_c.csv')]
        if not names: continue
        with zz.open(names[0]) as f:
            rd=csv.DictReader((l.decode('utf-8-sig',errors='replace') for l in f))
            if season=='115S3': print('FIELDS', rd.fieldnames)
            for r in rd:
                addr=r.get('土地位置建物門牌') or r.get('地址') or ''
                if not addr.startswith('新竹縣寶山鄉'): continue
                OUT.setdefault(season,[]).append({'季':season,'地址':addr,
                    '租金月':r.get('租金元(月)') or r.get('租金區間') or r.get('租金元') or r.get('總價元') or '',
                    '單價':r.get('單價元平方公尺',''),'建物㎡':r.get('建物移轉總面積平方公尺','') or r.get('全棟面積平方公尺',''),
                    '土地㎡':r.get('土地面積平方公尺','') or r.get('土地移轉總面積平方公尺',''),
                    '日':r.get('租赁年月日',''),'起始':r.get('租赁開始年月日',''),'終止':r.get('租赁結束年月日',''),
                    '型態':r.get('建物型態',''),'總層':r.get('總樓層數',''),'層':r.get('移轉層次',''),
                    '完成':r.get('建築完成年月',''),'非都':r.get('非都市土地使用分區',''),'編':r.get('非都市土地使用編定',''),
                    '備註':r.get('備註',''),'案號':r.get('編號','')})
tot=sum(len(v) for v in OUT.values())
json.dump(OUT, open(os.path.expanduser('~/Task1119A/data/lvr_baoshan_rent.json'),'w'), ensure_ascii=False)
print('seasons', {k:len(v) for k,v in OUT.items()}, 'total', tot)
for k in sorted(OUT)[-1:]:
    for r in OUT[k][:3]: print(k, r['地址'][:24], r['租金月'], r['建物㎡'], r['型態'], r['日'])
