# Volatility timing with a short RSI (Quantpedia 16 Dec 2026 lead) - rules fixed before the run, 1 Jan 2027

Idea as noted from the source: hold mid-term volatility long for ONE day when a short RSI (2-7 days) of VIXM crosses UP through a threshold. Exact published
settings are not in hand, so the grid below is declared in full and every cell is reported (12 cells x 2 instruments); no cell is picked after the fact.

Data: Yahoo daily adjusted closes, data_hist/VIXM_yahoo.csv (mid-term VIX futures ETF, 2011-) and VIXY_yahoo.csv (short-term, the nearer proxy for IG's
"Volatility Index" bet, which is the front VIX future). Signal at the close of day t: RSI(n) (Wilder) of the instrument's close crosses up through X
(RSI[t-1] < X <= RSI[t]). Trade: long close t -> close t+1. n in {2,3,5,7}; X in {30,50,70}.
Cost: 10bp round trip on the ETF as a placeholder; the IG spread from the demo lookup is applied afterwards as a second line.
Build: to 2018-12-31. Judged: 2019-01-01 to 2026-12-31. Pass: mean net > 0 with t >= 2 in BOTH periods for the same cell, and at least 6 of the 12 cells positive
in the judged period (so it is not one lucky cell). Also reported: always-long one-day return (the decay to beat), the share of trade days on which
US Tech 100 fell, and the correlation of its daily result with a US Tech 100 long (the "falling-day earner" question).
Made money but missed the marks -> paper ledger. Lost money -> closed. Saved in improvements/ either way.

## Addendum before the second run (1 Jan 2027, 22:00): the source's own settings
First run used my grid (30/50/70) and lost money in 23 of 24 cells. The source (Quantpedia 16 Dec 2026) states thresholds 80, 85, 90, 95 and RSI 2-7 days on VIXM.
Second run, declared in full: n in {2,3,4,5,6,7}; X in {80,85,90,95}; two readings of the trigger: (A) RSI at the close >= X, (B) cross up through X.
Long close t -> close t+1, 10bp cost. Same build / judged split and the same pass marks (t >= 2 in both periods for a cell; at least half the cells positive in the judged period).
