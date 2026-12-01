#!/usr/bin/env python3
"""Slice a page image into vision-safe bands for vision_analyze.

Why this exists: sending upscaled crops or PNGs of scans to a vision model
balloons the request and it times out. Bands stay at native resolution, width
capped, JPEG-encoded. There is deliberately no --upscale flag.

Usage:
  python vision_bands.py page.jpg --out-dir bands/ [--width 1100] [--height 480]
      [--overlap 60] [--quality 88] [--first N --last N]
"""
import argparse
import json
import pathlib
import sys

try:
    from PIL import Image
except ImportError:
    print(json.dumps({"error": "needs Pillow: python -m pip install pillow"}))
    sys.exit(1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("image")
    ap.add_argument("--out-dir", default="bands")
    ap.add_argument("--width", type=int, default=1100, help="max output width px")
    ap.add_argument("--height", type=int, default=480, help="band height in source px")
    ap.add_argument("--overlap", type=int, default=60, help="source px repeated between bands")
    ap.add_argument("--quality", type=int, default=88)
    ap.add_argument("--first", type=int, default=0, help="first source y offset")
    ap.add_argument("--last", type=int, default=0, help="stop at this y (0 = image bottom)")
    a = ap.parse_args()

    im = Image.open(a.image).convert("RGB")
    W, H = im.size
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    y0 = a.first
    stop = a.last or H
    step = max(60, a.height - a.overlap)
    rows = []
    n = 0
    while y0 < stop:
        y1 = min(y0 + a.height, stop)
        c = im.crop((0, y0, W, y1))
        if c.width > a.width:
            c = c.resize((a.width, round(c.height * a.width / c.width)), Image.LANCZOS)
        p = out / f"band_{n:02d}_y{y0}-{y1}.jpg"
        c.save(p, "JPEG", quality=a.quality)
        rows.append({"path": str(p), "src_y": [y0, y1], "out_size": list(c.size),
                     "bytes": p.stat().st_size})
        n += 1
        if y1 >= stop:
            break
        y0 += step
    print(json.dumps({"source": a.image, "source_size": [W, H],
                      "bands": rows, "total_bytes": sum(r["bytes"] for r in rows)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
