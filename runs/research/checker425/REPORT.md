# Checker 425 - WSL1 "weekly support lost" dip book: independent rebuild

Own code: `run.py`, `extra.py` (output `out.txt`, trades `trades_wsl1.csv`). Wilder RSI(4), 3bp + 7%/yr per night, fills at the close. Run time 14s.

**Verdict: WEAKER. The book reproduces, but it is a "bad week" dip trade carried by the Nasdaq; it is not distinct from the RSI dip book, and about a third of it is Turnaround Tuesday.**

## 1-2. Reproduction and overlap
The original is the one-position-per-market version (it matches mine only that way).

| | n | net bp | win | t yrs | yrs + | 2000-09 / 2010-17 / 2018-26 | worst | max DD (equal-weight) |
|---|---|---|---|---|---|---|---|---|
| All 16, one position | 1862 | +19.3 | 70% | 2.4 | 22/27 | -12 / +56 / +12 | -32.0% | -19.8% |
| All 16, overlaps allowed | 2307 | +27.5 | 71% | 2.8 | 22/27 | -25 / +73 / +29 | -32.0% | -29.8% |
| SPX+NDX, one position | 191 | +96.0 | 74% | 4.7 | 21/24 | +26 / +150 / +143 | -15.6% | -19.2% |
| SPX+NDX, overlaps allowed | 232 | +106.0 | 75% | 4.7 | 21/24 | +16 / +145 / +179 | -15.6% | -28.5% |

Original SPX+NDX was n 182, +104.1; dropping year 2000 I get n 186, +98.5, 20/23 - close, slightly lower. Simple-average RSI: SPX+NDX +67.6 (one position), all 16 +18.4. Entering at the weekly close: all 16 -0.4, SPX+NDX +55.7 (confirmed; next day after a LOSS week averages -25bp on SPX+NDX).

## 3. Baselines (SPX+NDX, same entry and exit, one position)
- Any week +13.4bp; after a down week +42.4 (t 5.5); after a week worse than -2% +58.7 (t 4.4).
- Frequency-matched bad week (overlaps allowed) +101.4 v WSL1 +106.0: no difference. All 16: bad week +65.1 v WSL1 +27.5.
- 73% of LOSS weeks are worse than -2%. LOSS weeks milder than -2%: +11bp, t -0.2 (n 58). The level adds nothing; the size of the fall does the work.
- First day (Tuesday): 36 of 120bp gross on SPX+NDX (30%), win only 53%; all 16: 26 of 42bp (61%).

## 4. Per market (overlaps allowed, net bp)
NDX +157 (t 5.2), DJI +70 (t 1.0), SPX +65 (t 2.3), CAC +45, STOXX50 +44, KOSPI +40, N225 +32, FTSE +28, HSI +27, SMI +16, AEX +14, ASX +13, TSX -12, DAX -13, IBEX -20, RUT -31 (11/22 years). The four US indices together +50 (t 2.0); the other 14 +10.5 (2018-26: -2). SPX alone one-position +44, t 1.4. SPX+NDX is the favourable pick; it is the Nasdaq.

## 5. SPX+NDX by year (bp, n)
2000 +70 (7), 01 +8 (11), 02 +127 (12), 03 +170 (5), 04 +108 (4), 05 +100 (7), 06 +88 (10), 07 -4 (6), **08 -100 (24)**, **09 -145 (7)**, 10 +102 (4), 11 +217 (16), 12 +103 (7), 14 +224 (2), 15 +270 (7), 16 +45 (17), 18 +180 (9), 19 +418 (1), 20 +416 (8), 21 +222 (1), 22 +128 (39), 23 +74 (13), 25 +446 (6), 26 +127 (9). None in 2013, 2017, 2024.
2000-02 +70 (30); 2008 -100 (24, worst -15.6%); 2020 +416 (8); 2022 +128 (39). Last 3 years: 15 trades, +255bp.

## 6. Look-ahead
None found. Swings are confirmed 3 weeks before use; signal known at the week's last close, entry a session later; Friday holidays use the last trading day of the week (20 of 232 SPX+NDX entries fall on Tuesday after Monday holidays). ASX bars are stamped a day early in summer but weeks stay intact. Exit assumes RSI is known at the closing fill (same as the live dip books).

## 7. Overlap with RSI(4)<25 dip book (no 200-day)
The dip book is already holding on 69% of WSL1 entry days (160/232 SPX+NDX; 69% on all 16 too). Those trades make +129bp. The 72 it does not hold: +55.5bp, t 0.9, 13/20 years; 46% enter with RSI already above 55, so they are one-day Tuesday trades. All 16 new trades: +9.6bp, 2018-26 -25.
