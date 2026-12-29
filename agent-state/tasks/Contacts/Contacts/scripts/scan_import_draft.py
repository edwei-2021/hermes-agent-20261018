#!/usr/bin/env python3
# Stage 2: pair rotated sides, pick front (Chinese side), merge OCR text,
# regex-extract fields, flag needs_review="需人工" when key fields missing.
import os, re, json, time, glob

OUT = os.path.expanduser("~/Contacts/staging")
JSONL = OUT + "/ocr_pairs.jsonl"
RESULT = OUT + "/cards_draft.json"

CJK = re.compile(r"[\u4e00-\u9fff]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
MOBILE = re.compile(r"(?:\+?886[\-\s]?|0)9\d{2}[\-\s]?\d{3}[\-\s]?\d{3}")
TEL = re.compile(r"(?:\+?886[\-\s]?|\(0\d\)|0\d)[\-\s]?\d{3,4}[\-\s]?\d{4}")
LINE_ID = re.compile(r"(?:LINE[:：\s]|@)[A-Za-z][\w.\-]{3,}")
URL = re.compile(r"(?:https?://)?(?:www\.)[\w\-./?=&%]+|(?:[\w-]+\.(?:com|tw|org|net|io|co)(?:\.[a-z]{2})?)(?:/[\w\-./?=&%]*)?", re.I)
WX = re.compile(r"(?:wechat|weixin|微信)[:：\s]*([\w\-]+)", re.I)
TG = re.compile(r"(?:telegram|tg)[:：\s@]*@?([A-Za-z][\w\d_]{4,})", re.I)
FB = re.compile(r"facebook\.com/[\w.\-]+", re.I)
LI = re.compile(r"linkedin\.com/in/[\w\-]+", re.I)

def build():
    recs = {}
    for ln in open(JSONL, encoding="utf-8"):
        r = json.loads(ln)
        recs.setdefault(r["pair"], {})[r["slot"]] = r
    cards = []
    for pair in sorted(recs):
        sides = recs[pair]
        if "A" not in sides or "B" not in sides:
            continue
        a, b = sides["A"], sides["B"]
        # front = side with more Chinese; tie/no Chinese -> English side = front (slot A fallback rule below)
        ca, cb = a["has_chinese"], b["has_chinese"]
        if cb > ca:
            front, back = b, a
        else:
            front, back = a, b
        text = (front["text"] or "") + "\n" + (back["text"] or "")
        emails = EMAIL.findall(text)
        mobiles = MOBILE.findall(text)
        tels = [t for t in TEL.findall(text) if t not in mobiles]
        key = {
            "email": bool(emails),
            "phone": bool(mobiles or tels),
        }
        cards.append({
            "pair": pair,
            "front_file": front["file"], "back_file": back["file"],
            "front_rot": front["rot_applied"], "back_rot": back["rot_applied"],
            "front_has_chinese": front["has_chinese"] > 0,
            "card_created_date": min(front["mtime"], back["mtime"]),
            "email": emails[0] if emails else None,
            "mobile": mobiles[0] if mobiles else None,
            "tel": tels[0] if tels else None,
            "line": (LINE_ID.search(text) or [None]) and (LINE_ID.search(text).group(0) if LINE_ID.search(text) else None),
            "wechat": (WX.search(text).group(1) if WX.search(text) else None),
            "telegram": (TG.search(text).group(1) if TG.search(text) else None),
            "facebook": (FB.search(text).group(0) if FB.search(text) else None),
            "linkedin": (LI.search(text).group(0) if LI.search(text) else None),
            "avg_conf": round((front["avg_conf"] + back["avg_conf"]) / 2, 3),
            "ocr_text": text,
        })
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=1)
    print(f"cards drafted: {len(cards)}")
    weak = [c for c in cards if not c["email"] or not (c["mobile"] or c["tel"])]
    print(f"缺 email 或電話（需人工候选）: {len(weak)}")
    for c in weak[:15]:
        print(" pair", c["pair"], c["front_file"], "| email:", c["email"], "| tel:", c["tel"], c["mobile"])

if __name__ == "__main__":
    build()
