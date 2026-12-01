# News-call forward test: running score

Last scored: **Tue 1 Dec 2026** (first weekday of December). The next score is due Fri 1 Jan 2027, which is a holiday, so it will run on the first weekday that runs.

## Verdict so far
**There are far too few trades to judge.** The calls have not changed a single scored trade yet. "Followed my calls" and "ignored my calls" are identical.

## Calls made (10 Nov – 1 Dec 2026)
- 16 call days, 96 calls in total (6 per day).
- 93 trade, 3 pause, 0 lean.
- The 3 pauses:
  - 12 Nov USCL
  - 26 Nov IGNITION (Thanksgiving)
  - 26 Nov SPIKE (Thanksgiving)
- No trades from any paused book had an entry on those days, so the pauses removed nothing.

## Trades matched to calls (entry date = call date)
| Book | Source | Trades | Ignored calls | Followed calls |
|---|---|---|---|---|
| IGNITION | runs/ig_live/trades.csv | 7 | −66.9 pts | −66.9 pts |
| SPIKE | runs/ig_live/spike_trades.csv | 2 | −£4.35 | −£4.35 |
| DIP / CAL / USCL | runs/ig_daily/trades.csv | 0 | n/a | n/a |
| GOLDLDN | runs/ig_daily/trades_gold.csv | 0 | n/a | n/a |
| **Total** | | **9** | | **difference: 0** |

Ignition trades: 12 Nov +10.7, 16 Nov −51.7, 17 Nov −45.9, 20 Nov +46.5 and −65.7, 27 Nov +41.2 and −2.0 (pts). The 9 Nov trade (+32.7) is excluded because it came before the first call.
Spike trades: 19 Nov −£13.73 and 25 Nov +£9.38.
Ignition's ledger records points only, with no £. It is scored in points.

## Data notes
- **The daily-book ledgers do not exist yet.** Neither runs/ig_daily/trades.csv nor trades_gold.csv has ever been written. `state.json` shows 7 open positions, all entered 30 Nov (TOM/HALLO/TPSS on DAX, FTSE, Wall Street and gold). None has closed yet, so DIP, CAL, USCL and GOLDLDN have no scored trades. Those positions will be scored by entry date once they close.
- `runs/ig_live/spike_trades.csv` is the spike ledger. range_trades.csv and wvb_trades.csv are outside the six book groups and are not scored.
- Method: a paused book's entries are dropped, a leaned book's entries are counted ×1.5, and trade calls are counted ×1. Each book is scored in the units of its own ledger.
