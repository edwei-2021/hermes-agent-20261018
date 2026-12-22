#!/usr/bin/env python3
"""Generate a synthetic book-page image with KNOWN numbers, to calibrate a
vision extraction pipeline before trusting it on a real page.

Prints the ground-truth values it drew, so the transcription diff is
mechanical instead of remembered. If the host has no CJK fonts the page is
Latin-only: that proves the pipeline, NOT CJK accuracy.

Usage: python make_calib_page.py -o page_042.jpg [--width 1240 --height 1754]
"""
import argparse
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

ROWS = [("1.00 - 1.40", "312", "41.3", "+2.1%", "-2.4%"),
        ("1.40 - 2.00", "198", "48.6", "+3.4%", "-2.1%"),
        ("2.00 - 3.00", "94", "55.2", "+4.8%", "-1.9%"),
        ("> 3.00", "27", "62.9", "+6.3%", "-1.4%")]
HEADING = "Chapter 7  Volume-Price Confirmation"
PARA = ("When price closes above the twenty-day moving average while volume "
        "exceeds the ten-day average by at least forty percent, the breakout is "
        "treated as confirmed. Traders enter on the following open and place a "
        "protective stop below the low of the signal bar. If volume fails to "
        "expand, the signal is discarded as a failed test.")


def pick(size: int):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out", default="page_042.jpg")
    ap.add_argument("--width", type=int, default=1240)
    ap.add_argument("--height", type=int, default=1754)
    a = ap.parse_args()

    W, H = a.width, a.height
    img = Image.new("RGB", (W, H), (246, 244, 238))
    d = ImageDraw.Draw(img)
    f_h, f_b, f_s, f_t = pick(38), pick(26), pick(21), pick(15)
    x, y = 90, 80
    d.text((x, y), HEADING, font=f_h, fill=(20, 20, 20))
    d.line([(x, 140), (W - x, 140)], fill=(120, 120, 120), width=2)
    y = 180
    line = ""
    for w in PARA.split():
        while d.textlength(line + " " + w, font=f_b) > W - 2 * x:
            d.text((x, y), line, font=f_b, fill=(30, 30, 30))
            y += 36
            line = ""
        line = (line + " " + w).strip()
    d.text((x, y), line, font=f_b, fill=(30, 30, 30))
    y += 70
    d.text((x, y), "Table 7.1  Signal quality by volume ratio", font=f_s, fill=(20, 20, 20))
    y += 40
    colx = [x, x + 250, x + 430, x + 600, x + 780]
    table = [("Vol ratio", "Signals", "Win %", "Avg gain", "Avg loss")] + ROWS
    for i, r in enumerate(table):
        for cx, cell in zip(colx, r):
            d.text((cx, y), cell, font=f_s if i == 0 else f_t, fill=(25, 25, 25))
        y += 34
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=82)
    print(json.dumps({"wrote": str(out), "bytes": out.stat().st_size, "size": [W, H],
                      "ground_truth": {"heading": HEADING, "table": table}},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
