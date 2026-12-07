# sky130 models + ngspice setup

## Device model source

Official sky130_fd_pr SPICE models: `git clone --depth 1 https://github.com/google/skywater-pdk-libs-sky130_fd_pr`.
Use `models/sky130.lib.spice` — it has `.lib <corner>` sections (tt, ss, ff, fp, sf, …):

```
.lib "/abs/path/sky130_fd_pr/models/sky130.lib.spice" tt
... your circuit ...
.endlines
```

Do NOT hunt for `sky130_fd_pr__main.lvs` via raw URLs under `RTimothyEdwards/open_pdks`
or `google/skywater-pdk` — those paths 404; the models live in the
`skywater-pdk-libs-sky130_fd_pr` repo.

## Known raw-library breakages for ngspice

1. **Bare PSM include.** `cells/nfet_05v0_nvt/sky130_fd_pr__nfet_05v0_nvt.pm3.spice`
   contains a dotless `include "sky130_fd_pr__esd_nfet_05v0_nvt.pm3"` (Xyce/PSM syntax)
   that ngspice rejects. Comment it out (`* include ...`) — the esd device is not needed
   for analog design.
2. **Model binning (unresolved with the raw lib — verify before full runs).** Subckt
   wrappers instantiate the unsuffixed model name `sky130_fd_pr__<dev>__model`, but the
   corner files define per-geometry bins `sky130_fd_pr__<dev>__model.N` (each bin header
   comment gives its W,L). ngspice then errors `could not find a valid modelname`.
   The installed open_pdks flow post-processes the corner files into unsuffixed models;
   with the raw lib you must resolve bins yourself: pick the bin whose (W,L) matches the
   device geometry (bins are keyed by W and L values in the `* ... Bin NNN, W = , L =`
   comments) and define the unsuffixed `.model` name from it. Test with a single-device
   sweep netlist before running any design.

## ngspice without root

```
apt-get download ngspice
dpkg-deb -x ngspice_*_amd64.deb ~/.local/ngspice
export PATH=~/.local/ngspice/usr/bin:$PATH
export NGSPICE_SCRIPTS=~/.local/ngspice/usr/share/ngspice/scripts
```

Without `NGSPICE_SCRIPTS` (or a copy of `spinit`+`setplot` in the run dir) ngspice warns
it cannot find spinit. Run batch: `ngspice -b tb.sp`; capture vectors with `wrdata file.dat v(node) i(src)`.

## ngspice / sky130 pitfalls (each cost hours — check these FIRST when gain is wrong)

- **`1M` means 1 MILLIOHM, not 1 megaohm.** ngspice suffixes are case-insensitive:
  `M` = milli, `meg` = mega. A "1M" feedback/balancing resistor silently becomes ~0 Ω and
  shorts the node it connects (symptom: two nodes equal to 6 digits, gain ≈ passive
  divider ratio, stage impedance ≈ 1/gm). ALWAYS write `1meg`, `10k`, `1e9`. Reproduce
  with a two-line netlist `R1 a b 1M` + `.print dc v(a)` before believing any circuit bug.
- **One analysis card per run.** This build executes only the FIRST of `.dc`/`.ac`/`.tran`
  in a file — put each analysis in its own netlist file.
- **`.print` prints only the first two vectors.** Two vectors per `.print`, one run each.
- **Control-section `step` is broken and netlist `.step` is unimplemented** in some
  builds. Use netlist `.dc` sweeps (single sweep variable) driven from Python.
- **Duplicate `.param` keeps the FIRST definition** — to sweep a parameter, sed the
  netlist file itself, don't append an override `.param`.
- **sky130 subckts do not forward `nf`** to the inner BSIM4 device, and each finger is
  capped at wmax=100 µm (pfet_01v8). Wide devices = explicit parallel `X` instances.
- **All-off DC solution is KCL-consistent** via subthreshold leakage: `.op` may converge
  to everything-off with plausible node voltages. Seed with `.ic v(...)=…` at the
  intended operating point, add a 100 MΩ `Rstart` pull on floating mirror nodes, and if
  still stuck do a supply-ramp continuation (`.dc Vsupply 0.1 1.8 0.1`, take the last
  point) to prove the ON solution exists.
- **PFET threshold is empirical, not the card value.** sky130 pfet_01v8 behaves as a
  ~1.05 V-threshold device (measured Vsg@12.5 µA ≈ 1.30 V), so a PMOS input pair cannot
  be biased at CM=VDD/2 on a 1.8 V supply — use an NMOS input pair.
- **Closed-loop stability: check the AC peak, not just −3 dB.** A buffer passband flat to
  −3 dB can still carry a 15 dB resonance (PM ≈ 10°) that latches into sustained
  oscillation under large-signal steps. Sweep the Miller cap until the closed-loop peak
  is ≤ 2 dB (here 2 p → 20 p fixed it; 7 MHz mirror pole was the culprit).
- **NMOS input-pair CM window is narrow** (~0.6–1.2 V at VDD/2 here). Driving a full
  rail-to-rail square into a buffer kills the pair's conduction and forward-biases gate
  leakage (node pulled ABOVE the source max). Fit the signal with a divider whose bottom
  resistor ties
  to a reference, not ground: `v(f) = v(in)·R2/(R1+R2) + Vref·R1/(R1+R2)` — one RC gives
  attenuation, level shift AND the filter pole with no coupling cap (a coupling cap +
  bias resistor adds an HP corner that sags the flat-tops: keep f_HP < f_signal/10).

## Device characterization recipe (ground sizing in BSIM4)

Per device type × L × candidate W, generate a batch netlist (see
`/home/kevin/opamp-sky130/scripts/characterize.py` as a working template):

- NFET: `X1 ds g 0 0 sky130_fd_pr__nfet_01v8 w=W l=L`, 1-ohm sense resistor between
  drain node `d` and `ds`, `Vd d 0 <vds>`, `.dc vg 0 VDD 0.002`, `.print dc i(Vd)`.
  Sign: Id = −i(Vd). No `m=` (unsupported), add `.option scale=1`.
- PFET: source at VDD, sense resistor on the drain side, `.dc vg 0 VDD 0.002`;
  report Vsg = VDD − vg, Isd = +i(Vd).
- Extract with stdlib Python: gm = dId/dVg (finite difference on the fine sweep), Vgs at
  target Id by interpolation, ro from Id at two Vds points (e.g. 0.4 and 1.0 V) at the
  Vgs that gives target Id.
- Build a gm/ID and ro table; size gm from GBW = gm1/(2π·Cc), SR = I_tail/CL, gain from
  gm·(ro‖ro) products. Prefer gm/ID ≈ 15–25 S/A for the input pair (moderate inversion).
- Parse `.print` tables with regex `^\d+\t` + one group per vector — the index column is
  consumed by the pattern, so vector k is group k (off-by-one here cost a debug cycle).
