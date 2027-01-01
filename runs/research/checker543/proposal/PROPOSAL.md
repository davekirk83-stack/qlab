# Proposal 543 - Score engine: do not log a refused entry as "taken"
Fault (docs 540, 542): in src/ig_score_engine.py step() writes the signal row ("taken") BEFORE open() runs; open() can refuse (5x exposure cap) or fail
(cannot read positions, order rejected, order unconfirmed) and the row still says "taken". On demo 30-31 Dec 2026, 23 signals were refused by the cap
(the demo account held the funding-probe currency legs) and all are logged "taken".
The engine file is shared by the LIVE runner (ig-live.yml, IG_SCORE=1) and the demo runner.
Change: proposal/score_signal_marking.patch (patched copy: proposal/ig_score_engine_patched.py). open() returns a reason string when no position is opened and
None when one is; step() logs the row after the attempt with that reason. No change to when, whether, at what size or at what levels an order is sent.
Data correction: runs/ig_demo/score_signals.csv - the 23 rows of 30 and 31 Dec marked "taken" become "skipped: 5x exposure cap"
(proposal/score_signals_demo_remarked.csv). Evidence they were all refused: runs/ig_demo/score_trades.csv has no trade after 29 Dec; git history of runs/ig_demo/last_run.log.
