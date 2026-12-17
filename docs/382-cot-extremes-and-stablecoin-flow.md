# 382 — Two new ideas, 17 Dec 2026: CFTC speculator extremes (CLOSED as registered) and stablecoin supply surge into BTC (IN TESTING, paper tracking)

Live pot: runs/ig_live/book_eq.json pot.acc = £386.80 (day 2026-12-17; started £493.68 on 2026-11-10). Scripts src/research/cot_extremes.py, stablecoin_flow.py (rules and pass marks committed before each run). Outputs runs/research/cot382_out.txt, stable382_out.txt. Checkers (own code, rules only): runs/research/checker382a/chk.py, checker382b/chk.py. New data: data_cot/cot_legacy.csv (CFTC public API, fetch_cot.py; the cftc.gov zip files are blocked from here, the API works), data_macro/stablecoin_supply_llama.csv (DefiLlama, free).

## A. CFTC Commitments of Traders: contrarian to speculator extremes (original; IG daily book, 14 markets, 20-day holds)
**Where it came from:** nothing in our docs used the weekly CFTC positioning report. Large speculators (funds, CTAs) trend-follow and crowd one side; at a 3-year extreme they have already bought, are the most exposed to a forced exit, and hedgers are positioned for the turn. Direction fixed: against the crowd (short at 90th percentile, long at 10th).
### 1. Did it make money? No.
Net bp per trade after financing (1.0-1.9bp a night) and spread:
| | TRAIN 2000-12 | TEST 2013-26 | A 2013-19 | B 2020-26 |
|---|---|---|---|---|
| ALL (n 619 / 738 / 385 / 353) | -42.4 | -40.5 | -31.8 | -50.0 |
| LONG (296 / 366) | +9.2 | -31.5 | -1.5 | -62.9 |
| SHORT (323 / 372) | -89.6 | -49.4 | -60.5 | -36.7 |
Gross before costs: +7.5bp a trade on TEST (checker), against about 48bp of financing and spread per 28-night hold. 5 of 14 markets positive (SPX +27, NDX +8, OIL +9, GBPUSD +4, USDCAD +7). Placebo (13 weeks later) is worse, so there is a small timing signal in excess terms (+10.6bp ALL) but far below cost.
### 2. Proven? Moot. **Verdict: CLOSED as registered (M1 fails on every leg, TRAIN and TEST; M3 36%).** **Checker reproduced n, net, hit and t exactly; no look-ahead.** Its point: the cost per night (flat financing both ways) decides it; a futures-based or longer-hold form would not change the gross +7.5bp. Event check not run (nothing made money). Sensitivity lines are in the output file (reported only).

## B. Stablecoin supply surge into BTC (original; spot long-only, held days to months)
**Where it came from:** new data. Stablecoins are only minted when real dollars arrive at the issuer, nearly all to buy crypto; a burst of new supply is queued buying power, a contraction is cash leaving. Signal: 28-day supply growth z-score vs the prior 365 days >= +1, one day lag, exit when it falls below. Control: BTC's own 28-day momentum.
### 1. Did it make money? Yes in TEST, but on one trade.
| BTC long | n | net bp/trade | sum | hit | exposure | excess/day (on-days) |
|---|---|---|---|---|---|---|
| TRAIN 2019-22 | 8 | +125 | +10% | 50% | 6% | +9.4bp |
| TEST 2023-26 | 12 | +756 | +91% (log; checker arithmetic +127%) | 83% | 21% | +16.2bp |
| A 2023-24 | 9 | +1004 | +90% | 89% | 38% | +5.8bp |
| B 2025-26 | 3 | +10 | +0.3% | 67% | 2% | -13.2bp |
Worst drawdown on the trade sequence -2% TEST, -22% TRAIN. **One trade (21 Oct 2023 to 3 May 2024, 195 days) is most of it; without it TEST is 11 trades, +16.6% (log sum), 82% hit.** BTC buy-and-hold over TEST was +356%, so the signal sat out most of the rise. The own-momentum control earned about the same in TEST (+98% log, 26 trades, excess +19.7bp a day), so stablecoins add nothing proven beyond price. ETH, same signal: +610bp/trade TEST, TEST B negative. Short leg (descriptive): TEST +713bp/trade, n 7, +50%.
### 2. Proven? No. M1 yes, M3 (ETH) yes, M2 fails (TEST B excess negative; below the momentum control). t 1.35. **Verdict: IN TESTING, PAPER TRACKING only; not closed because it made money in TEST and held up with an extra day of delay (+81%).** Checker reproduced every n, hit, exposure and excess figure; difference in sums is log vs arithmetic only. Data caveat: DefiLlama history can be revised.
### 3. Event/calendar: with 12 trades nothing qualifies; no sit-out proposed.
**Current state:** z = -0.56 on 17 Dec (OFF); contraction side not active either (needs <= -1). Supply about $280bn.

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log; runs/ig_demo/score_trades.csv 16 trades, net +£2.00 (computed from the file; last 16 Dec 19:50). Not yet 20+ clean demo trades; also live at minimum stake (doc 377). Still on the job list.

## Next
1. Paper-track the stablecoin state weekly (data_macro file + Alpha Vantage BTC); log a trade when z >= +1; reassess at 20 trades. Try USDT/USDC separately and exchange-held stablecoin balances if a free series exists.
2. COT: closed as registered; the one loose end is whether a low-financing instrument (futures) keeps the +7.5bp gross; not worth more time unless a cheaper vehicle appears.
3. Open ideas: Russell reconstitution (June), commodity-index roll, IPO lock-up expiry, Bund/gilt auctions.
