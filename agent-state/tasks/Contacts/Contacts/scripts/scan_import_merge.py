#!/usr/bin/env python3
# Stage 3: merge staging/results/chunk_*.json into ~/Contacts/contacts.json,
# copy rotated front/back images to ~/Contacts/cards/Cxxxx/. Atomic write.
import os, json, glob, shutil, time, re

HOME = os.path.expanduser("~")
STAGE = HOME + "/Contacts/staging"
LEDGER = HOME + "/Contacts/contacts.json"
CARDS = HOME + "/Contacts/cards"
DRAFT = STAGE + "/cards_draft.json"

def norm(s):
    if not s or not isinstance(s, str): return None
    s = s.strip()
    return s if s else None

def main():
    ledger = json.load(open(LEDGER, encoding="utf-8"))
    existing = ledger["contacts"]
    max_n = max([int(c["id"][1:]) for c in existing], default=0)
    drafts = {d["pair"]: d for d in json.load(open(DRAFT, encoding="utf-8"))}

    results = []
    for fp in sorted(glob.glob(STAGE + "/results/chunk_*.json")):
        results.extend(json.load(open(fp, encoding="utf-8")))
    results.sort(key=lambda r: r["pair"])

    added, skipped = [], []
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    for r in results:
        pair = r["pair"]
        d = drafts.get(pair)
        if not d:
            skipped.append((pair, "no draft"))
            continue
        max_n += 1
        cid = f"C{max_n:04d}"
        cdir = f"{CARDS}/{cid}"
        os.makedirs(cdir, exist_ok=True)
        shutil.copy2(STAGE + "/rotated/" + d["front_file"], cdir + "/front.jpg")
        shutil.copy2(STAGE + "/rotated/" + d["back_file"], cdir + "/back.jpg")
        rec = {
            "id": cid,
            "name": norm(r.get("name")), "name_en": norm(r.get("name_en")),
            "company": norm(r.get("company")), "company_en": norm(r.get("company_en")),
            "title": norm(r.get("title")), "title_en": norm(r.get("title_en")),
            "department": norm(r.get("department")),
            "mobile": norm(r.get("mobile")), "phone": norm(r.get("tel")),
            "extension": norm(r.get("extension")), "fax": norm(r.get("fax")),
            "email": norm(r.get("email")),
            "line": norm(r.get("line")), "wechat": norm(r.get("wechat")),
            "telegram": norm(r.get("telegram")), "facebook": norm(r.get("facebook")),
            "linkedin": norm(r.get("linkedin")),
            "other_social": r.get("other_social") or {},
            "address": norm(r.get("address")), "address_en": norm(r.get("address_en")),
            "zip": norm(r.get("zip")), "tax_id": norm(r.get("tax_id")),
            "website": norm(r.get("website")), "suffixes": norm(r.get("suffixes")),
            "needs_review": bool(r.get("needs_review")),
            "review_reason": norm(r.get("review_reason")),
            "card": {
                "front": f"~/Contacts/cards/{cid}/front.jpg",
                "back": f"~/Contacts/cards/{cid}/back.jpg",
                "card_created_date": d.get("card_created_date"),
                "source_path": f"/mnt/d/h-data/scan1226/{d['front_file']} + {d['back_file']}",
                "stored_dir": f"~/Contacts/cards/{cid}/",
            },
            "added_at": now,
            "source": "Ed 掃描批次 scan1226（2026-12-26 匯入）",
            "raw": norm(d.get("ocr_text")),
            "last_verified": None,
        }
        existing.append(rec)
        added.append(cid)

    tmp = HOME + "/Contacts/.contacts.json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LEDGER)
    print(f"added {len(added)} -> total {len(existing)}; skipped {len(skipped)}")
    print("range:", added[0] if added else "-", added[-1] if added else "-")
    nr = [c["id"] for c in existing if c.get("needs_review")]
    print("needs_review:", len(nr), nr)

if __name__ == "__main__":
    main()
