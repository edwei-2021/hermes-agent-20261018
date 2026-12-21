# Gate-minimized arbiter / encoder RTL patterns

Round-robin priority encoder (N requests, log2N grey-coded registered output) — fewest-gates structure:
- **Rotating mask, one shared encoder**: a thermometer mask register marks eligible requests; `eff = req & (mask | ~|(req & mask))` encodes the masked set when non-empty, else the full set. Avoids a second encoder AND the rotate/un-rotate barrel shifter of textbook designs (the usual gate hogs).
- **Two-level tree** instead of a one-hot grant decode or a 16-level chain: groups of 4; within-group winner (d3 highest) `y1 = d3|d2`, `y0 = d3|(d1&~d2)`; group priority `sel1 = a3|a2`, `sel0 = a3|(~a2&a1)`; one shared 4:1 mux for the low bits.
- **Grey folding**: `gray = bin ^ (bin>>1)` collapses to 3 XORs placed right after the tree — no separate bin→grey converter.
- **Mask update decoded from the selects**, not from a one-hot grant vector: `mask_nxt[4j+m] = (j<sel) | ((j==sel)&(m<lo))` — no subtractor or prefix chain.
- **Mask direction is a correctness trap**: with MSB = highest fixed priority, the mask after granting k must be bits BELOW k (`mask_nxt[i] = i < winner`), so the just-granted requestor drops to lowest priority. Masking to bits above k looks symmetric but re-grants the top requestor forever while lower ones starve — verified wrong by simulation.
- **Hold-on-idle registers** (update only when valid): zero extra mux gates and fairness survives idle gaps.

Measured (yosys+ABC, 2-input library): 16-input RR + grey register = 129 gates + 21 FFs vs 223 gates + 8 FFs for a rotate→encode→un-rotate baseline (~42% fewer gates, +13 FFs for the thermometer mask — offer the pointer variant if FF count matters more).

TB golden-model pattern: implement the spec behaviorally (mask register + MSB-find), step it in lockstep with the DUT clock, compare the DUT's registered outputs after each posedge, and update the model only when the DUT would update (valid). Directed cases: every single-request position, all-ones full walk with wrap, explicit wrap after top grant, idle gaps between grants, then a randomized soak with sprinkled idle cycles.

**A model that mirrors the RTL's algorithm cannot catch algorithm bugs** (a mask-direction bug passed a 5000-cycle soak because the model copied the same wrong mask update). Add a spec-level fairness property test: hold a random multi-bit request vector until every member is granted, assert all are served within popcount(vec) cycles. Also verify one-hot stimulus constants programmatically (hex typos silently add phantom request bits).
