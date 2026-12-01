import json, os, re, unicodedata
D=os.path.expanduser('~/Task1119A/data')
door={tuple(k.split('|')):v for k,v in json.load(open(D+'/door2.json')).items()}
print('n keys', len(door))
print('sample keys', list(door)[:6])
a='新竹縣寶山鄉愛迪生路９９巷６號'
a=unicodedata.normalize('NFKC',a).replace('I-','號').replace('G-','巷')
a=re.sub(r'^新竹縣(寶山鄉|竹東鎮)','',a)
print(repr(a))
m=re.match(r'^([\u4e00-\u9fa5]{1,12}(?:路|街|道))(\d+巷)?(\d+弄)?(\d+(?:之\d+)?)?號?', a)
print(m.groups() if m else None)
if m: print('lookup', door.get(tuple([m.group(1),m.group(2) or '',m.group(3) or '',m.group(4) or ''])))
