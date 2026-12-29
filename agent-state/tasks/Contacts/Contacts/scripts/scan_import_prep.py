#!/usr/bin/env python3
# Pre-process scan1226: pair images, detect+fix orientation, OCR, emit JSONL for extraction.
import os, sys, re, json, time, glob
import cv2, numpy as np
from rapidocr_onnxruntime import RapidOCR

SRC = "/mnt/d/h-data/scan1226"
OUT = os.path.expanduser("~/Contacts/staging")
os.makedirs(OUT + "/rotated", exist_ok=True)
JSONL = OUT + "/ocr_pairs.jsonl"
LOG = OUT + "/prep.log"

ocr_cls = RapidOCR()                 # for final extraction (angle cls on)
ocr_raw = RapidOCR(use_angle_cls=False)  # for orientation probing

CJK = re.compile(r"[\u4e00-\u9fff]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?:\+?886|0[2-9])[\d\-\s]{7,}\d|\(0\d\)\s?\d{3,4}[\-\s]?\d{4}")

def imread(p):
    return cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_COLOR)

def lines_of(engine, im):
    res, _ = engine(im)
    return [(b, t, float(s)) for (b, t, s) in (res or [])]

def box_wh(b):
    xs = [pt[0] for pt in b]; ys = [pt[1] for pt in b]
    return max(xs)-min(xs), max(ys)-min(ys)

def probe(engine, im, maxdim=800):
    h, w = im.shape[:2]
    sc = min(1.0, maxdim/max(h, w))
    small = cv2.resize(im, (int(w*sc), int(h*sc))) if sc < 1 else im
    rots = {0: small, 90: cv2.rotate(small, cv2.ROTATE_90_CLOCKWISE),
            180: cv2.rotate(small, cv2.ROTATE_180),
            270: cv2.rotate(small, cv2.ROTATE_90_COUNTERCLOCKWISE)}
    out = {}
    for r, t in rots.items():
        ls = lines_of(engine, t)
        sc_sum = sum(s for _, _, s in ls)
        asps = [wh[0] / wh[1] for b, _, s in ls if s > 0.5 and (wh := box_wh(b))[0] > wh[1]]
        asp = float(np.mean(asps)) if asps else 0.0
        n_good = sum(1 for _, _, s in ls if s > 0.6)
        out[r] = (sc_sum, asp, n_good)
    return out

def pick_rot(im):
    # fast path: rot0 good enough?
    p0 = probe(ocr_raw, im)
    s0, a0, n0 = p0[0]
    if s0 > 4 and a0 >= 1.5 and n0 >= 3:
        return 0, p0
    # pick candidates with wide-line aspect; highest score among them
    scored = [(r, sc, asp, n) for r, (sc, asp, n) in p0.items()]
    good = [x for x in scored if x[3] >= 3]
    if not good:
        return 0, p0
    best = max(good, key=lambda x: x[1])
    return best[0], p0

def main():
    files = sorted(glob.glob(SRC + "/*.jpg"))
    done = set()
    if os.path.exists(JSONL):
        for ln in open(JSONL, encoding="utf-8"):
            try: done.add(json.loads(ln)["file"])
            except Exception: pass
    fh = open(JSONL, "a", encoding="utf-8")
    t0 = time.time()
    for i, f in enumerate(files):
        base = os.path.basename(f)
        if base in done:
            continue
        try:
            img = imread(f)
            rot, probe_res = pick_rot(img)
            if rot == 90: fixed = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
            elif rot == 180: fixed = cv2.rotate(img, cv2.ROTATE_180)
            elif rot == 270: fixed = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            else: fixed = img
            rp = os.path.join(OUT, "rotated", base)
            cv2.imwrite(rp, fixed, [cv2.IMWRITE_JPEG_QUALITY, 92])
            ls = lines_of(ocr_cls, fixed)
            text = "\n".join(t for _, t, _ in ls)
            confs = [s for _, t, s in ls if t.strip()]
            rec = {
                "file": base,
                "pair": (i // 2) + 1,
                "slot": "A" if i % 2 == 0 else "B",
                "rot_applied": rot,
                "has_chinese": len(CJK.findall(text)),
                "has_email": bool(EMAIL.findall(text)),
                "has_phone": bool(PHONE.findall(text)),
                "avg_conf": round(float(np.mean(confs)), 3) if confs else 0,
                "n_lines": len(ls),
                "text": text,
                "mtime": time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(f))),
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
            if i % 10 == 0:
                with open(LOG, "a") as lg:
                    lg.write(f"{time.strftime('%H:%M:%S')} {i+1}/{len(files)} {base} rot={rot} elapsed={time.time()-t0:.0f}s\n")
        except Exception as e:
            with open(LOG, "a") as lg:
                lg.write(f"ERROR {base}: {e!r}\n")
    fh.close()
    with open(LOG, "a") as lg:
        lg.write(f"DONE all {len(files)} elapsed={time.time()-t0:.0f}s\n")

if __name__ == "__main__":
    main()
