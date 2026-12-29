#!/usr/bin/env python3
# Split cards_draft.json into per-child chunk files with absolute image paths.
import os, json, math

STAGE = os.path.expanduser("~/Contacts/staging")
d = json.load(open(STAGE + "/cards_draft.json", encoding="utf-8"))
os.makedirs(STAGE + "/chunks", exist_ok=True)
os.makedirs(STAGE + "/results", exist_ok=True)

N = 8
size = math.ceil(len(d) / N)
for i in range(N):
    part = d[i*size:(i+1)*size]
    for c in part:
        c["front_img"] = STAGE + "/rotated/" + c["front_file"]
        c["back_img"] = STAGE + "/rotated/" + c["back_file"]
        c["pair_files"] = [c["front_file"], c["back_file"]]
    fp = f"{STAGE}/chunks/chunk_{i+1}.json"
    json.dump(part, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(fp, len(part), "cards, pairs", part[0]["pair"], "-", part[-1]["pair"])
