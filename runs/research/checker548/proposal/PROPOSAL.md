# Proposal 548 - European open job of the daily books: deal at 08:02 London instead of 08:05 (small gain S4)
DK 1 Jan 2027: "Every small improvement / loss reduction gets us closer to profit".
Evidence (proposal/eu_minute.py = src/research/map_dip_entry_minute.py with a minute grid; output eu_minute_out.txt; Dukascopy 1-minute mids, Germany 40 and FTSE,
2020-Nov 2026; signal days of the RSI4 / RSI4L dip books: 127 buy days, 127 sell days): price against the 08:05 dealing price, round trip gain in bp -
  07:30 +8.0 | 07:55 +8.2 | 07:59 +7.9 | 08:00 +4.8 | 08:01 +4.2 | 08:02 +5.0 (2020-22 +5.5 / 2023-26 +4.7; buy leg -2.8bp t -3.3, sell leg +2.3bp t 2.7) |
  08:03 +4.1 | 08:04 +3.0 | 08:05 0 | 08:06 +0.3 | 08:10 +1.5 | 08:15 -0.1.   By market at 08:02: DAX +4.7, FTSE +4.1.
The bounce after a dip starts at the open, so every minute of waiting costs. Before 08:00 FTSE cash is shut (IG's out-of-hours spread is wider), so the proposal is
the first minute safely inside cash hours: 08:02. Worth about GBP 4 a year on the present pot at minimum stakes; it scales with the stake.
Change: the target time of the eu_open job, 08:05 -> 08:02, in .github/workflows/ig-daily-live.yml (LIVE), .github/workflows/ig-daily.yml (demo) and src/session_clock.sh.
Nothing else: no book rule, size, stop or config changes. Patched copies are in this folder.
