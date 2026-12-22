# Photographed / Scanned Page Images Read with the Vision Model

Scope: a page arrives as an **image** (phone photo of a printed book, scanner output, reader-app screenshot) with no text layer, and there is no OCR engine available (no tesseract/traineddata, no sudo). `vision_analyze` is the extractor: it reads CJK prose without traineddata and reads figures, tables and callouts that OCR engines cannot see at all. This file is for page *images*; for image-only **PDFs** start in `references/ocr-extraction.md` (render pages first, then come back here).

## Step 0 — measure the ceiling before trying harder

Compute the effective resolution: `pixels / physical inches` (25K-book page ≈ 17×23 cm ≈ 6.7×9 in; A4 ≈ 8.3×11.7 in). Then judge the smallest text you need:

- Prose at normal book size → tens of px tall → readable.
- Text inside an **embedded software screenshot** (chart legends, axis ticks, data strips) is often a few px tall at page scale. Below roughly 12–15 px the digits are not recoverable **by any engine** — the information is not in the pixels. Stop iterating and go to the source hierarchy below; do not burn calls hoping a smarter model will invent the missing data (it will answer confidently instead).

## Step 1 — calibrate on synthetic ground truth

Generate a page image containing a heading, a paragraph and a table whose numbers you already know (`scripts/make_calib_page.py` prints the ground truth), read it back with `vision_analyze`, and diff. Only after this passes do you trust a real page.

If the host has no CJK fonts, the calibration page is Latin-only — that validates the **pipeline** (crop → send → transcribe verbatim), not CJK accuracy. Say which of the two you have proven; never let a Latin pass stand in for a Chinese accuracy claim.

## Step 2 — full-page pass (one call, transcription prompt)

Send the whole original image once with a **lettered, verbatim** prompt: page number and titles, every marker/label in each figure with its position, every legend entry and numeric value, every date/time string, then the body text line-by-line. End the prompt with a required section asking for *the places it is not sure it read correctly*. Never ask for a summary — summarizing hides number errors.

## Step 3 — band pass over the dense regions

Slice the page into overlapping horizontal bands at native resolution and re-read each band with a prompt narrowed to that band's job ("only the legend numbers", "only this paragraph verbatim"):

```bash
python scripts/vision_bands.py page.jpg --out-dir bands/ --width 1100 --height 480 --overlap 60
```

**Sizing rules (these cause the timeouts, not the model):**
- Do **not** upscale crops. A 2× upscale multiplies pixels and the request times out.
- Do not send PNGs of scans — a scan PNG is 5–10× the bytes of the JPEG for zero extra information.
- Cap width ≈ 1100–1200 px, save JPEG q85–90, one band per call.
- On a timeout, retry with a **smaller JPEG** (lower width/quality, tighter crop), not a bigger or upscaled image. Repeated retries at the same size just repeat the timeout.

## Step 4 — diff the two passes, per field

Compare full-page vs band reads field by field (each prose sentence, each numeric token, each figure direction) and keep three states:

| Tier | What it covers | How to report |
|---|---|---|
| **Agreed** (both passes identical) | Body prose, headings, figure numbers/titles, page numbers | Publishable verbatim |
| **Conflicting** | Values inside embedded screenshots — legends, indicator values, dates on chart screenshots; a figure's *direction* (rising vs falling) can invert | Do **not** auto-pick. Put both readings to the user; tag `INFERRED` |
| **Single-source** | Only one pass covered it | Use, but say it was read once |

Prose agreeing across two independent passes is dependable. Numbers inside embedded screenshots routinely come back *different on every pass* — that is a property of the pixels, not flakiness to be engineered away. Never silently choose one of two conflicting values.

## Step 5 — extract rules, not numbers

For a how-it-works book, the deliverable is a rule card: definition, precondition, entry, exit, parameters, stated limitations — each tagged `EXTRACTED` (stated in prose) or `INFERRED` (only implied by a figure). The screenshot values on the page are an illustration of a historical example and are almost never needed: re-derive the claim from live data instead of transcribing the book's chart.

## Step 6 — verify by regeneration

Implement the rule and re-plot it on real data. If the pattern the book claims does not appear, treat the *reading* as suspect and return to Step 2/3 rather than defending the transcription. This is the only check that separates "I transcribed the page" from "I understood the principle".

## Source hierarchy when embedded figure text is unreadable

Better source > better preprocessing > better model.

1. **Native digital edition.** Search `<title> 電子書 readmoo 金石堂 kobo`. A **fixed-layout EPUB** embeds the publisher's own image files at native resolution — a large step up from a photo of print. These stores are DRM'd (app-only, non-exportable): **never strip DRM**. The legitimate moves are (a) the user zooms the figure in the official app and reads the numbers himself, (b) page photos keep coming to you and figure numbers get human-confirmed.
2. **Re-acquire just the figure.** One sub-figure per shot, camera square to the page, flash off, no auto-enhance/HDR, and pass the **original bytes** (chat clients recompress). Or a scanner at 400–600 dpi of that figure only. Pushing digit height past the readable threshold beats any engine swap.
3. **Layout-aware splitter** that writes each figure out as its own native-resolution image file — MinerU (pipeline backend; PaddleOCR + layout detection; strong on CJK), marker, pdf-craft — then vision-read the single extracted figure instead of the whole page. Pre-flight installability first (next section).
4. **Prose-first + regenerate-to-verify** (Steps 5–6): books state in prose what their own figures show. Cheapest, no installs, and usually sufficient for learning the principle.

## Pre-flight before promising a local OCR/ML stack

- **Interpreter gate** — probe wheels against the *running* interpreter before saying a stack is installable:

```python
import json, urllib.request
def probe(p):
    d = json.loads(urllib.request.urlopen(f"https://pypi.org/pypi/{p}/json", timeout=30).read())
    names = [f["filename"] for f in d.get("urls", [])]
    import sys; tag = f"cp3{sys.version_info.minor}"
    return (p, d["info"].get("requires_python"),
            "OK" if any(tag in n or "py3-none-any" in n or "abi3" in n for n in names)
            else "NO wheel for this interpreter -> needs build")
for p in ["torch","torchvision","tensorflow","paddlepaddle","onnxruntime","marker-pdf","mineru"]:
    print(probe(p))
```

  ML OCR stacks usually die on `torchvision` / `tensorflow` / `paddlepaddle` and on tools that pin a Python range (MinerU declares 3.10–3.13). The fix is a pinned side-venv — `uv venv --python 3.12` in the task directory — **never** a system interpreter upgrade.
- **VRAM gate** — `nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader`. A resident inference server can hold essentially all VRAM; a layout/OCR pipeline needs ~6 GB (detector backend) to 8–10 GB (VLM backend) plus ~16 GB RAM and ~20 GB disk. If VRAM is full, schedule the run off-peak or accept CPU and say how long that takes — do not start it and stall.
- **Model files >30 MB belong on the big data disk**, not the home disk; a scratch dir is not a place to keep a model cache.
- Tool accuracy numbers from READMEs ("82+/90+", "best-in-class CJK") are vendor self-reported. Label them **claimed** until this host has run them on this material.

## Evaluating rather than implementing

When the ask is "what could go wrong / are there other options", the deliverable is: failure modes each with its **mechanism**, then ranked options with cost and *what each actually fixes*, each labelled measured vs claimed — and then **stop** for the user to choose. Do not install, download models, or start conversions during an evaluation ask.
