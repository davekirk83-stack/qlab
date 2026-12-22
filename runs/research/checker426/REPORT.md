# Checker 426 - "bad week" flag on index dip books (independent rebuild)

Own code: `check.py` (2 s). Full output: `output.txt`. Trades: `trades.csv.gz`. Nothing imported from src/research.

## Verdict
- (a) TT flag: **STANDS** as a size-up / quality flag. **Weaker** as a skip-the-rest filter (it gives up return).
- (b) RSI4 size-up: **WEAKER**. Right direction everywhere, but only 21 trades in 18 weeks on S&P + Nasdaq.

## 1 Reproduction (net bp/trade; periods 2000-09 / 2010-17 / 2018-26)
| | flagged | rest | yearly diff |
|---|---|---|---|
| TT, SPX+NDX | n 195, +80.0, win 63%, +78/+21/+127 | n 947, +7.1 | +79.7, t 2.86, 20/27 |
| TT below 200, SPX+NDX | n 129, +104.9, +99/+50/+145 | n 250, +22.8 | t 2.65 |
| RSI4, SPX+NDX | n 21, +192.8, +283/+135/+181 | n 286, +44.7 | t 2.08 (14 years only) |
| RSI4D, SPX+NDX | n 69, +102.6 | n 157, +21.8 | t 1.48 |
| TT, all 16 | n 1721, +43.9, +40/+29/+65 | n 7985, +0.1 | t 4.10, 23/27 |
| RSI4, all 16 | n 149, +112.2, +152/+73/+109 | n 2066, +19.6 | t 5.40 |
| RSI4D, all 16 | n 550, +84.4 | n 1646, -13.1 | t 3.27 |

Exact match on SPX+NDX. All-16 counts differ by 2-4 trades (end-of-data handling), means identical.

## 2 Look-ahead and calendar
- No look-ahead. Flag rebuilt for every SPX TT entry using only closes dated before the Monday: 585 checked, 0 mismatches.
- "Monday" is literally weekday 0. A Monday holiday means no trade that week (134 of 1408 weeks on SPX). 11 of 1142 trades held 2 nights (Tuesday holiday).
- Each index uses its own weekly closes, so no cross-time-zone leak.
- Data fault: ASX bars are stamped 23:00 UTC the day before for about half the year, so the original treats local Tuesday as Monday and misses 629 real Mondays. Fixed to local dates: ASX flagged n 87 +48.1bp (was n 71 +42.2); all 16 unchanged (+44.2bp, t 4.09).
- 12 non-US indices alone: flagged n 1322 +36.5bp v rest -1.6bp, t 4.27, 23/27 years.

## 3 Clustering
- All 16 TT: 1721 flagged trades sit on 470 distinct Mondays (3.7 indices per date).
- One observation per date: flagged +37.7bp v rest +5.4bp. Diff t 3.78 with dates as observations; per-year diff +31.4bp, t 6.62, 23/27 years.
- SPX+NDX TT: 195 trades on 134 distinct Mondays; date-averaged +66.0bp v +4.8bp, diff t 2.61.
- All 16 RSI4: 149 trades in 100 entry weeks; week-averaged +107.7 v +35.8bp, t 2.43 (was 5.40). RSI4D: t 2.20 (was 3.27).

## 4 Threshold (TT flagged net bp, n)
| prev week below | SPX+NDX | all 16 |
|---|---|---|
| 0% | +46.2 (488) | +23.2 (4257) |
| -1% | +65.3 (309) | +31.9 (2756) |
| -1.5% | +71.2 (239) | +37.2 (2181) |
| -2% | +80.0 (195) | +43.9 (1721) |
| -3% | +102.6 (115) | +61.5 (1057) |
| -4% | +125.7 (69) | +74.5 (648) |

Monotone on both sets. -2% is not a lucky pick.

## 5 Flag v what TT already uses (SPX+NDX)
| variant | n | net bp | periods | worst | max DD | %/yr per mkt |
|---|---|---|---|---|---|---|
| TT all | 1142 | +19.6 | +29/+2/+24 | -7.8% | -15.8% | +4.15 |
| flag only | 195 | +80.0 | +78/+21/+127 | -7.8% | -7.4% | +2.90 |
| below 200 only | 379 | +50.7 | +47/+32/+69 | -7.8% | -13.8% | +3.57 |
| flag and below 200 | 129 | +104.9 | +99/+50/+145 | -7.8% | -6.0% | +2.51 |
| flag, ABOVE 200 | 58 | +33.4 | +23/-4/+90 | -2.6% | -4.7% | +0.36 |
| below 200, not flagged | 250 | +22.8 | +24/+20/+20 | -3.5% | -10.9% | +1.06 |
| Monday fell >1% | 406 | +54.3 | +56/+38/+62 | -7.8% | -14.4% | +4.10 |
| Monday >1%, not flagged | 281 | +25.3 | +30/+16/+24 | -4.6% | -8.7% | +1.32 |
| flag, Monday fell <=1% | 70 | +9.4 | +7/-61/+83 | -4.0% | -11.1% | +0.12 |

- The flag beats the 200-day filter per trade and halves the drawdown, with fewer trades and less total return.
- The flag only pays when Monday itself fell more than 1% (125 trades, about +120bp). Flagged with a small Monday fall is nothing (+9bp).
- Above the 200-day the flag is weak (+33bp, n 58, one period carries it).

## 6 Years (TT flagged, SPX+NDX)
2000 n12 +97, 2001 n8 +34, 2002 n18 +37, 2003 n6 +25, 2004 n5 +1, 2005 n5 +33, 2006 n8 -27, 2007 n7 +155, 2008 n19 +134, 2009 n10 +180, 2010 n7 -137, 2011 n13 +110, 2012 n3 +41, 2013 n3 +61, 2014 n5 -38, 2015 n5 -10, 2016 n3 +53, 2017 n2 +79, 2018 n10 +216, 2019 n6 +152, 2020 n3 +723, 2021 n4 +96, 2022 n16 +47, 2023 n2 +114, 2024 n2 +98, 2025 n8 -16, 2026 n5 +91.
- 22 of 27 years positive.
- 2008 n 19 +134bp; 2020 n 3 +723bp; 2022 n 16 +47bp. Without those three years: n 157, +64.5bp, win 64%, t 3.51.
- Last 3 years (2024-26): n 15, +35.0bp, win 47%; rest n 93, -2.1bp.
- Top 10 trades are 49% of total net. Median trade +49bp.

## 7 Cost (TT flagged, net bp)
| round trip | SPX+NDX flagged / rest | all 16 flagged / rest |
|---|---|---|
| 3bp | +80.0 / +7.1 | +43.9 / +0.1 |
| 6bp | +77.0 / +4.1 | +40.9 / -2.9 |
| 10bp | +73.0 / +0.1 | +36.9 / -6.9 |

Cost does not threaten the flagged trades. At 10bp the unflagged TT trades earn nothing.
