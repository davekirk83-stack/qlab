# 367 — EIA crude-inventory release and VIX-expiry Wednesday (10 Dec 2026): both registered rules CLOSED, one small fade hypothesis to paper tracking

Live pot: runs/ig_live/book_eq.json pot.acc = 373.17 (day 2026-12-10, cash -0.70). Scripts: src/research/eia_release.py, src/research/vix_expiry.py (rules and pass marks committed 6cfb71e before the run; only change after: the VIX loader now globs the one-file-per-year Wall Street files, no rule change). Outputs: runs/research/eia367/, runs/research/vixexp367/. Checker: runs/research/checker367/chk.py (written without sight of mine).

## A. EIA weekly crude inventories, Wednesday 10:30 New York (new; IG US Crude and Brent, 55 minutes)
**Where it came from / why:** the number is public at one fixed second, so the surprise lands as one shock. Either slow holders digest it over the next hour (continuation) or the thin book overshoots (fade). Both registered, continuation primary. Release weeks with a federal holiday Mon-Wed excluded. Entry 10:35 after the 5-minute move, exit 11:30. 4bp round trip (assumed, not checked against the IG feed). TRAIN 2020-23, TEST 2024-Nov 2026.
### 1. Did it make money? Not as registered.
| US Crude, k = median 5-min move (31bp) | n | net bp | by year |
|---|---|---|---|
| Continuation TRAIN | 89 | **-8.6** | |
| Continuation TEST | 38 | +16.3 (t 1.26) | 24 +29 / 25 -20 / 26 +37 |
| Fade TEST | 38 | -24.3 (t -1.87) | |
Brent: continuation TRAIN -9.1, TEST +12.6; fade TEST -20.6. At exit 11:00 continuation loses in TEST (-9.9 US Crude, -13.4 Brent). Placebo days (Mon/Tue/Thu/Fri 10:30): continuation TEST +0.9 (US Crude) and +2.9 (Brent), so the Wednesday TEST gain is not clearly special. A post-hoc leg (continue after a down move, TEST +26bp, 21 and 19 events) loses in TRAIN (-11, -6bp): not real. Worst single trade -472bp (TRAIN).
### 2. Proven? No. M1 fails (TRAIN negative), M3 dose fails in TRAIN, M4 weak. **Verdict: CLOSED as registered** (lost money in TRAIN; sign flips between halves).
**Checker (own code, exact match):** the 10:30 clock lands on the right bar in summer and winter (one-minute move 20-23bp at 10:30 against 4-7bp before); no look-ahead. Its find: the FADE with the 11:00 exit (not registered) is positive in both halves: Brent TRAIN +15.3 (t 1.99), TEST +5.4 (t 0.55); US Crude +1.3 / +1.9. It made money in both halves but is tiny, one exit out of four tried, and the 4bp cost is optimistic. **IN TESTING as a hypothesis, paper tracking only, not demo.**

## B. VIX-expiry Wednesday opening fade (new; IG US 500, US Tech 100, Wall Street)
**Why:** VIX derivatives settle on the SPX options opening prices on that morning, so big holders and dealers have a fixed incentive at the 9:30 print (Griffin & Shams 2018). If the opening move is partly forced it should give back. 83 expiry dates computed (Juneteenth 2026 case handled; checker confirmed). Fade the gap-plus-5-minute move at 09:35, exit 11:00; 1.5bp.
### 1. Did it make money? No.
| exit 11:00, net bp | TRAIN (n 48) | TEST (n 33-34) |
|---|---|---|
| US 500 | -4.0 | -4.2 (2026: -22.8) |
| US Tech 100 | -7.4 | -2.7 |
| Wall Street | -3.9 | +0.7 |
Exit 16:00 loses in TEST on all (-20, -18, -1). Other Wednesdays about flat. Larger gaps lose more (k = 20bp: -15 in TRAIN).
### 2. Proven? Not applicable. **Verdict: CLOSED** (lost money in both halves on US 500 and Tech 100; checker reproduced all). The mirror (go with the move) was not registered, so it is not claimed.

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log. score_trades.csv has 7 trades (7 and 9 Dec), net +£0.27 at 1p a point (computed from the file: -0.98 on 7 Dec, +1.25 on 9 Dec); score_signals.csv 29 data rows. Not 20+ trades. Still on the job list.

## Next
1. Brent/US Crude fade-to-11:00: paper ledger, judge after 40+ releases (about 10 months at one a week; too slow, so only if cheap to add to a paper book).
2. Still open: S&P deletions rebound (needs delisted price data), Russell reconstitution, US-only fade-into-close paper ledger (doc 366), 0DTE-share test.
3. Only two ideas today; no third built.
