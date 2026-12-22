# Checker 424 - independent rebuild of the weekly levels test

Own code: rebuild.py (rules from the docstring only), diag.py. Outputs: table_*_events.csv, table_*_weekly.csv, events_*.csv.gz. Runtime 10s. Uncosted.

## 1. Crypto LOSS against trend, 4 weeks
- Reproduces: n 49, t 3.21, 5/6 years (original 49 / 3.22 / 5/6). Edge: +5.36% mean of years, +7.86% pooled (original +4.46%; baseline definition differs).
- 49 events = 36 distinct weeks = 13 separate episodes (gap over 4 weeks). 22 of the 49 are in 2023; four of the six years have 3-4 events each.
- One per week: edge +4.69%, t 4.94, 6/6 years, 2024-26 +5.72%. So it survives the coin-clustering check on paper.
- But: after-event return is -1.83% (t -0.61 v zero; 13 episodes: -6.0%, t -1.88). The "edge" is mostly the +6-7% average 4-week crypto drift not arriving, not a fall. Against uptrend weeks only (the fair baseline) t is 1.43, 4/6 years.
- 1 week and 2 weeks are wrong-signed (yearly edge -0.88% and -1.14%, 2/6 years at 2 weeks). One horizon of three, in one cell of ~100 tested, t on 5 degrees of freedom. Not a pass.

## 2. Crypto BREAK with trend on volume, 2 weeks
- Mine: n 96 (56 weeks, 26 episodes), after +9.43% v +2.85%, yearly edge +3.18%, t 0.92, 4/7 years. 2025 -7.5%, 2026 -2.6%. One per week: t 0.88.
- Counts differ from the original (76, 2/6) but the verdict is the same: 2021/2023/2024 bull-year effect, fails.

## 3. Indices RECLAIM, 2 weeks
- All: n 1516, +0.37% v +0.23%, yearly edge +0.18%, t 1.36, 18/27 years, hit 60% (original 1471, +0.52 v +0.26, t 1.98, 17/26, 61%). Weaker than the original.
- 1516 events sit in 568 distinct weeks (154 episodes); up to 15 indices fire in the same week.
- One per week: edge -0.02%, t -0.21, 15/27. Gone. Versus the same-week average of all 16 indices: -0.13%, t -1.59.
- Against trend: events +0.30%, t 0.96, 20/27; one per week +0.01%, t 0.05, 13/27. Gone.
- The 60% hit rate is mostly index up-drift: all weeks are up 56.6% of the time at 2 weeks.

## 4. Look-ahead
None found in the rules as written. Swings used only when the 3rd following week has closed. Entry is after every index's Friday close (Monday close, 3 days later in 90% of cases; crypto Monday 00:00 UTC close, 1 day), so no time-zone leak; it simply gives up the first day. The yearly baseline uses the full year, which is a benchmark choice, not a tradable leak. Real weaknesses are overlapping 4-week returns and same-week clustering, not look-ahead.

## 5. Pooled edge positive, t negative (indices LOSS all 2wk)
Real, not a bug. Mine: pooled -0.12%, yearly -0.51%, t -3.17, 6/27. Decomposition: within-year (event-weighted) -0.34%; between-year +0.21%, because LOSS events pile into bad years (2008 n 177, 2022 n 191, 2001-02) whose own baseline is low (event-weighted baseline +0.01% v +0.23% overall). The pooled figure credits "it was a bear year" to the event. The per-year figure is the honest one: after a LOSS, indices bounce (21/27 years), i.e. the signal is wrong-way.

## Verdict
Nothing passes. The only t>3 cell (crypto LOSS against trend, 4wk) rests on 13 episodes and a drift baseline. Indices RECLAIM disappears once counted one per week. Consistent wrong-way results on indices: LOSS (t -3.2 to -4.6) and BREAK with trend (t -2.9 at 4wk) - mean reversion, as in earlier docs.
