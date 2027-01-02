# Noise momentum exit wait through the real engine - rules before the run, 2 Jan 2027 (register 018, doc 556)

Rule (Zarattini & Pagani 2026): when the band/TWAP stop triggers at a 30-minute check and there is no opposite signal at that check, do not close at once;
close at the first later 5-minute bar that closes in the position's favour (close above the previous close for a long), or after CAP minutes, whichever first.
A stop that comes with an opposite signal (a reversal) is handled as live. End of day as live. Entries unchanged. No re-entry on the stopped side at that check (as live).
Engine: src/research/nm_exit_fixes.py machinery (QQQ 1-minute 2016-Nov 2026 -> 5-minute bars, IG 0.87bp spread, 3% brake). B0 = live rule; W5 / W10 / W15 = cap 5 / 10 / 15 minutes.
Reported: annual, Sharpe, per-trade bp, worst month, max drawdown, halves 2016-20 / 2021-26, hold-out May 2024 on.
To demo if: annual and Sharpe above B0 over the whole period, 2021-26 above B0, 2016-20 not worse by more than 0.3 points a year, worst month and max drawdown
not worse by more than a tenth. (The trade-list estimate said +1.1% a year, all of it in 2021-26, so 2016-20 is expected flat.)
