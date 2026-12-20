# 312a — AuclairsDad score book demo: daily check log
**4 Dec (session 09:17 UTC):** runs/ig_demo/last_run.log: 0 'score engine error'. Engine loaded 03:02 with 5,146 own bars. score_signals.csv has 1 row (3 Dec 19:25 bar, short, trigger 66.4, taken). score_trades.csv does not exist yet, so no trade has closed/been logged; no slippage evidence yet. Promotion needs 2 weeks and 20+ trades. Still on the job list.


**5 Dec (scheduled session, Saturday):** runs/ig_demo/last_run.log: 0 'score engine error'; last [score] line 4 Dec 20:12 UTC (5,338 bars). score_signals.csv: 9 rows (1 on 3 Dec, 8 on 4 Dec), all pre-fix and marked 'taken' though refused by the 5x check; score_trades.csv still absent, score_state.json flat. The exposure-cap fix landed after the last run, so Monday 7 Dec is the first day it can trade. Still on the job list.

**7 Dec (scheduled session, Monday 09:17 UTC):** 0 'score engine error' in runs/ig_demo/last_run.log; engine loaded 02:20 UTC (5,350 own bars). score_signals.csv still 10 lines, score_trades.csv absent. The cash-hours session had not run yet at check time, so no first trade. Still on the job list.

**9 Dec (scheduled session):** 0 'score engine error' in runs/ig_demo/last_run.log. score_trades.csv still 3 trades (all 7 Dec); score_signals.csv 22 lines. Still on the job list.

**20 Dec (scheduled session):** 0 'score engine error' in runs/ig_demo/last_run.log. score_trades.csv 25 trades, net +£1.23 (computed from the file); last close 18 Dec 20:55 UTC, nothing new over the weekend. score_signals.csv 80 rows. Still on the job list.
