# Noise momentum with a same-day option in place of the index position - rules before the run, 2 Jan 2027

Source idea: Concretum, "Intraday Trend Following With 0DTE Options" (25 Sep 2026). Its rules and option structure are behind a paywall (searched again 2 Jan);
this is MY construction on our own live rule's trades, and it is an APPROXIMATION: option prices come from Black-Scholes, not from recorded quotes.
Trades: runs/research/nm_exit_fixes_base_trades.csv (live rule, QQQ 2016-Nov 2026, 2,372 trades, spread already charged on the index version).
Option model: at entry buy an at-the-money call (long signal) or put (short signal) expiring at that day's cash close. Black-Scholes, zero rates,
sigma = previous day's VIX close x 1.25 / 100 (US Tech 100 runs about a quarter more volatile than US 500), time = minutes to the close / (252 x 390).
Value at exit by Black-Scholes at the exit minute, or intrinsic value at the close.
Versions: O1 same exits as the index trade (stop and reversal included); O2 hold every option to the close (the premium is the stop).
Size: N options per unit of index notional, N = 1 (half the starting exposure) and N = 2 (same starting exposure as the index trade).
Cost: IG's quoted spread on its US 500 daily option was 0.8 index points at the money (4 logged quotes, runs/ig_options/quotes.csv) = 1.1bp of the index
per round trip; charged as 1.1bp x N, and again at 2.2bp and 4.4bp as sensitivity (US Tech 100 option spreads are not logged yet).
Attempt 2: a debit spread: buy at the money, sell the strike one expected move away (S x sigma x sqrt(time)), same exits as O2.
Compared with the index trade on the same trades: mean a trade (bp of notional), a year, worst day, worst month, halves 2016-20 / 2021-26.
Sensitivity to the volatility guess: sigma x 0.8 and x 1.2 (if the answer flips with the guess, the test cannot decide and only real quotes can).
To paper (an options quote log first, not orders) if: beats the index trade on a year AND worst month at N = 2 across all three volatility guesses.
