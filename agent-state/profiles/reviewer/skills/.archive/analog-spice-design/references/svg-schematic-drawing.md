# Circuit schematic drawing (stdlib SVG + browser PNG)

No SVG converters (rsvg/inkscape/imagemagick) are needed: generate SVG with pure Python
stdlib, then render PNG through the browser tool.

## SVG generator pattern

Write a Python script with small helpers that append SVG element strings:
`line`, `poly` (polyline), `dot` (junction), `text`, `netlabel` (rounded tag box with a
net name), `pin` (input/output circle), `res_h` (zigzag), `cap_h`/`cap_v` (plates),
`nmos`/`pmos` (vertical MOS symbols returning pin coords {g,d,s}).

Symbol conventions that must be right the first time (a wrong orientation forces a full
layout redo):

- **NMOS**: gate lead left, gate plate + channel vertical bars, drain lead TOP,
  source lead BOTTOM with arrow pointing INTO the device; body strap from channel to
  source.
- **PMOS**: same but gate bubble between lead and plate, and **source lead TOP with
  arrow pointing OUT of the device**, drain bottom — PMOS sit near VDD with sources up.
- **Use netlabel tags for gate connections** (VBP, VBN1, A, …) instead of routing long
  crossing wires; only true junctions get dots. Diode-connected devices: draw a small
  loop from gate stub to the drain lead.
- Layout top→bottom = current flow: VDD rail, PMOS tail, diff pair, NMOS loads, VSS
  rail; compensation branch (Rz zigzag + Cc plates) drawn horizontally above the
  second stage; bias stacks in their own columns at the right.
- Validate output: `python3 -c "import xml.etree.ElementTree as ET; ET.parse('f.svg')"`.

## PNG rendering via browser CDP (no local converter)

```
new_tab("file:///abs/path/schematic.svg")   # browser_exec
wait_for_load()
r = cdp("Page.captureScreenshot", format="png", captureBeyondViewport=True)
open("schematic.png", "wb").write(base64.b64decode(r["data"]))
```

`captureBeyondViewport=True` captures the full SVG height, not just the viewport.
Check PNG dimensions by reading the IHDR bytes (`struct.unpack('>II', png[16:24])`).
