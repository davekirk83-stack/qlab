# 489 — BTC/crypto open-interest build-up as loaded leverage (28 Dec 2026): registered rules LOST; post-hoc mirror not confirmed

Live account: runs/ig_live/book_eq.json pot.acc = £394.51 (day 2026-12-28; started £493.68 on 2026-11-10). Rules and pass marks committed before each run (src/research/oi_buildup_489.py, oi_buildup_489b.py; data fetcher src/research/fetch_oi_metrics.py). Outputs runs/research/oi489/. Checker (own code, rules only): runs/research/checker489/chk.py.

## Where it came from / who is forced
Perpetual-swap traders post margin and are liquidated by the exchange when price moves against them. A one-day jump in open interest counted in COINS (so price cannot cause it) means many new leveraged positions opened near the same price; their liquidation prices sit a few percent away, so a modest adverse move forces market orders that carry price further. CryptoQuant (Nov 2026) says the median 30-day return after a big one-day OI rise is −1.6%. Not in earlier docs (199 tested OI flush buys, n 12, and OI-confirmed breakouts). Vehicle: IG BTC spread bet or the crypto paper books as a gate.
New data pulled free: Binance USDT-M daily metrics archive (data.binance.vision), BTC from Sep 2020, nine other coins from Dec 2021, into data_long/metrics/.

## Rules (fixed first)
Signal: day-over-day change in OI (coins) at 23:55 UTC, z-score vs prior 90 days ≥ 2. Entry next day's 00:00 open, hold 7 days, one position at a time, cost 20bp + 3.5bp a night (assumed IG-like, not checked against live quotes). R1 short after a build on an up day; R2 long after a build on a down day. TRAIN entries to 30 Jun 2023, TEST from 1 Jul 2023.

## 1. Did it make money? No (registered rules)
| BTC, 7 days, net bp per trade | TRAIN | TEST | TEST halves | random-date percentile |
|---|---|---|---|---|
| R1 short after up-day build | −82 (n 16) | **−359 (n 19, t −1.9)** | −643 / −103 | 3 |
| R2 long after down-day build | −365 (n 7) | **−462 (n 15, t −1.8)** | +292 / −736 | 0 |
Other horizons (1 and 30 days) also negative or nothing. Nine other coins, same rules, TEST pooled: R1 −236 (n 204, t −2.5, 2 of 9 coins positive), R2 −86 (n 124). **CLOSED as registered (lost money on unseen data and on unseen coins).** The CryptoQuant claim does not hold on this data.

## 2. The pattern behind the losses (post-hoc, so a hypothesis only)
The losses sit far outside random entry days, in the direction of CONTINUATION: after a big OI build on an up day price tended to keep rising, on a down day to keep falling. Mirror rules C1 (long after up-day build) and C2 (short after down-day build) were registered before running on the nine coins it was not found on:
| 9 coins pooled, net bp per trade | TRAIN | TEST | TEST halves | coins positive in TEST |
|---|---|---|---|---|
| C1 long after up-day build | −145 (n 84) | **+147 (n 204)** | +410 / −96 | 6 of 9 |
| C2 short after down-day build | +267 (n 37) | −3 (n 124) | −444 / +223 | 4 of 9 |
BTC for information: C1 TEST +270 (n 19) but the top 3 trades are 100% of it (the other 16 net about −9bp). **Mirror fails its marks (TRAIN negative, halves flip sign, clustered t about 1.2).** Not a book. C1 stays on a paper watch line only because it made money in TEST: not proven, not stable.

## 3. Independent check 489: AGREES
Checker rebuilt everything from the rules with its own code and matched every figure (one 1bp rounding). No look-ahead, alignment or gap error. It notes: BTC rose in both windows so any short loses on average, but R1 is still about 270bp worse than a plain short; 33–47% of a coin's build days coincide with another coin's, so the pooled n is overstated. Week-clustered t for pooled C1 TEST: checker 1.23; my script printed −0.13 (it averages weekly means, a different clustering). Neither reaches 2.
Event/calendar check not run (nothing passes).

## Verdict
Registered idea CLOSED (lost money). Mirror: unconfirmed lead, paper watch only. No book, demo or live change.

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log. score_trades.csv 33 trades, net +£1.15 (computed from the gbp column; last closed 24 Dec 18:10; 3 new on 24 Dec: +0.67, −0.48, −0.39). The latest demo run in last_run.log died at login with an IG 403 "Custom Deny Page" (runner IP refused), so no demo bars were logged by that run; worth watching, retry usually clears. Still on the job list.

## Next
1. Not pursued: more OI variants (would be fishing after a closed result).
2. Still untried: oil futures curve on dated contracts, OPEC days, month-of-quarter tilt on the daily dip books.
