---
name: verilog-rtl-design
description: Use when designing, verifying, or synthesizing Verilog RTL.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [verilog, rtl, fpga, asic, iverilog, yosys, synthesis]
    related_skills: []
---

# Verilog RTL design & verification

## When to Use
Designing a new Verilog module (encoders, arbiters, FSMs, datapath), writing or debugging its testbench, proving synthesizability, or measuring/optimizing gate count.

## Deliverable rules (always)
- The RTL code itself is the deliverable: show the full module in the reply, plus file paths. Do not make the user open a file to see the design.
- Never present unverified RTL. Run a self-checking testbench (iverilog) and report checks/errors counts. When the task mentions gate/area minimization, also synthesize (yosys+ABC) and report real cell counts, not hand estimates.
- "Make it synthesizable" usually means "prove it": answer with yosys `check` (no latches/combinational loops) + `stat` output, and write generate blocks with slice assignments (`assign x[4*j +: 4] = {...}`) instead of per-bit wire drives, which strict synthesis front-ends dislike.
- Write the RTL and TB to files FIRST, then provision tools — never leave the user waiting through toolchain setup without seeing the design.
- Synthesizable-by-default style: continuous assigns + one clocked `always`, async reset, no `#delay`/`initial`/`fork` in the RTL (TB may use them).

## Procedure
1. Write the RTL module.
2. Write a self-checking TB whose golden model is written independently of the RTL structure (behavioral spec, not a copy of the DUT logic). Directed tests (every input position, full walk, wrap-around, idle gaps) + randomized soak; `$display` checks/errors and PASS/FAIL.
3. Simulate: `iverilog -g2005 -o sim.vvp rtl.v tb.v && vvp sim.vvp`.
4. Synthesize for gate count: `yosys -l synth.log -p "read_verilog rtl.v; synth -top <mod>; abc -g AND,OR,NAND,NOR,XOR,XNOR,MUX; stat"`. Never `yosys -q` — it swallows the stat output.
5. For minimization claims, synthesize a naive textbook baseline through the same flow and report the comparison table.

## Pitfalls
- Counting yosys cells with grep: use single quotes — `"\$_"` in double quotes gets shell-expanded and matches nothing.
- Scratch dirs are pruned after 24h idle — copy deliverables somewhere durable or warn the user with the path.
- `iverilog -V` may print "Unable to get version from ivlpp" warnings after a relocated install; they are cosmetic if compile+sim run fine.

## References
- `references/eda-toolchain-rootless.md` — install iverilog + yosys + ABC without root (apt-get download + dpkg-deb -x) and the exact path/library fixes.
- `references/rtl-minimization-patterns.md` — gate-minimized round-robin/priority-encoder structures, grey folding, mask-update decode, TB golden-model pattern.
- `scripts/setup_rootless_eda.sh` — run to provision the whole toolchain into a local prefix.
