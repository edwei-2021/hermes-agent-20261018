# Pilot OCR v2: PP-OCRv5 server (det+rec CHT) with 2x upscale, parallel workers
# Output: ~/Contacts/staging/pilot_v2/ocr_<id>.json per card (front/back lines)
import json, os, sys, time
import multiprocessing as mp
import cv2
import numpy as np

IDS = ["C0007","C0021","C0038","C0047","C0048","C0059","C0061","C0071","C0085","C0101"]
CARDS = os.path.expanduser("~/Contacts/cards")
OUT = os.path.expanduser("~/Contacts/staging/pilot_v2")
os.makedirs(OUT, exist_ok=True)

def make_engine():
    from rapidocr import RapidOCR, LangRec, ModelType, OCRVersion
    return RapidOCR(params={
        "Det.ocr_version": OCRVersion.PPOCRV5,
        "Det.lang_det": "ch",
        "Det.model_type": ModelType.SERVER,
        "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Rec.lang_rec": LangRec.CHINESE_CHT,
        "Rec.model_type": ModelType.SERVER,
        "Cls.ocr_version": OCRVersion.PPOCRV4,
        "Cls.lang_cls": "ch",
    })

def preprocess(path):
    im = cv2.imread(path)
    if im is None:
        return None
    h, w = im.shape[:2]
    if max(h, w) > 3500:          # 超大圖不再放大
        return im
    scale = 2.0
    big = cv2.resize(im, (int(w*scale), int(h*scale)), interpolation=cv2.INTER_CUBIC)
    # 輕度對比增強（CLAHE 只壓 L 通道，避免過度）
    lab = cv2.cvtColor(big, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

_eng = None
def worker(cid):
    global _eng
    if _eng is None:
        _eng = make_engine()
    out = {"id": cid, "sides": {}}
    for side in ("front", "back"):
        fp = os.path.join(CARDS, cid, side + ".jpg")
        if not os.path.exists(fp):
            out["sides"][side] = None
            continue
        img = preprocess(fp)
        t0 = time.time()
        r = _eng(img)
        lines = []
        if r is not None and r.txts is not None:
            confs = getattr(r, "rec_scores", None)
            for i, t in enumerate(r.txts):
                c = float(confs[i]) if confs is not None and i < len(confs) else None
                lines.append({"text": str(t), "conf": c})
        out["sides"][side] = {"lines": lines, "secs": round(time.time()-t0, 1)}
        print(cid, side, len(lines), "lines", out["sides"][side]["secs"], "s", flush=True)
    with open(os.path.join(OUT, f"ocr_{cid}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return cid

if __name__ == "__main__":
    t0 = time.time()
    with mp.Pool(8) as pool:
        done = pool.map(worker, IDS)
    print("DONE", len(done), "cards in", round(time.time()-t0), "s")
