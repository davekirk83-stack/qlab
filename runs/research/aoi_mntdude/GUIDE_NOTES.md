# AOI MntDude65 indicator - notes from the author's user guide (DK sent screenshots 2 Jan 2027 00:24: "Possibly useful")

Source: @MountainDude65 on X, post of 30 Dec 2026 (TradingView indicator "AOI MntDude65", NQ1!, code protected); 16-page "Complete settings & user guide"
(Pine v6, 143 inputs, 30 Dec 2026). The guide states: "not an automated trading strategy ... No performance statistics are asserted."
Credits in the guide: CandelaCharts FVG Model adaptation; Smart Money Radar [GBB] by GoodBadBitcoin; MountainDude65 HTF CISD engine based on fadizeidan.
These are my notes of the definitions the guide gives (what is needed to rebuild the logic), not a copy of the guide.

## Timeframe pairing (chart -> higher timeframe)
15s->5m, 1m->15m, 5m->1H, 15m->4H, 1H->1D. The example chart is NQ 1-minute with 15-minute HTF candles.

## Pieces and their stated definitions
- HTF candles C2, C3, C4: consecutive higher-timeframe candles. A completed HTF candle is required for a projection.
- SWEEP: the latest RECLAIMED HTF high or low (price takes the prior HTF candle's high/low and closes back inside). A break beyond the sweep extreme
  invalidates it. Live reclaims are provisional until the HTF candle closes.
- Projection bias "Automatic": uses the next higher candle; a HIGH sweep favours SHORTS, a LOW sweep favours LONGS; both or neither = neutral.
- MODEL Reversal (default): "projects C4 into a new gap when C3 closes inside C2". Continuation: needs displacement, a structure break, gap respect or
  inversion and nearby liquidity; C3 body >= 0.6 of its range; target no further than 1 x C3 range from C3's close. "Both" gives reversals priority.
- FAIR VALUE GAP: three-candle gap, forms at the third close, expires on a close through its far edge. HTF gap invalidated by an HTF close below a
  bullish gap / above a bearish gap (can flip to an inverse gap). Midpoint = "consequent encroachment". HTF lookback 5 candles.
- LIQUIDITY pivots: confirmed pivot highs/lows with 2 bars each side on LTF, 15m and 4H; a wick strictly beyond a pivot breaches it. 2 levels shown each side.
- ORDER BLOCKS (Smart Money Radar): swing length 5 bars each side; the last opposite candle before price closes beyond that swing. Retest = first return
  to the block; "held" = moves one zone height away from the near edge before failure; "failed" = reaches the far edge. Midline on zones >= 1 ATR(14).
- CISD: pending (p-CISD, provisional level before penetration), early (e-CISD, provisional HTF sweep signal, can expire/fail), confirmed (qualified signal).
  Retest R = first trade through a CISD level that closes back on the signal side while its extreme holds; xR = failed retest. C2 formation alone does not confirm.
- Sessions (New York time): Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-11:00, NY PM 13:30-16:00 (lunch 12-13 off by default).

## How it will be tested (doc 557 rule) - rules to be fixed in RULES.md before any run
Rebuild on QQQ/NQ 1-minute with 15-minute HTF: (1) HTF sweep + reversal model: C2 high swept by C3, C3 closes back inside C2 -> short into C4 (mirror for
longs); entry on the confirmed CISD (1-minute close back through the open of the run of candles that made the sweep); stop beyond the sweep extreme; targets:
nearest opposing liquidity pivot / the new gap; (2) continuation model; (3) order-block retest hold/fail as entries; (4) each by session window.
Ungated first, then with the author's gates; costs at IG's US Tech 100 spread; both halves. Note earlier work on sweeps/FVG in this repo to be read first.
