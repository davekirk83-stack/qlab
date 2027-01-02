# Proposal 557: noise momentum, demo-only EXIT WAIT (register 018, doc 556)
File: proposal/ig_noise_engine.py (replaces src/ig_noise_engine.py). Diff: proposal/patch.diff.
Intent: with IG_NOISE_EXIT_WAIT=15 on DEMO only: when step() decides EXIT (band/TWAP stop, no opposite signal) the position is NOT closed at once; on each
following 5-minute bar it is closed if that bar closed in the position's favour (close above the previous 5-minute close for a long), or when 15 minutes have
passed. Reversals (REV_BUY/REV_SELL), the cash close, the demo early close (IG_NOISE_CLOSE_EARLY) and stale_check are unchanged and take precedence.
A wait left over at the next decision minute or on another day is dropped and the engine decides afresh. Flag unset, or LIVE whatever the flag: identical to the current file.
Evidence: runs/research/nm_exit_wait/ (RULES.md, out.txt, results.csv; engine src/research/nm_exit_wait.py): live rule 12.76% a year, Sharpe 1.65, worst month -3.53%, max DD -8.36%;
15-minute wait 13.83%, 1.72, -3.67%, -8.55%; 2016-20 10.92 -> 10.89, 2021-26 14.33 -> 16.32; better in 7 of 11 years; t of the daily difference 2.1.
Planned workflow line (ig-demo.yml only): IG_NOISE_EXIT_WAIT: "15"
Questions for the checker: is bars5[name] already updated with the just-completed bar when on_bar5 runs (so iloc[-1] is the bar that just closed)? Does the
backtest rule (src/research/nm_exit_wait.py NMWait) match the engine patch bar for bar, including the first wait bar being the one AFTER the decision bar?
