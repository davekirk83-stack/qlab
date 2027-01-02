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

## Third run, 2 Jan 2027: as the source uses it (DK 1 Jan 23:59 "Test them all properly"; doc 557 rule)
Source read in full (Quantpedia 16 Dec 2026, S. Beluska). Its rule: signal when RSI(n) of VIXM crosses UP through X (yesterday below, today at or above);
long VIXM for ONE trading day; n = 2..7, X = 80/85/90/95; data Jan 2011-Sep 2026; no costs stated. Its claim: stand-alone returns positive but below SPY;
SPY held all the time PLUS VIXM on signal days beats SPY: higher return, Sharpe up by more than 0.2, smaller maximum drawdown; best X 80/85 with n 6/5.
Declared tests:
 T1 reproduce: stand-alone and SPY+VIXM (equal notional on signal days), all 24 cells, NO cost, two RSI formulas (Wilder smoothing; simple-average "Cutler"),
    entry at the signal close (close t -> close t+1). Report annual return, Sharpe, max drawdown against SPY alone, Jan 2011-Sep 2026.
 T2 honest: the same with 10bp round trip on VIXM; build 2011-2018 / judged 2019-2026; and entry one day late (close t+1 -> t+2) as a look-ahead check.
 T3 on what we hold: the same overlay beside QQQ (US Tech 100 proxy), and VIXY in place of VIXM (nearer IG's volatility bet).
 Attempt A: hold 2 and 3 days instead of 1. Attempt B: signal on ^VIX itself (spot) crossing, traded in VIXM/VIXY.
Pass for demo/paper: overlay improves BOTH return and max drawdown after costs in both periods for the source's preferred cells (80/n6, 85/n5) or for at least
half the cells. Made money after costs but short of that -> paper ledger. Lost money after all of it -> closed.
