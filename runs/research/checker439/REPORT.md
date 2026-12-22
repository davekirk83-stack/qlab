# Checker 439/441 - war oil long, trailed stop, outbreak short (22 Dec 2026)

Own code: `check.py` (full output `out.txt`). No imports from war_oil / war_bonds / outbreak_markets. No costs included anywhere.

## 1. Reproduction - all three reproduce exactly
- A: day +4.75% (9/12); next day +0.70; 5d +3.47 (median +3.72, 7/12); 20d +1.93 (median -3.29); 60d -6.63 (3/12). 1991 -30.3% on day; 2003 -8.6% next day.
- B: fixed +3.51 (7/12, worst -5.0); trailed +3.93 (8/12, worst -4.0, best +18.0). Only matches if the fill is AT the stop level on a daily close; filled at the actual close the trailed stop gives +3.06, worse than no stop (+3.47).
- C: S&P -30.6%, Brent -58.1%; five WHO dates all S&P up at 20d; short 2020-02-24 +58.2%, worst other -3.9%.

## 2. The 2026 date and the calendar
- Largest rise = Thu 12 Mar 2026 (+12.5%). First day above +4% = Mon 2 Mar 2026 (+8.3%). Brent was already +44% above 27 Feb by 12 Mar.
- 5 days from close (spot): 12 as claimed +3.47 | without 2026 +3.02 (6/11) | 2026 = 2 Mar +4.61. Without the best event (1990): +2.29 / +1.68 / +3.02.
- B without 2026: fixed +3.06, trailed +3.31. With 2 Mar: +4.65 / +4.88.
- So the 2026 choice did not flatter it; the first-move date is better.
- Calendar: 11 of 12 are real FRED days. 2011-02-21 is missing (US holiday); the row is 22 Feb and its "+4.5% on the day" spans Fri 18 to Tue 22. No other gap.
- t-statistic of the 5-day figure on 12 events: 1.7. 1990 alone is +16.4.

## 3. Tradeable prices (10 events from 2011; USO 11)
5 days from event close: spot (same 10) +2.72 | front future +2.04 (6/10; without best +0.99) | BNO +2.41 (without best +0.93) | USO +0.41 (5/11).
Without 2026: future +1.36, BNO +2.01, USO +0.54; without best as well: +0.09, +0.30, -0.78.
Entering at the NEXT close: future +2.49, BNO +3.02, USO +0.84 - no worse; next-day move is flat (-0.05).
20 days on the future -3.2% (2/10 up); 60 days -9.4%.
BNO on the event day: most of the move is the opening gap (e.g. 2019 +10.1 of +12.9; 2022 +7.1 then -5.0 intraday).

## 4. Widened list (25 events)
The 13 added events: 5d -3.15% (median +0.90; 9/11 alone -26.7), 60d -4.78.
All 25, spot: day +2.84; 5d +0.03 (median +1.03, 15/25); 60d -5.67 (7/25). Without 9/11: 5d +1.14. Front future (21): 5d +1.14, 60d -5.4.
Baseline, any 5 days of Brent since 1990: +0.26%, 53% up. The conclusion changes: the 5-day edge is mostly a product of which events were listed. The 60-day fade holds on both lists.

## 5. Stops with intraday lows (front future, 10 events)
| days | no stop | fixed 5% | trailed 4% | trailed on closes |
|---|---|---|---|---|
| 3 | +1.08 | +1.21 | +0.66 | +1.46 |
| 5 | +2.04 | +2.05 | +2.41 | +2.82 |
| 10 | +0.39 | +1.52 | +3.46 | +4.03 |
Win rate 6/10 in every cell (5/10 trailed, 3 days). Trailed worst -4.0 v -5.0. Without 2026, 5 days: fixed +1.37, trailed +1.77. With 2 Mar as the 2026 date the trail is worse: +3.04 v +3.97 (stopped out of a +27% week). 10-day trailed figure is one trade (2022, +24).

## 6. Outbreak short with intraday highs (front future; 2003 predates the data)
2009-04-27 -4.0 | 2014-08-08 +4.6 | 2016-02-01 +1.9 | 2022-07-25 -3.3 | 2020-01-23 +9.5 | **2020-02-24 +6.7** | 2021-11-26 -4.0. Average +1.6.
The 2020-02-24 short is stopped on 2 Mar 2020 (high 52.78 v stop 52.54), a week BEFORE the 9 March gap (future -13% at the open, -24% on the day; spot -22.5%). The +58.2% exists only on spot daily closes; on futures closes it is +36.5%. Fixed 5% stop, no trail: +52.0. 8% trail: +34.1, but the other six then average -0.8.
The 2003 spot short (+22%) is the Iraq invasion, not SARS.

## Verdicts
- **A war long, 5 days: WEAKER.** Reproduces; honest size about +1 to +2% on tradeable prices, about +1% without the best event, about 0 to +1% on the wider list. Not distinguishable from chance. Solid part: no need to rush (next close is as good) and it fades by 60 days.
- **B trailed stop: WEAKER.** Advantage over fixed is about +0.4% at 5 days, negative at 3 days, and it cuts the biggest winner. Its real benefit is a 1-point smaller worst loss.
- **C outbreak short: FAILS as specified.** The 4% trail takes +6.7%, not +58%, from the one event that matters; the other six net about zero. One event; the edge is the fixed stop holding, not the trail.
