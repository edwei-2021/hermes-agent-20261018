---
name: analog-spice-design
description: Design and simulate analog CMOS circuits on open PDKs.
---

# Analog SPICE circuit design on open PDKs

Design transistor-level analog circuits (op-amps, mirrors, references) using open PDKs
(SkyWater sky130 first choice), deliver a simulatable SPICE netlist + testbench AND a
schematic drawing (SVG + PNG) — the user expects both, and drawing early catches bugs.
Use this skill whenever the task involves PDK-based transistor-level design, ngspice
simulation of analog blocks, or drawing a circuit schematic.

## Workflow (in this order)

1. **Get PDK device models + simulator.** Follow `references/sky130-ngspice-setup.md`
   for the correct model repo, the ngspice `.lib` corner syntax, no-root ngspice setup,
   and the two known raw-library breakages (bare PSM `include`, model binning).
2. **Characterize devices before sizing.** Never size from square-law guesses alone.
   Sweep real BSIM4 Id–Vgs at 1–2 Vds points per device type/L via ngspice batch
   (`wrdata`), extract gm/ID, Vgs@target-current, and ro; build a small table, then size
   gm/ro budgets from it. Recipe in the setup reference.
3. **Write netlist + testbench.** Subckt with `.param`-driven W/L; testbench runs:
   `.op` (verify branch currents match the budget), DC transfer, AC open-loop
   (DC feedback `Rfb 1e9` from out to in_n, AC source on the input; or break the loop
   with a large L), transient step for SR/settling. Reference `CL` explicitly.
4. **Draw the schematic BEFORE trusting the netlist** — see
   `references/svg-schematic-drawing.md`. Drawing forces you to trace every DC current
   path and has caught real bias bugs here; regenerate it whenever sizing changes.
5. **Iterate sizing against specs** (gain, GBW, PM, SR) with the characterization data;
   update `.param` values, re-run, then regenerate the schematic with final numbers.

## Always-on rules

- **Trace the full DC current path VDD→VSS for every branch before simulating.** Bias
  polarity follows the device type: a PMOS input pair needs a PMOS tail current source
  to VDD (its sources feed DOWN into the tail); NMOS loads set the branch current. An
  NMOS tail under a PMOS pair cannot bias it — this exact bug appeared and was caught
  only by drawing the schematic.
- **When measured gain is absurdly low, audit every unit suffix first** (`1M` = 1 mΩ in
  ngspice — megaohms must be `1meg`), then check the other items in
  `references/sky130-ngspice-setup.md` § pitfalls before touching device sizing or PDK
  model internals — a suffix bug mimics dead stages, low ro, and binning problems.
- **Mirror-ratio consistency across bias stacks.** When diode-connected bias stacks
  generate gate voltages, every mirror fed by a stack must size as a ratio of that
  stack's own reference device (tail = k×W_ref, second stage = k×W_ref, …). The
  second-stage DC output point is set by the balance of the two output devices, so
  their ratios must match their target currents exactly.
- **Draw the schematic early, not as final decoration** — it is a netlist review tool.
- Deliverables: netlist + testbench + run command + measured results table + schematic
  SVG and PNG paths. State which PDK corner (default `tt`) and supply voltage.
- Verify claims with actual ngspice output; never report specs as met without a run.

## References

- `references/sky130-ngspice-setup.md` — model repo URLs, `.lib` corner usage, pm3
  include patch, model-binning mechanism, no-root ngspice, device characterization recipe.
- `references/svg-schematic-drawing.md` — stdlib-only SVG schematic generator (MOS
  symbols, net labels, rails) and PNG rendering via browser CDP screenshot.
