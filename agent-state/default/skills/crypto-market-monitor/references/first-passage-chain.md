# First-Passage Time Chain (R7 design — Ed's spec, finalized in discussion)

## The spec (Ed-approved definition; quote-free restatement)
- Epoch/anchor: anchor = current price at segment start; band = anchor ±0.5%. The anchor does NOT move while the segment waits (heartbeats don't re-anchor).
- Settle at FIRST touch: scan tick by tick (tick = 5 min, matching the production gate's check cadence and its close-price comparison — resample 1m closes to 5m closes, do NOT use intrabar high/low). Whichever edge a close crosses first settles the segment as (direction, tick index k).
- Reset on touch: baseline resets to the **close of the touching bar** (production-consistent), and the overshoot beyond the band edge must be recorded and annotated (USD and % of band width).
- No `none` class: a not-yet-touched segment is NOT an outcome — it stays OPEN indefinitely ("keep extending"). Every segment eventually ends up or down, so the algorithm's output is direction + timing only; score timing as hazard P(touch next tick | survived so far) and direction as P(up | touch, state).
- Open segments (not yet settled at data end / live pending) are excluded from scoring until settled — otherwise long tails fabricate accuracy.

## Why not a fixed +1h extension (measured, then rejected in favor of the chain)
- Ranking flips between metric variants on the same online pool rows (n=70): 60-min口径 A2 best / A1 worst; 120-min-extended口径 A3 best / A2 worst. Decomposition: short-window algos (A1/A3) gain big on none-samples (Brier −0.07), the shrink algo (A2) doesn't — the metric choice selects for *timing-skill* vs *direction-skill*, different winners. NEVER adopt a metric change without rescoring existing pool rows under BOTH口径 first.
- Fixed extension creates overlapping evaluation windows across ~20-min-tick samples → correlated errors inflate the promotion z (evidence: none@60 rescue rate 29% under non-overlapping hourly anchors vs 71% under overlapping online ticks — overlap bias, not signal). The touch-reset chain is sequential/non-overlapping, which is what makes its z trustworthy; still bootstrap z at SEGMENT level, not tick level (ticks within a segment are correlated).

## Empirical chain stats (271d BTCUSDT, close-based, non-overlapping chain, 5m ticks)
- 3,264 segments ≈ 12/day; length median 10 ticks, p25 4, p75 26, p90 58; 54.9% touch ≤1h, 27.2% 1–3h, 17.9% >3h (long-tail direction ≈ noise — timing is where the edge lives).
- Overshoot beyond band edge: median $55.6, mean $98, p90 $229 ≈ 17% of the 0.5% band; log(length) vs overshoot corr −0.17.
- Hazard curve H0 (per-tick touch prob): k=1 4%, k=6–12 ~5%, k=24 3%, k=48 1% (dead segments decay).
- Vol-state conditioning (range of prev 12 ticks at anchor, hi/lo split): hazard at k=6 is 10% hi vs 2% lo (~5x) — timing half is strongly predictable; direction half ≈ coin flip, worth testing P(up|k,state) deviation.
- Chain builder + segment store: scratch-recipe rebuilt per use; segments persisted to `~/CryptoResearch/strategy/data/r7_segs.json` ({k, d, ov, ovp, p0}).

## Rescoring pitfalls (re-scoring live pool rows under an alternative label)
- Check data coverage FIRST: the cached `btcusdt_1m.csv` routinely ends BEFORE the newest pool rows (weekly refresh) — silently yields n=0 usable. Fetch fresh klines from Binance (`/api/v3/klines` 1m, 1000/request loop) covering pool t-range + longest extension window before rescoring.
- Anchor reconstruction from bar closes mismatches the live ticker-price anchor on ~16% of borderline rows — always print the mismatch count and quote rescoring numbers as directional, not exact.
- Pool-log `t` is epoch seconds; align with kline ms via bisect and use the last bar at/before t as the anchor bar.
- Skip rows whose extension window hasn't elapsed yet (would label with future-missing data).

## Tradability findings (2026-12-12, answer to Ed's "raise the band?" — NO)
- Segment anti-persistence (confirms R1 fade, never chase): P(up | prev seg up)=45.7% (n=1584, CI 43.3-48.2); P(up | prev up,up)=43.1% (n=724, CI 39.5-46.7, fully <50 = strongest reversal signal); prev dn → 51.2% up. Direction: fade the streak.
- Band-width scan (fade rule, taker 0.05%/side = 0.10% RT, 271d): net/seg −0.090% @±0.5%, −0.073 @±1%, −0.135 @±1.5%, −0.187 @±2%; +0.211 @±3% but z=0.78, ~160 segs, p90 hold 5 days → not bankable. Fade win-rate edge 8.6pp at ±0.5% shrinks to ~2pp by ±1.5-2% — the reversal edge is a MICROSTRUCTURE effect that dies with band width, while per-trade cost is fixed: no taker band works (the "widen the band" question has no solution).
- Extra hostility: losing fade segments are trend segments whose overshoot is systematically larger — overshoot helps the trend and punishes the fade; per-seg net is worse than naive (2p−1)(B+ov) arithmetic suggests.
- Standing conclusion: the chain is a SIGNAL layer (hazard scheduling: hi/lo vol state 5x touch prob; directional tilt from streak reversal), never a standalone taker strategy. The only arithmetic-viable trade form = maker execution (limit beyond the edge: capture overshoot as entry discount, 0-2bp cost). Next experiment: maker fade — post-touch overshoot retrace depth/harvest.
