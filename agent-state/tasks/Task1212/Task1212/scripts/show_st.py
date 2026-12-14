import json
st = json.load(open('/home/kevin/Task1212/data/sale_shuitian.json'))
for it in st:
    keep = {k: it.get(k) for k in ('houseid','title','street_name','section_name','area','price','build_purpose','zAddressX','zAddressY','lat','lng','housePk','type_name')}
    print(json.dumps(keep, ensure_ascii=False))
