# Checker 432 - gold and oil (independent code: check.py, raw output: output.txt)

## 1. Reproduction
- A MATCH. Weekly corr +0.14; +0.35 / +0.03 / +0.04. Lags -0.08, +0.02. Gold week after oil fell +0.31% v +0.06%.
- B MATCH in substance. Ratio 44.4, z 0.0. Trade -5.7%/yr (claimed -5.1), t -0.9, 6/21 years.
- C MATCH exactly. +4.09%/yr, t 2.58, 13/21, worst fall -27.8%, in market 42.3%; periods +6.8 / +0.8 / +4.6. Buy and hold +9.4%, -53.9%.
- D MATCH. USO trend +0.6%/yr; 12m momentum gold +2.9% t 0.60, oil +0.5%.
- E MATCH on trades. USO 37, -0.55%. GLD 42, +1.44%, win 64%; 15 at +0.55%, 27 at +1.93% (70%). Unconditional 4 weeks I get +0.71% not +0.61%.
- F MATCH in direction. Falling yields +3.4%/yr v rising +6.0% (claimed 2.8 v 5.4). No edge.

## 2. Gold trend A
| | compound/yr | max drawdown | Sharpe |
|---|---|---|---|
| Trend A 2006-26 | 3.5% | -25% | 0.35 |
| Buy and hold | 8.2% | -46% | 0.52 |
| 2006-12 A / hold | 6.4 / 14.7 | -17 / -29 | 0.52 / 0.74 |
| 2013-19 A / hold | 0.5 / -1.8 | -15 / -39 | 0.11 / -0.05 |
| 2020-26 A / hold | 3.8 / 12.9 | -25 / -35 | 0.34 / 0.74 |
- Per day: in market 4.5bp, out of market 3.3bp, buy and hold 3.8bp. Difference t 0.36. In 2020-26 the OUT days were better (6.5bp v 4.4bp).
- Random 42% exposure in blocks: rule beats 65-70% of random versions. Not distinguishable from just holding gold 42% of the time.
- Sensitivity (12 cells): all positive, +2.5 to +5.9%/yr, t 1.25 to 2.81. 50/20 is not the lucky cell, but every cell has lower Sharpe than buy and hold.
- Out of sample: gold futures 2000-08 to 2006-04 +2.2%/yr, t 0.5 (hold +13.3%). SLV +9.2%/yr t 2.2 (in 10.7bp v out 1.1bp - the best case). Silver futures +4.9% t 1.2. PPLT +1.7% t 0.4.
- With 7%/yr financing: +1.2%/yr, t 0.85, compound 0.5%, drawdown -35%; 2013-19 negative.

## 3. Gold positioning
- Look-ahead: report is out 30 minutes before the close, so fair in normal weeks; 2 of 42 trades (21 Mar 2008, 25 Dec 2009) fall in holiday weeks when it was not out. No trades in shutdown gaps. Monday-close entry: +1.21%, win 62%.
- t of 42 trades v unconditional mean: 1.08 (v zero 2.15).
- Price above 26-week average only: 189 trades, +0.76%. All above-average weeks +0.87%. The 42 beat 82% of random draws of 42 such weeks - not significant.
- By year: 2020 +22.9%, 2024 +27.1%, 2025 +10.1% of a +60% total; 2008 -7.2, 2015 -6.1, 2016 -7.1.
- Sensitivity: rank 0.7 +1.24%, 0.8 +1.44%, 0.9 +0.37% (the more extreme signal is worse). Hold 2/4/8 weeks: +0.60 / +1.44 / +2.93 v unconditional 0.35 / 0.71 / 1.48.

## 4. Relatedness
- Rolling 52-week correlation now -0.16; range -0.28 (Aug 2026) to +0.62 (May 2011); median +0.19.
- Dollar: gold -0.36 / -0.32 / -0.36; oil -0.31 / -0.11 / +0.01. S&P: gold -0.01 / -0.07 / +0.28; oil +0.38 / +0.34 / +0.23.
- 2020-26: no. Correlation +0.04, -0.02 after removing dollar and S&P.

## 5. Verdicts
- Gold trend A: WEAKER. Numbers right, but it is reduced exposure to a rising asset, no timing skill shown; fails after spread-bet financing.
- Gold positioning: WEAKER. Positive, robust to Monday entry, but not significant beyond gold's drift and trend; carried by 2020 and 2024-25.
- Ratio: FAILS (confirmed).
- Oil: FAILS on every rule (confirmed).
