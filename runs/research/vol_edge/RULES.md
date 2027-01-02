# The Volatility Edge (Zarattini, Aziz, Mele 2025; 5th, Quantpedia Awards 2026) - rules before the run, 2 Jan 2027

Source rules, read in full (Concretum's own automation article, 11 Jun 2026, and an independent replication, market-graphs.com "Validated", claimed Sharpe 1.00 measured 1.03):
- eRV = st.dev of the last 10 daily SPY returns x sqrt(252) x 100.  eVRP = VIX - eRV.  Term structure: contango if VIX < VIX3M.
- eVRP > 0 and contango      -> SHORT volatility, size VIX/100 of equity
- eVRP <= 0 and contango     -> SHORT volatility, half size
- eVRP <= 0 and backwardation-> LONG volatility, size VIX/100
- eVRP > 0 and backwardation -> cash
- Signal near the close, dealt at the close; rebalance only when the weight is more than 2 points from target; 5bp a trade.
- Their result Jan 2008-May 2025: 16.3% a year, Sharpe 1.00, max drawdown -31%; short 90% of days. Replication: 2024 +2%, 2025 +6% (partial).
Our data: Yahoo daily ^VIX, ^VIX3M, SPY, VIXY (data_hist). Long vol = VIXY's daily return; short vol = minus VIXY's daily return (a daily-reset -1x product).
Signal at close t from closes t, held over day t+1 (the paper uses 3:45pm and the same close; ours is stricter by minutes, not a day... declared: also run with
the signal lagged a full extra day as the harsh check).
T1 reproduce at source settings 2011-May 2025. T2 honest: to Dec 2026, 5bp and 20bp, lag check, halves 2011-18 / 2019-26.
T3 TRUE out-of-sample: Jun 2025 (publication) to Dec 2026 on its own.
T4 what we can trade: IG's Volatility Index bet is the front VIX future, so VIXY is the right proxy; report per GBP 395: pounds a year and worst fall.
Attempt A: fixed size (the replication says dynamic sizing does not beat fixed risk-adjusted). Attempt B: as an addition beside the live daily book's equity
exposure (SPY proxy): correlation and combined drawdown.
Pass for demo/paper: positive after 20bp in both halves AND positive in the true out-of-sample stretch. Made money but short of that -> paper. Lost -> closed.
