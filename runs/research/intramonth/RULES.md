# Intramonth momentum cycle - rules before the run, 2 Jan 2027

Sources read in full: Quantpedia, "Sectoral Intramonth Momentum Cycle" (C. Dujava, 17 Aug 2026); Nathan, Suominen, Tasa (2026) via Alpha Architect's summary.
Sector rule (source settings): nine sector SPDRs (XLB XLE XLF XLI XLK XLP XLU XLV XLY). At each month's last close rank by trailing 252-day total return;
top 3 = winners, bottom 3 = losers. Strat2 = long winners, short losers, equal weight. Strat1 = long winners, short SPY.
 Leg 1: hold over day D+1 (last close of the month to the first close of the new month).
 Leg 2: REVERSED over days D+2 and D+3.
 Leg 3: hold from the close of D-10 to the close of D-5, using the ranking from the previous month-end.
 Composite = all three. Source figures Dec 1998-Jun 2026, no costs: Strat2 legs 2.83% / 3.26% / 1.35% a year, composite 5.99% a year, Sharpe 0.55, max DD -21.7%.
T1 reproduce at source settings, no cost, on Yahoo adjusted closes. T2 honest: 5bp a side per change of position on each leg (ETF), and 2019-2026 / since
publication (Sep 2026-) reported separately; halves 1999-2012 / 2013-2026.
Attempt A (what we hold on IG): the same three legs with INDEXES in place of sectors: SPX NDX DJI RUT DAX FTSE N225 (+ CAC STOXX50 AEX SMI IBEX ASX HSI where
data_daily has them), top 3 v bottom 3 by 252-day return, with IG index spreads charged (1-2bp a side on majors, 4bp on minors as an assumption to be stated).
Attempt B: loser-only side (the paper says the effect is losers falling in the six days ending four days before month-end): short the bottom-3 v long the
basket average over D-10..D-5 (source leg) and over the paper's own window D-9..D-4.
Pass for paper/demo: positive after costs in both halves. Then state the account size IG needs (sector bets are not at 1p; indexes are).
