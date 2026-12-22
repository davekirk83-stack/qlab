# Checker 430 - independent check of the daily read (22 Dec 2026)
Own code: chk.py (main), chk2.py (cleaned metals/energy). Outputs: my_states.csv, split_half.csv, raw_output.txt, cleaned_metals.txt.

## 1 Rebuild
All 345 cells reproduced exactly: max edge difference 0.000, max t difference 0.000, 0 date-count mismatches, 0 label mismatches (4 RELIABLE, 17 LEAN).
Four RELIABLE: indices 5d +0.25% t3.02 n431; M&E 1d -0.16% t-3.34 n1118; M&E 5d +1.43% t3.32 n190; M&E 20d +1.75% t3.06 n889.
LEAN checked: indices 5d down/oversold/bad/normal +0.35% t2.91 n348; indices 20d down/neutral/bad/hard +0.51% t3.00 n536; indices 5d up/overbought/flat/normal +0.12% t2.50; M&E 5d up/neutral/flat/hard -0.47% t-2.87; crypto 1d up/overbought/flat/normal -0.15% t-2.1. All match.

## 2 Look-ahead and baseline
- Week: no look-ahead. My separately written week logic (own week only on a Friday close, otherwise previous week; Friday holiday -> previous week) gives identical numbers.
- Same-date baseline: dates where every market is in the same state (excess = 0 by construction): indices 11%, currencies 16%, M&E 2.6%, crypto 73% (31% of crypto dates are BTC alone). Crypto's table is in effect a BTC-v-ETH spread on 27% of dates - not a read of crypto direction.
- Alternative baselines, the four RELIABLE cells (same-date / class long-run mean / prior-year mean):
  indices 5d: t 3.0 / 1.5 / 1.1.  M&E 1d: -3.3 / -2.0 / -2.2.  M&E 5d: 3.3 / 4.2 / 4.5.  M&E 20d: 3.1 / 1.9 / 2.2.
  Only M&E 5d holds under every baseline. Crypto under long-run mean: 6 cells |t|>2, 1 |t|>3 (v 2 and 0).

## 3 Multiple testing
345 cells seen, 215 with >=40 dates. |t|>2: 21; |t|>3: 5 (4 RELIABLE + indices 20d at 3.004).
Expected by chance from t on ~24 years: 13.4 and 1.9.
Shuffle (200 runs): 20-day blocks |t|>2 mean 11.4 (5-95%: 6-18), |t|>3 mean 0.9 (0-3, max 6); year blocks 11.0 and 0.9 (max 5). Observed 21 and 5: p about 0.01. RELIABLE count 4 v 0.9, p 0.01-0.03.
So there is more than pure noise in aggregate - but roughly half the labelled cells are expected false.

## 4 Split-half (the key number)
Cells labelled (>=40 dates, |t|>2) in one half, measured in the other (2013 split; crypto 2021): 39 cells.
Same sign 67%. Mean edge in-sample 0.58%, out-of-sample +0.04% (median +0.02%). Cells reaching t>2 again out-of-sample: 0 of 39.
By horizon out-of-sample: 1d 0.00%, 5d +0.02%, 20d +0.10%.
The full-sample RELIABLE cells by half: indices 5d +0.36 (t4.0) then +0.17 (t1.3); M&E 20d +3.76 (t4.4) then +0.31 (t0.6); M&E 1d -0.11 then -0.19 (t-2.8); M&E 5d +1.28 then +1.53 (t2.8).

## 5 Futures data
- OIL file contains negative prices (min -37.63, 20 Apr 2020): daily "returns" of -306% and -137%. Forward returns across that are garbage and also pollute the class baseline for the metals on those dates.
- NATGAS: 35 days beyond +-15% (OIL 15). NATGAS mean return on the second-last trading day of each month is +1.80% v +0.07% on all days = unadjusted contract roll, about +20% a year of return nobody could earn.
- M&E RELIABLE cells: 1d: ex-NATGAS t-3.0, ex-OIL t-1.8, metals only t-1.9. 5d: ex-NATGAS +0.72% t1.9, metals only +0.43% t1.6, ex 5 best dates +0.95% t2.0. 20d: ex-NATGAS +1.19% t2.2; non-overlapping windows median t 1.2.
- With OIL's bad prints dropped and NATGAS roll days removed: 1d -0.16% t-3.4 (still RELIABLE); 5d +0.78% t1.6 (no edge); 20d +0.35% t0.8 (no edge).

## 6 Verdict
- Stock indices: weak but real-looking lean - bounce after bad week/hard day, 5-20 days; it halves after 2013 and fails other baselines. Context, not a signal.
- Crypto: no read; the baseline makes it a BTC/ETH spread. Rebuild with a long-run baseline before showing anything.
- Metals and energy: two of three RELIABLE cells are data artefacts (gas rolls, negative oil). Only "up/neutral/flat/hard day -> weaker next day" (-0.16%) survives, and it leans on oil.
- Currencies: nothing (0 cells beyond t 2).
- Overall: the table computes correctly, but labels do not persist out of half-sample (0.58% -> 0.04%); treat RELIABLE/LEAN as description, not prediction, and fix the oil/gas data first.
