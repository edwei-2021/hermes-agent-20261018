import sys
from pypdf import PdfReader
r = PdfReader(sys.argv[1])
print('pages', len(r.pages))
tgt = sys.argv[2] if len(sys.argv) > 2 else '21183561'
for i, p in enumerate(r.pages):
    t = p.extract_text() or ''
    if tgt in t:
        i2 = t.find(tgt)
        print(t[i2:i2 + 760])
        break
else:
    print('target not found')
cnt = sum(1 for p in r.pages if '591租屋網・目前刊登中' in (p.extract_text() or ''))
print('pages_with_new_rent_header:', cnt)
