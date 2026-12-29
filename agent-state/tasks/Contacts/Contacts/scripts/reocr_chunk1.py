#!/usr/bin/env python3
# Second-pass local OCR (RapidOCR) on chunk_1's 26 card images for cross-checking.
import os, json, re
import cv2, numpy as np
from rapidocr_onnxruntime import RapidOCR

SCRATCH = '/home/kevin/.hermes/profiles/contacts/cache/scratch'
os.makedirs(SCRATCH + '/reocr', exist_ok=True)
ocr = RapidOCR()

CHUNK = json.load(open('/home/kevin/Contacts/staging/chunks/chunk_1.json'))

def imread(p):
    return cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_COLOR)

def run(im, scale):
    if scale != 1.0:
        im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    res, _ = ocr(im)
    out = []
    for (b, t, s) in (res or []):
        xs = [pt[0]/scale for pt in b]; ys = [pt[1]/scale for pt in b]
        out.append({'t': t, 's': round(float(s), 3),
                    'box': [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]})
    return out

results = {}
for rec in CHUNK:
    pair = rec['pair']
    entry = {}
    for side in ('front_img', 'back_img'):
        p = rec[side]
        tag = os.path.basename(p)
        im = imread(p)
        passes = {'full': run(im, 1.0), 'up2': run(im, 2.0)}
        entry[tag] = passes
    results[pair] = {'files': {k: os.path.basename(v) for k, v in
                     [(s, rec[s]) for s in ('front_img', 'back_img')]},
                     'ocr': entry}
    print('pair', pair, 'done:',
          {t: (len(v['full']), len(v['up2'])) for t, v in entry.items()}, flush=True)

with open(SCRATCH + '/reocr/chunk1_reocr.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print('WROTE', SCRATCH + '/reocr/chunk1_reocr.json')
