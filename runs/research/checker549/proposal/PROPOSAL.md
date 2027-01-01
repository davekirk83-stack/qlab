# Proposal 549 - dealer-gamma reading for the live dip books: SqueezeMetrics first, own recorder as fallback (small gain S8)
The rule (doc 260; docs 537, checkers 537/537b): on a day the S&P's dealer gamma is negative the index dip entry is skipped at the minimum stake.
It was tested on SqueezeMetrics' GEX series (negative on about 9% of days 2011-26). gex_negative() in src/ig_daily_books.py reads our own recorder
(runs/gex/gex_daily.csv, built from Yahoo's option chain) FIRST and SqueezeMetrics only when the own file is stale. Checker 537 flagged that the own recorder had read
negative on 17 of 26 days and had never been compared with SqueezeMetrics on the same dates.
Done today: src/gex_recorder.py now refreshes runs/gex/squeezemetrics_dix.csv on every run (it had been pulled once, ending 20 Nov); the file now runs to 31 Dec 2026.
Comparison on the 13 days where both exist (matched on the S&P close): own negative on 9, SqueezeMetrics on 4; same sign on 8; every disagreement is own-negative /
SqueezeMetrics-positive (24, 25, 27 Nov; 9 Dec; 30 Dec). The two are on different scales (own -133 to +30, SqueezeMetrics -2.2 to +8.5, in "billions").
SqueezeMetrics since 20 Nov: negative on 5 of 28 sessions. So the live book has been told "negative gamma" about twice as often as the tested rule would say.
Change: gex_negative() reads SqueezeMetrics first when its last row is no more than 5 days old; otherwise the own recorder exactly as now; otherwise False as now.
Patched copy: proposal/ig_daily_books_patched.py (one block added above the existing one; nothing removed).
Questions for the check: timing (which day's SqueezeMetrics reading is in the file when each job runs, against what doc 260's test assumed - no look-ahead, no extra lag);
the date parsing; behaviour if the file is missing, empty, stale or malformed; live and demo replay effect; whether the replay tools already use SqueezeMetrics by date
(runs/research/gamma537/replay537.py) so that live now matches what was tested.
