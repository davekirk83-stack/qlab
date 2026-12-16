# 380 — Two new ideas, 16 Dec 2026: US corporate tax-date cash drain (CLOSED as registered) and quarter-end USD funding squeeze (CLOSED as registered; a December USD-fall lead goes to paper tracking)

Live pot: runs/ig_live/book_eq.json pot.acc = £383.77 (day 2026-12-16; started £493.68 on 2026-11-10). Scripts src/research/tax_date_drain.py, qend_usd_squeeze.py, dec_usd_fall.py; rules and pass marks committed before each run. Outputs runs/research/tax380_out.txt, qend380_out.txt, dec380_out.txt. Checker (own code, rules only): runs/research/checker380/chk.py. Registered in runs/register/trials.csv.

## A. Corporate tax-date cash drain (original; S&P 500 spread bet, daily book, 4 dates a year)
**Where it came from:** US corporations pay estimated tax on the 15th of Apr/Jun/Sep/Dec. The cash leaves company accounts and money funds for the Treasury's account at the Fed on one known day, so firms raise it in the days before and it flows back as the Treasury spends. Predicted: equities soft into the date (SHORT T-3 to T), recover after (LONG T to T+3). Direction fixed from the mechanism.
### 1. Did it make money? No.
Net bp per trade after 0.9bp + 1.9bp a night:
| | TRAIN 1950-99 | TEST 2000-26 | 2000-12 | 2013-26 |
|---|---|---|---|---|
| DRAIN short (n 200 / 107 / 52 / 55) | -14.8 | +1.5 | +12.9 | -9.3 |
| REBOUND long | +7.6 | -13.9 | +4.7 | -31.4 |
DRAIN confirmations on NDX, DJI, RUT, DAX, N225 are all about zero to +24bp net (t under 1). The single-day event study shows no stable day: T-2 and T-1 are weak in TEST (-12, -9bp) but not in TRAIN (-3, +0.3). The placebo (same window at the 15th of non-tax months) is NOT a benchmark for a short: the S&P rose 49bp on average there, which only reflects drift.
### 2. Proven? Moot. **Verdict: CLOSED as registered (M1 fails; DRAIN net +1.5bp t 0.08; REBOUND loses).** **Checker reproduced every n and net exactly** (placebo n 160 vs my 161, one date). Event/calendar check not run: nothing made money.
Side note (descriptive, not tested): 3-day returns ending on days 20-24 of the month are below average in all four sub-periods 1950-2026 (about -7 to -44bp excess); that is the known weak second half of the month, not a book.

## B. Quarter-end USD funding squeeze (original; IG FX spread bets on a 5-pair USD basket, 4 dates a year)
**Where it came from:** banks window-dress balance sheets at quarter-end, shrinking dollar lending; non-US borrowers pay up for dollars in the FX-swap market (Du-Tepper-Verdelhan 2018). Predicted: USD firm into quarter-end (LONG USD Q-5..Q), easing after (SHORT Q..Q+3). Costs 1.5bp a pair round trip + 1bp a night.
### 1. Did it make money? No.
| net bp | TRAIN 2004-13 | TEST 2014-26 | 2014-19 | 2020-26 |
|---|---|---|---|---|
| SQUEEZE long USD (n 40 / 51 / 24 / 27) | -18.9 | -0.1 | +1.8 | -1.8 |
| RELEASE short USD | -8.1 | -11.8 | -22.0 | -2.8 |
Only 2 of 5 pairs positive for the squeeze, 1 of 5 for the release. **Verdict: CLOSED as registered** for both legs. **Checker reproduced every number.** Noted by the checker: FX files carry some thin holiday bars (Dec 25 present in some years), so "5 days back" shifts by a day in some years.

## C. Lead from B: the dollar FALLS into year-end (post-hoc, registered before its confirmation run)
In B's December-only subset the long-USD squeeze lost in all 12 Decembers 2014-26 (net -52.6bp). That is the opposite of the prediction, found after seeing results, so the rule was written first and confirmed only on years it was not found on: SHORT the USD basket, close of the 5th day before the last December trading day to that day.
| | n | net bp | years positive | t |
|---|---|---|---|---|
| Found sample 2014-25 | 12 | +35.5 | 11 of 12 | 4.16 |
| Confirmation 2004-13 | 10 | +11.6 | 6 of 10 | 0.70 |
Per pair on 2004-13: AUDUSD +75, EURUSD +20, USDCAD -4, USDJPY -7, GBPUSD -13 (2 of 5). Controls: the same window in March, June, September is not positive (Sep 2014-26 -69bp, 1 of 13), so it is a December effect, not generic drift. Gold over the same days rose in 18 of 22 Decembers (mean +114bp; 2004-13 mean +148bp): a descriptive cross-check, not a registered test.
### 1. Did it make money? Yes in both samples, small in the older one. Worst December in 22 years about -62bp (2005), 2024 flat.
### 2. Proven? No. My strict confirmation marks (at least 7 of 10 years, at least 4 of 5 pairs) were missed (6 of 10, 2 of 5); the strong result is post-hoc. The checker calls it a regime effect until it holds out of sample. **Verdict: IN TESTING, PAPER TRACKING only; not closed because it made money in found and confirmation samples; not live, not demo-built.** Size: +25bp pooled (22 Decembers) is about 29 pips on EURUSD; at the smallest IG stake that is pennies to a pound or two a pair, and five pairs would break the 5x exposure cap on this pot, so a single pair (AUDUSD or EURUSD) is the only form that fits.

## Paper ledger to run (one entry, 31 Dec 2026)
Entry: close of 24 Dec 2026 (5th observed day before 31 Dec). Exit: close of 31 Dec. Record the 5-pair basket and AUDUSD and EURUSD alone, using Alpha Vantage FX_DAILY after 2 Jan (data_daily FX stops at 6 Nov). Append the result below this doc.

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log. score_trades.csv 10 trades (new: 15 Dec 20:20 short +1.2 pts, 15 Dec 20:50 short +98.5 pts, slip +25.2 in our favour), net £1.27 at the file's sizes (computed from the file). Still under 20 demo trades; it is also live at minimum stake since 15 Dec (doc 377).

## Next
1. Paper-track the December USD fall on 24-31 Dec (above); if it repeats, build a one-pair demo entry for December 2027.
2. Open: Russell reconstitution (June), commodity-index roll, IPO lock-up expiry (forced insider supply; needs delisted prices), Bund/gilt auctions for the Treasury PRE leg.
