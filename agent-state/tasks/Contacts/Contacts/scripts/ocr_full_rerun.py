# 全數重跑 OCR v2：PP-OCRv5 server CHT + CLAHE + 2x upscale（同試點參數）
# Output: ~/Contacts/staging/full_rerun/ocr_<id>.json（已存在則跳過，可中斷續跑）
import json, os, re, time
import multiprocessing as mp
import cv2

CARDS = os.path.expanduser("~/Contacts/cards")
OUT = os.path.expanduser("~/Contacts/staging/full_rerun")
os.makedirs(OUT, exist_ok=True)

IDS = sorted(d for d in os.listdir(CARDS) if re.fullmatch(r"C\d{4}", d))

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
    if max(h, w) > 3500:
        return im
    big = cv2.resize(im, (int(w * 2.0), int(h * 2.0)), interpolation=cv2.INTER_CUBIC)
    lab = cv2.cvtColor(big, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

_eng = None
def worker(cid):
    global _eng
    fp_out = os.path.join(OUT, f"ocr_{cid}.json")
    if os.path.exists(fp_out):
        return cid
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
        out["sides"][side] = {"lines": lines, "secs": round(time.time() - t0, 1)}
        print(cid, side, len(lines), "lines", out["sides"][side]["secs"], "s", flush=True)
    tmp = fp_out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    os.replace(tmp, fp_out)
    return cid

if __name__ == "__main__":
    todo = [c for c in IDS if not os.path.exists(os.path.join(OUT, f"ocr_{c}.json"))]
    print(f"total {len(IDS)} cards, todo {len(todo)}", flush=True)
    t0 = time.time()
    with mp.Pool(8) as pool:
        done = pool.map(worker, todo)
    print("DONE", len(done), "cards in", round(time.time() - t0), "s", flush=True)
