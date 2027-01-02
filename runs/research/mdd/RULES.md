# Connors & Alvarez "Multiple Days Down" (Short-Term Trading Strategies That Work, 2009) - rules before the run, 2 Jan 2027

Rule as published (the book; re-tested on ES/NQ by Alpha Algo Trading Research, 22 Jun 2026: 206 / 188 trades since 1997 / 1999, 75% won, profit factor 2.6 / 3.3,
in the market 9% of the time; their exact code is behind a paywall, so the book's rule is used):
 - close above the 200-day simple average;  - close below the 5-day simple average;  - the close was lower than the day before on at least 4 of the last 5 days;
 -> buy at the close. Exit at the first close above the 5-day average.
Data: data_daily SPX, NDX (source settings), then DJI, RUT, DAX, FTSE, N225. Cost as the CON book: 1bp spread round trip + 1.9bp a night financing.
T1 source settings SPX and NDX, 2000-2026: trades, win rate, mean a trade, profit factor; 2000-2008 (before publication) v 2009-2026 (after); 2019-26.
T2 beside what we run: daily-return correlation with the CON book (src/research/connors_stack.py) and with IBS on NDX; share of MDD days on which CON is flat;
   MDD trades split by "CON already in" v "CON flat" (is it a new trade or the same one).
Attempt A: without the 200-day filter and with 3 of the last 4 days. Attempt B: exit variants (close above yesterday's high; fixed 5 days).
Pass for demo: positive after costs 2009-2026 AND 2019-2026 on both US indexes, and at least a third of its profit on days CON is flat (else it is the same trade).

## MDD as a sixth vote inside CON (2 Jan, stage 5) - declared before the run
CON in its tradeable form (doc 337) holds ONE position while any of five sleeves is in a trade. Test: the same with MDD as a sixth sleeve (book's rule; and the
no-200-day version on US Tech 100). Research replay on daily closes 2000-2026 (not the runner: no IG stop, unit position), 1bp spread a round trip + 1.9bp a night.
Reported for US 500 and US Tech 100: days held, annual return of the unit position, Sharpe, worst year, max fall; 2009-26 and 2019-26 separately.
A gain if annual and Sharpe rise and max fall is not deeper in 2009-26 and 2019-26 on both indexes. Then the runner replay and an independent check before demo.
