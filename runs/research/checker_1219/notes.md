# Independent check, 19 Dec 2026: Score exit test and time cut-off test

Scripts checked: `src/research/score_exit_fixes.py`, `src/research/score_time_cutoff.py`. They were run from the longnq scratch copy (Dukascopy NQ 5-min, 2020-01 to 2026-12-18).
My scripts are in this folder: `indep.py` (signals from the live engine's own `scores()` plus my own simulator), `fillcheck.py`, `spot.py`, `faithful.py` and `cutoff.py`. The CSVs next to them hold the full tables.

## What reproduces
- My independent rebuild matches the calibration exactly: V0 on 2020-25 gives n 6,671, +1.61 pts/trade, t 2.97. The hold-out (Aug 2026 to 18 Dec) gives n 540, +6.19.
- All 8 variants and all 4 cut-offs match the logs exactly. The variant flags are applied as described: V2 has breakeven only, V7 arms the trail at +2 ATR, and V1 has no stop moves. The period splits and the worst month (sum of points per calendar month, 2020-25) are computed correctly, and the adopt-rule logic is correct.
- No look-ahead in the usual sense: the breakeven and trail are updated from bar j's extreme and only take effect from bar j+1. Within a bar the stop is checked before the target. One position at a time.

## Mismatches with the live engine (src/ig_score_engine.py)
1. **Fill at a stop level the market has already passed (main finding).** After bar j, the backtest moves the stop to the trail or breakeven level even when bar j's close is already beyond it. On bar j+1 it then fills at that level, although the price is already past it.
   - In the live engine, IG rejects a stop on the wrong side of the market and the engine keeps the old stop. In dry mode the fill is at market.
   - Example: the 2022-10-31 short. After the 09:40 bar the trail goes to 11422.4 while the close is 11430.0. The backtest books +19.4; the realistic result is about +11.
   - 12.1% of V0's 2020-25 exits are filled this way, against 0.8% for V1. The bias therefore favours the tight exit (V0) most.
2. **The 3h cap counts 36 data bars, not wall-clock time.** The live engine uses `k=(ts-sig_ts)/300 >= 36`. The data has holes: most days have no bars from about 16:15 to 18:00 NY, and there are some mid-session gaps. So the backtest holds trades across holes for hours longer than live would. 616 V0 trades and 939 V1 trades cross a hole.
3. **The research entry window includes the 15:55 bar** (`cash` = start before 16:00). The live engine stops at 15:50. Small effect: V0 has 108 fewer trades with the live window.
4. **Hold-out data is incomplete.** Share of weekdays with fewer than 78 cash bars: Aug 33%, Sep 23%, Nov 57%, Dec 50%. In 2020-25 it is 4%.

## Live-faithful re-run (live window, wall-clock cap, rejected stop updates, gap fills at the open), 2020-25 pts/trade
| variant | 2020-25 | t | 2020-22 | 2023-25 | hold-out | worst month |
|---|---|---|---|---|---|---|
| V0 panel | +0.30 | 0.52 | 0.60 | 0.02 | +1.40 | -759 |
| V1 no BE/trail | +1.58 | 1.29 | 1.97 | 1.20 | -2.53 | -942 |
| V4 BE25 trail3 | +0.91 | 1.14 | 1.47 | 0.37 | -0.09 | -797 |
| V5 BE50 trail1 | +0.95 | 1.24 | 1.20 | 0.71 | +0.03 | -794 |

Under this model every variant beats V0 on the 2020-25 mean, and most beat it in both halves. None is adopted, but only because of the hold-out (n about 350-510, all t below 1.3, and the data is incomplete) and the worst month. V0's backtest edge is mostly the fill artefact: +1.61 falls to +0.30, t 0.52.

## Claim 2 (time cut-off)
In the live-faithful re-run: C0 +0.30, C1 -0.01, C2 -0.42, C3 +0.32. C3 fails on 2023-25, the hold-out and the worst month. Entries after 14:55 earn +2.32 pts/trade (n 869), against +3.76 in the original backtest. The ranking and the "not adopted" result hold. Labelling issues: "C0 = to 15:50" in fact includes 15:55, and the absolute levels are inflated by mismatch 1.
