# 查核輔助：289次會議紀錄案件歸屬＋21213929 591原文
import json,re,sys
from pypdf import PdfReader

# 1) R04 289次會議紀錄：814地號所屬提案
r=PdfReader('/mnt/d/h-data/ur-pool/R04/files/79131741092.pdf')
full=re.sub(r'\s+','',''.join((p.extract_text() or '') for p in r.pages))
print('== 提案標題 ==')
for m in re.finditer(r'[一二三四五六]、(「[^」]{5,90}」)',full):
    print(' ',m.group(1))
i=full.find('814地號')
ms=[m for m in re.finditer(r'「[^」]{5,90}」',full[:i])]
print('814地號前最近的「」標題:',ms[-1].group(0) if ms else None)
# 該段前後文
j=full.find('吉林路315巷')
print('巷級句:',full[max(0,j-120):j+60])

# 2) 21213929 的 591 資料與「有在談都更」出處
for f in ('main.json','verify.json'):
    d=json.load(open('/home/kevin/Task5/data/t5a1120/'+f,encoding='utf-8'))
    for x in d:
        if str(x.get('id'))=='21213929':
            print('== 21213929 來源:',f,'==')
            print('地址:',x.get('address'),'| 名稱:',x.get('name'))
            print('URL:',x.get('url'))
            print('keys:',sorted(x.keys()))
            desc=(x.get('desc') or x.get('describe') or '')
            print('desc含都更?', '都更' in desc)
            if '都更' in desc:
                k=desc.find('都更')
                print('原文:',re.sub(r'\s+',' ',desc[max(0,k-60):k+40]))
EOF_MARK = None
