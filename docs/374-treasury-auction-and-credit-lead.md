# 374 — Two new ideas, 14 Dec 2026: Treasury auction concession (PRE leg PASSED the checker, paper/demo candidate; POST leg CLOSED) and credit-leads-equity (CLOSED as registered)

Live pot: runs/ig_live/book_eq.json pot.acc = £385.33 (day 2026-12-11, cash -£0.71). Scripts src/research/treasury_auction.py and credit_lead.py; rules and pass marks committed before each run. Outputs runs/research/auction374_out.txt, credit374_out.txt. Checkers (own code, rules only): runs/research/checker374a/chk.py, checker374b/chk.py. New data: data_macro/treasury_auctions.csv (TreasuryDirect API, via src/research/fetch_auctions.py), FRED BAA10Y, DGS2, DGS30, T10Y2Y.

## A. Treasury auction concession (original; IG 10-year T-note spread bet, daily book, 12 trades a year of 3 days)
**Who is forced:** the Treasury sells 10-year and 30-year paper on a public calendar; primary dealers must bid, then warehouse and hedge it (selling similar bonds ahead) until real-money buyers take it. Prediction: bonds are pushed down into the auction and recover after (Lou-Yan-Zhang 2013). Rule: SHORT the bond from close A-4 to close A-1 (PRE); LONG from close A to close A+3 (POST). 1.5bp cost (assumed). 10Y family = '10-Year' and '9-Year ...' reopenings, 358 auctions since 1980.
### 1. Did it make money?
PRE (short into the auction): **yes**.
| net bp per trade | n | net | hit | t | worst |
|---|---|---|---|---|---|
| TRAIN 1990-2009 | 114 | +11.0 | 52% | 1.41 | -183 |
| TEST 2010-26 | 205 | +16.1 | 60% | 2.89 | -243 |
| TEST 2010-17 / 2018-26 | 96 / 109 | +7.1 / +24.1 | | 0.85 / 3.26 | |
Positive in 15 of 17 test years (losers 2011 -24, 2014 -12). Placebo (same leg shifted +10 / -10 days): -10.6 / -14.1bp, so it is not a generic 3-day drift. Real instruments: TNOTE futures TEST +6.2bp (n 202, t 1.50; 2010-17 -4.6, 2018-26 +16.0); IEF 2016-26 +16.0bp (excess +18.9, t 3.4); 30-year family on DGS30 +32.5bp (t 2.73). Sensitivity: A-6 to A-1 +18.3, A-2 to A-1 +5.9 (all positive). In pounds: +16bp of price is about 0.17 of a point on a 107 note, so about £0.17 a trade per £1 a point, about £2 a year per £1 a point. Pennies at minimum stake: a research and overlay idea, not an earner on this pot.
POST (long after the auction): **no**. TEST +0.7bp (2010-17 +6.8, 2018-26 -4.7), TNOTE +0.7, IEF -4.2. **CLOSED for that leg.**
### 2. Proven beyond luck or tilt?
Registered marks M1 money, M2 specific (excess over baseline positive in TRAIN, TEST and both halves, above both placebos) and M3 confirm (TNOTE, IEF, 30Y all positive) all pass for PRE. (First run printed M2 False because of a key typo in my mark code, 'plac+10' vs 'plac10'; fixed, numbers unchanged.) M4 t 2.89 on the proxy. **Checker reproduced n 205, +16.1bp, t 2.89, placebos, IEF and 30Y from its own code.** Caveats it found: (a) 2019-06-21 is a TIPS-type reopening that crept into the date file (dropping it: n 204, +16.6bp, no change); (b) gain sits in days A-2 and A-1 (+6.6, +5.9bp); the A-4 entry day adds nothing, exiting one day early halves the result (+8.7bp); (c) top 5 trades removed: +11.7bp (t 2.19); top 10: +8.0 (t 1.54); (d) unstable: 2010-17 weak and absent on futures, strong since 2018; (e) 158 of 205 windows contain first-Friday payrolls (with +16.8, without +13.9, no real difference), so part may be a payrolls-week bond drift. My post-hoc extras (labelled): the same short on 2Y/5Y/7Y auction dates does not work (-3.6 / -12.7 / -1.6bp), on 3Y dates +12.0, so it is the mid-month refunding-week supply, not supply in general.
### 3. Event/calendar check (trades_pre.csv)
No sit-out qualifies: CPI never falls inside the window, FOMC 4 trades, payrolls trades are better (+20.7 vs +11.2). Any-event is flagged worse in both halves yet better overall; sitting out cuts the total from +3305 to +1186bp, so none proposed. Month: August negative in both halves (descriptive only); October and February strongest.
**Verdict: PASSED the checker as registered; made money; proof beyond luck is moderate (t 2.9 proxy, 1.5 on futures). Real-instrument size about +6bp full sample. Goes to PAPER TRACKING (log each 10-year auction, short from A-4 close to A-1 close on the T-note) and demo when a daily-book pattern is built; not live (promotion rule: 2 weeks, 20+ trades).** Next auctions: refunding-month 10Y and 30Y in January (dates in the TreasuryDirect announcement calendar).

## B. Credit leads equity (original; Baa-minus-10y spread, FRED BAA10Y 1986-2026; S&P 500 spread bet)
**Why:** credit desks and bond funds reprice default risk first; stocks catch up if they have not already moved. SHORT when the spread widens 1.5 sd in 10 days while the S&P is within 3% of its 50-day high; LONG when it tightens 1.5 sd while the S&P is 5%+ below its high; 10-day hold, 3bp cost (assumed). (The ICE high-yield series on FRED starts 2023: too short.)
### 1. Did it make money? No.
| net bp | TRAIN 1986-2005 | TEST 2006-26 | 2006-15 / 2016-26 |
|---|---|---|---|
| SHORT-WIDEN (n 40 / 24) | -81.3 | -6.1 | +58.7 / -96.8 |
| LONG-TIGHTEN (n 17 / 6) | +42.9 | -283.3 | -563 / -143 |
Other indices on the same signals: SHORT negative on NDX, DAX, N225 (FTSE +57); LONG negative everywhere. Plain credit signal without the price filter: short -29bp, long +17bp (n 77 / 62). Sample is tiny (270 signal days cluster into 87 trades).
### 2. Proven? Moot. **Checker reproduced every n and all nets within 4bp (TEST short -1.7 vs my -6.1).** It found one more day of delay kills the short's excess (-44bp) and flips TRAIN long to +159bp: no stable timing. **Verdict: CLOSED as registered (money fails on TRAIN and TEST for the short, on TEST for the long). Event check not run (nothing makes money).**

## Score book demo check (doc 312a)
0 'score engine error' in runs/ig_demo/last_run.log; runs/ig_demo/score_trades.csv 8 trades (last 11 Dec, +£0.05 at 1p a point); not 20+ trades. Still on the job list.

## Next
1. Auction PRE leg: build the paper ledger (src/ig_daily_books.py pattern) from the January refunding 10Y; also test on Bund/gilt auctions (unseen markets) and re-check the 2010-17 weakness on futures with a better roll calendar; test whether it is a payrolls-week effect (same window in non-auction months).
2. Open and untried: commodity-index roll on crude/gas, Russell reconstitution, S&P deletions rebound (needs delisted data), 52-week-high anchoring for the share account.
