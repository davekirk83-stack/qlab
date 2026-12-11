# 372 — Volatility-targeting fund flows (new idea, 11 Dec 2026): CLOSED as registered, it lost money

Live pot for reference: runs/ig_live/book_eq.json pot.acc = 384.57 (day 2026-12-11, cash -0.71). Script: src/research/volcontrol_flow.py (rules and pass marks committed 046e39e before the run). Output: runs/research/volcontrol372_out.txt, event check runs/research/volcontrol372_event_buy.txt. Checker: runs/research/checker372/chk.py (written without sight of my script).

## Where it came from / why it should work
Volatility-target, vol-control and risk-parity funds hold equity exposure = target vol / trailing realised vol (Moreira & Muir 2017; Chen, Kelly et al. 2019). Every time trailing vol moves they must re-lever: vol up, sell; vol down, buy. The trade is mechanical, dated (next session) and price-insensitive, and its size can be computed from public prices. Prediction: next-night return above normal after big predicted buying, below normal after big predicted selling. Not in earlier docs (193 dealer gamma, 366 leveraged-ETF close, 342 VIX curve differ). Daily IG spread-bet books on cash indices; one night.
Rule: w = min(2, 10%/21-day realised vol), F = change in w; expanding-quantile top 20% = BUY (long), bottom 20% = SELL (short); close to next close; 1.5bp + 7% financing on longs; TRAIN 2000-12, TEST 2013-26-12-03.

## 1. Did it make money? No.
| SPX net bp per night | n | mean | t | worst |
|---|---|---|---|---|
| Unconditional long, TEST | 3501 | +0.35 | 0.19 | -1284 |
| BUY leg TRAIN | 599 | -7.34 | -1.76 | |
| BUY leg TEST | 735 | +1.51 | 0.54 | -363 |
| BUY TEST 2013-19 / 2020-26 | 400 / 335 | -0.82 / +4.29 | | |
| SELL leg (short) TRAIN / TEST | 584 / 744 | -8.46 / -2.56 | -1.93 / -0.57 | -890 |
- BUY leg: positive in TEST only because 2020-26 is positive (+4.3bp); 2013-19 and the whole of TRAIN lose. Beats the unconditional long by only +1.2bp. Years: 7 of 14 TEST years positive; 2022 -14.7bp, 2025 +19.1.
- SELL leg: loses in TRAIN, TEST and both TEST halves. Gross edge about zero (bottom flow quintile earns +0.3bp gross vs +3.6/+2.6/+11.4/+5.3 for the others, but not enough to short after cost); there is no clean dose pattern (quintile 3 is the best).
- Confirmation on 7 other markets, whole period: BUY beats unconditional on 4 of 7 (CAC +2.5, RUT +1.1, DAX/FTSE +0.2; NDX -1.1, DJI -0.7, N225 -5.0). Sensitivity: 63-day window BUY -2.65bp; 3-day hold BUY +3.2 vs unconditional +4.1 (no better than just holding).
## 2. Proven? Not applicable. Marks: M1 fails (BUY first half negative; SELL negative), M2 fails (+1.2bp < 2bp; TRAIN worse), M3 fails (4 of 7 < 5). M4 t 0.5.
**Checker (own code, simple returns): same picture.** SPX TEST BUY +1.80 vs unconditional +0.92 (diff +0.88), 2013-19 -0.61; SELL -3.31 on TEST, negative in both halves; confirmation diffs within a few bp, only CAC >= 2bp. Entering one day later flips the 2020-26 half to -0.63 and flips the sign on other markets: noise-like. No look-ahead found (quantiles use prior days only). Not checked: the 3 SPX gaps over 4 days against a holiday calendar.
## 3. Event/calendar check (BUY leg trades, whole history 2000-26, src/research/event_check_trades.py)
No event qualifies for a sit-out (CPI, FOMC, payrolls, any: none worse in both halves; CPI/payrolls trades are better). Months negative in both halves: Jan, Mar, Apr, Aug, Sep, Dec, descriptive only, this is a leg that lost money overall (-2.5bp a trade). Weekdays: Mon -9.8, Fri -9.9, Wed +7.1: descriptive only.
**Verdict: CLOSED as registered (lost money; checker agrees).** Nothing here to paper-track.

## Score book demo check (doc 312a): 0 'score engine error'; score_trades.csv unchanged at 7 trades, +£0.27 at 1p a point; 34 signal rows. Not 20+ trades.

## Next
Only one idea built today; the second slot was not used. Open: S&P deletions rebound (needs delisted data), Russell reconstitution, 52-week-high anchoring on S&P stocks for the share account, commodity-index roll window on crude/gas, US-only fade-into-close paper ledger (doc 366).
