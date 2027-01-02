# AOI MntDude65 rebuild - rules before the run, 2 Jan 2027 (definitions from the author's guide; see GUIDE_NOTES.md)

Earlier work read first: doc 192 (ICT trend sweep: US Tech 100 15-min about zero / negative; BTC 1h with a 4h bias +0.1R), doc 198 (fading range sweeps on BTC
failed), doc 507 (sweep/reclaim at a fresh range edge with the daily trend 56% win). None used the author's pairing (1-minute chart, 15-minute candles) or CISD.

Data: QQQ 1-minute, New York cash hours 09:30-16:00, 2016-Nov 2026. HTF = 15-minute candles built from it. Cost: 1 index point round trip at ~25,000 = 0.4bp,
charged as 0.5bp a trade (IG cash-hours spread); reported also at 1.0bp. R = entry to stop. Build 2016-2020, judged 2021-2026.

Setups (shown for shorts; longs mirrored). A, B, C = consecutive 15-minute candles.
 SWEEP: B's high is above A's high and B closes back below A's high (a reclaimed high). High sweep -> short bias (guide: "a high sweep favors shorts").
 M1 sweep only: short at B's close. Stop: B's high. Target: A's low (the opposite end of the swept candle). Time stop: 4 candles (60 min) or the cash close.
 M2 reversal model (guide: "projects C4 into a new gap when C3 closes inside C2"): SWEEP as above, then C closes inside B's range without exceeding B's high
    -> short at C's close, stop B's high, target A's low, same time stop.
 M3 sweep + confirmed CISD: after the sweep high prints, take the unbroken run of up-closing 1-minute bars that ends at the high; CISD level = the open of the
    first bar of that run. First 1-minute close below that level = CISD. Short at that close if it comes at or after B's close (confirmed) and within 15
    minutes of it; (M3e "early": any time after the high, B need not have closed). Stop B's high (the sweep extreme), target A's low, time stop 60 min.
 M4 CISD retest: after a confirmed CISD, first 1-minute bar that trades back up through the CISD level and closes below it -> short at that close; same stop/target.
 M5 continuation: C is a strong candle (body >= 0.6 of range) closing beyond B's extreme and leaving a three-candle gap (A's low above C's high for a down move)
    -> enter on the first 1-minute touch of the gap's near edge within the next 2 candles, in C's direction; stop the gap's far edge (A's low);
    target 1 x C's range from C's close (guide: maximum draw 1 C3 range).
 M6 order block (swing length 5 on 15-minute candles): bearish block = the last up candle before a close below a confirmed 5-bar swing low. First retest =
    price returns to the block's near edge (its low): short there; "held" = one block-height down from the near edge before the far edge (its high) is hit.
Each reported: all cash hours, NY AM 09:30-11:00, NY PM 13:30-16:00; longs and shorts; ungated, then gated by the guide's "Automatic" bias (the next higher
candle: only shorts when the current 1-hour candle has swept the previous 1-hour high and not the low; mirror for longs) and by the daily trend (doc 507's finding).
Attempts after the first pass (declared now): (a) target 2R instead of A's far end; (b) stop moved to breakeven at 1R; (c) only when A's range >= the
20-candle median (a sweep of a meaningful level). Pass for demo: mean R > 0 after 0.5bp with t >= 2 in both periods. Made money short of that -> paper/demo
measurement. Lost after all attempts -> closed.

## Fault found in my first run (2 Jan, before any verdict): "M3e early CISD" used the future
It took the candle's FINAL high (known only at its close) as the sweep extreme and only counted candles that later closed back inside, then entered before
the close. That is look-ahead; its +5.35bp (t 37) is void. Honest version declared here (M3h): walk candle B minute by minute. When a minute makes a new
running high above A's high, the sweep is live: CISD level = open of the first bar of the unbroken up-closing run ending at that minute. The first later
1-minute close below that level, before a newer high, while still inside B or within 15 minutes after B starts its successor, is the early CISD: short at that
close, stop the running high, target A's low, time stop 60 minutes. One entry per candle (the first, either side). No condition on how B closes.
Variants as before (2R target, breakeven at 1R) and the same splits and gates.

## Further attempts (2 Jan 2027, stage 3) - declared before the run
Same setups, generalised to any chart/candle pairing (script gen.py): M1 sweep at the candle close, M2 reversal model, M3h honest early CISD (bar by bar),
M5 continuation into the gap. Base bar / higher candle:
 (a) QQQ cash hours: 5-minute bars with 65-minute candles (six a day, his "5m -> 1H"); 15-minute bars with 195-minute candles (two a day, his "15m -> 4H").
 (b) NQ futures 5-minute, round the clock (data_nq_cache, 2020-26): 5-minute bars with 1-hour candles; 15-minute bars with 4-hour candles; split by his
     windows in New York time: Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-11:00, NY PM 13:30-16:00. Cost: 1 point round trip 09:30-16:00 NY, 2 points
     otherwise (IG's quoted US Tech 100 spreads), converted to bp at the entry price.
 (c) BTC (Binance 5-minute, data_binance): 5m -> 1H, 15m -> 4H, 1H -> 1D. Cost 4bp round trip (limit-order fees, as doc 192) and 10bp.
Time stop 4 higher candles. Trend gate reported for each: with / against the 50-candle EMA of the higher timeframe (doc 192's finding on BTC was that the
bias filter makes the sweep work). Periods: first half / second half of each sample. Same pass marks.
