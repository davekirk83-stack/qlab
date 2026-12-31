# Proposal 537b - two changes to the live daily runner, from checker 537 (31 Dec 2026)
Patch: gamma_filter_and_wording.patch against src/ig_daily_books.py. Nothing else changes.
1. gex_negative(): the junk filter on our own recorder's S&P readings goes from |reading| >= 0.01bn to >= 1.0bn. Of 48 S&P rows in
   runs/gex/gex_daily.csv, 14 are under 1bn in size (0.000 to 0.145), one between 1 and 3, the rest 5 to 133. The near-zero rows are failed
   pre-open pulls; when the latest one is slightly negative the 14:35 US-open job reads "negative gamma" and skips that day's index dip entries
   (23, 24, 28 Dec: -0.021, -0.029, -0.020 between readings of +16 to +30bn).
2. open_pos(): when the entry is skipped because gamma is negative, the log says so, instead of "IG minimum ... is more than 2% risk".
   Behaviour unchanged: the skip itself stays (checker 537: no alternative beats it).
Not changed: the skip on genuinely negative gamma; sizes; caps; any other book.
