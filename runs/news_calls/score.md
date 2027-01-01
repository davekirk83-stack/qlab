# News-call forward test: running score

Last scored: **Fri 1 Jan 2027** (first weekday of January; a market holiday, but the score runs on the calendar). Previous score: Tue 1 Dec 2026. Next due: Mon 1 Feb 2027.

## Verdict so far
**There are still too few trades to judge, and the calls have not changed a single scored trade.** "Followed my calls" and "ignored my calls" are identical, because every call since 26 Nov has been "trade" and the three pauses fell on days when the paused books did not trade. No lean has ever been made.

## Calls made (10 Nov 2026 – 1 Jan 2027)
- 39 call days, 234 calls in total (6 per day).
- 231 trade, 3 pause, 0 lean.
- The 3 pauses: 12 Nov USCL; 26 Nov IGNITION and SPIKE (Thanksgiving). None of those books had an entry on those days, so the pauses removed nothing.

## Trades matched to calls (entry date = call date, closed trades only)
| Book | Source | Trades | Ignored calls | Followed calls |
|---|---|---|---|---|
| IGNITION | runs/ig_live/trades.csv | 7 | −66.9 pts | −66.9 pts |
| SPIKE | runs/ig_live/spike_trades.csv | 6 | +£2.12 | +£2.12 |
| DIP (TPS/TPSS, RSI) | runs/ig_daily/trades.csv | 5 | +£0.41 | +£0.41 |
| CAL (TOM/SANTA/HALLO) | runs/ig_daily/trades.csv | 6 | +£6.30 | +£6.30 |
| USCL | runs/ig_daily/trades.csv | 0 | n/a | n/a |
| GOLDLDN | runs/ig_daily/trades_gold.csv | 0 | n/a | n/a |
| **Total** | | **24** | | **difference: 0** |

Detail:
- Ignition (pts): 12 Nov +10.7; 16 Nov −51.7; 17 Nov −45.9; 20 Nov +46.5, −65.7; 27 Nov +41.2, −2.0. No Ignition trades closed after 27 Nov.
- Spike (£): 19 Nov −13.73; 25 Nov +9.38; 9 Dec −4.14, +0.35; 10 Dec +5.80, +4.46.
- DIP (£): TPSS Wall Street 30 Nov +0.01, 1 Dec +0.01, 4 Dec +0.18; TPSS US 500 21 Dec +0.04, 24 Dec +0.17.
- CAL (£, all entered 30 Nov): TOM DAX +0.99, FTSE +1.63, Wall Street +0.19, gold +1.04; HALLO DAX +1.41, FTSE +1.04.

## Data notes
- `runs/ig_daily/trades_gold.csv` still does not exist: GOLDLDN has never filled (its log on 31 Dec: Asian range 3.03%, outside the 0.3–1.6% band, no trade).
- Open, not yet scored (score by entry date once closed): SANTA DAX/FTSE/US 500, TOM DAX/FTSE (31 Dec), TOM gold (31 Dec).
- Daily-book rows from books outside the six groups (CON 7 trades −£1.18, TT 5 trades −£2.39, IBS 3 trades +£1.16) are listed for completeness and not scored. range, wvb, coil, noise and score ledgers in runs/ig_live are outside the six groups too.
- Method: a paused book's entries are dropped, a leaned book's entries count ×1.5, trade calls count ×1. Each book is scored in its own ledger's units (Ignition in points, the rest in £).
- For the test to say anything, the calls need to differ from "trade" on days the books actually trade. At the present rate (3 non-trade calls in 234, none on a trading day) it will take many months; this is a finding in itself: the news rarely gives a concrete reason to override the rules.
