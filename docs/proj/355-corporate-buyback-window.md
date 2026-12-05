# 355 — Corporate buyback window (5 Dec 2026): CLOSED

**Where the idea came from:** US companies are the largest net buyer of their own shares and may not buy near results, so buyback bids go quiet for roughly two weeks before quarter-end until results are out. Idea: indices drift up more in the open window (10 Feb-14 Mar, 10 May-14 Jun, 10 Aug-14 Sep, 10 Nov-14 Dec) than in blackout. Spread-bet or tracker, ~4 holds a year.
**Rules:** src/research/buyback_window.py, committed before the run. Daily NDX (primary), SPX, RUT, 2000-2026; long inside window, 6.5% funding per night, 1bp entry; train 2000-12, test 2013-Nov 2026; control = 342 shifted calendars.

## 1. Did it make money?
| Index, TEST 2013-26 | open-window mean | blackout mean | sleeve net per year | 2013-19 / 2020-26 |
|---|---|---|---|---|
| NDX | +5.1bp/day | +9.0 | **+2.4%** | +5.3% / **-0.6%** |
| SPX | +2.2 | +7.1 | -0.4% | +2.2% / -3.0% |
| RUT | +2.4 | +5.5 | -0.2% | +5.3% / -5.7% |
NDX worst window-year -20.7% (2022: -21%). Train 2000-12 NDX: -1.3%/yr, worst year -45%.
## 2. Proven? No: the test spread (open minus blackout) is negative on all three indices and ranks at the 26th/25th/33rd percentile of shifted calendars. The NDX sleeve's positive total is the index's own drift (it was in the market ~38% of days and the blackout days earned more).
**Verdict: CLOSED (M1 fails the second test half; M2 fails). Event check not run.** Independent checker reproduced all figures (own code; same percentiles).

## Next (both docs, for the next session)
- Ideas not yet tried: S&P 500 additions (effective-date forced buying; membership file has the dates, announcement dates needed); weekly EIA oil-inventory drift; VIX-expiry-Wednesday settlement; quarter-end window dressing in the worst-performing stocks (share account).
- Pelosi paper ledger (doc 335 Next) exists (src/research/pelosi_ledger.py); feed not re-pulled today (last pull 4 Dec).
