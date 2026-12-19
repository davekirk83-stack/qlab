# 389 — Three ideas, 19 Dec 2026: low-volatility shares (IN TESTING, defensive only), peer earnings transfer (CLOSED), option-expiry pin (CLOSED)

Live account: runs/ig_live/book_eq.json pot.acc = £392.83 (day 2026-12-18; started £493.68). Scripts src/research/lowvol_389.py, peer_earnings_389.py, peer_earnings_389b.py, opex_pin_389.py (rules and pass marks committed before each run). Independent checker (own code, rules only, runs/research/checker389/) reproduced the headline numbers of all three. Data caveat: only 493 of 1,209 S&P membership tickers have a price file (data_stocks), so delisted names are missing and every share result is survivor-flattered (hits the universe and high-vol names more than low-vol).

## A. Low-volatility anomaly (published, not tested before; share account, monthly steps)
**Why:** buyers who cannot borrow overpay for volatile "lottery" shares, leaving dull ones cheap.
**1. Did it make money? Yes.** Lowest-vol quintile of S&P 500 members, 252-day vol, monthly, 20bp round trip on turnover:
| | Q1 net/yr | worst stretch | Universe /yr | worst | Q5 /yr |
|---|---|---|---|---|---|
| 2006-15 | +9.6% | -33% | +10.0% | -50% | +8.8% |
| 2016-26 | +10.8% | -21% | +15.6% | -25% | +23.1% |
| 2021-26 | +8.8% | -13% | +14.3% | -19% | +21.6% |
| 2008 | -19% | -21% | -37% | -40% | -55% |
| 2022 | +0.4% | -13% | +1.2% | -17% | +1.6% |
**2. Proven? No.** M1 money passes (positive in all four periods). M2 fails: Q1 trails the universe by 0.4%/yr in 2006-15 and 4.8%/yr in 2016-26 (t -1.7), beats it in 7 of 21 years; 126-day vol and beta sorts give the same picture. It only wins in 2008.
**Verdict: IN TESTING as a defensive sleeve (lower worst stretch, positive return), not as an alpha book.** Not worth a live slot while a tech-led bull runs; paper-track.

## B. Peer earnings transfer (original; share account, 5 and 20 days)
**Where it came from:** when one firm reports a big surprise its neighbours' numbers are partly told, and few people trade the neighbours. Leader = first volume-spike (>=3x) day with market-adjusted move >=4%; 5 peers by prior-year correlation; peers that have not just reported.
- Drift after the leader's day, H=5: peers net -0.20% (2006-15) and -0.16% (2016-26) per trade after 20bp, date-clustered t -2.9; gross about +0.04%. Far-control stocks the same (-0.14%). H=20: ~0. Positive in 2 of 21 years. **Lost money: CLOSED.**
- Refinement (trade the peer's own report day, entry the close before): looked like +0.37% / +0.07% net, but the split shows an artifact: peers fall about 1.2% on their own volume-spike days whichever way the leader moved (leader up -1.16%, leader down -1.19%, TEST). Picking days by volume selects down days; the leader's direction carries nothing. The checker also notes the spike-day choice is not knowable in real time. **CLOSED (error/artifact).**

## C. Option-expiry pin (original angle on doc 193: where does price settle?)
**Why:** dealers hedging big open interest at round strikes should pull price to the strike. Rule: from the close before monthly expiry, trade toward the nearest 50-point (SPX) / 250-point (NDX) strike, exit expiry close, 3bp cost.
- SPX 2000-12: -29bp per trade (156 trades, hit 39%, t -3.1); 2013-26: +2bp (t 0.3). NDX 2000-12 -35bp, 2013-26 -4bp. G=25/100 and distance filters: no consistent sign. Placebo days ~0. **Lost money / no pull: CLOSED.**

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log; runs/ig_demo/score_trades.csv 25 trades (computed from the file); net +£1.23 over all 25 (computed from the file); 3 closed 18 Dec: +£1.07, -£0.87, -£0.42. Still on the job list.

## Next
1. Paper-track low-vol Q1 list monthly; revisit if the market turns (it helped only in 2008).
2. Fresh sources not tried: funding-timestamp timing on perpetual swaps (data_hl is 1h only for Aug-Dec 2026, thin), intra-day pin test needs option OI data (none held).
3. Still open from 388: commodity roll (needs curve), Russell reconstitution, IPO lock-up expiry.
