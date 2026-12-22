# Checker 428 - Turnaround Tuesday: skip the DEAD trades

Own code: chk.py (no import of tt_skip_dead.py / livermore_market_rule.py). Full output: raw_output.txt. Net = 3bp + 7%/yr per calendar night.

## 1. Reproduction - exact match
- S&P 1953-99: KEEP n 343 +11.9bp, DEAD n 851 -8.3bp, keep-minus-dead by year +17.1bp, t 2.35, 28/45.
- Cells: bad wk & hard 72 +26.1; bad wk & soft 81 +22.3; no bad wk & hard 190 +2.0; neither 851 -8.3.
- Decades keep/dead: 50s +8/-18, 60s +6/-15, 70s -18/-11, 80s +31/+12, 90s +47/-6.
- S&P 2000-26: all 585 +16.8bp, +3.65%/yr, worst fall -14.0%; keep 192 +48.4bp, +3.44%/yr, -16.9%; dead 393 +1.4bp. (%/yr and falls match on simple-sum equal stake; compounded: +3.49%/-13.5% v +3.35%/-15.8%.)
- S&P+Nasdaq: all 1142 +19.6; keep 476 +47.7; dead 666 -0.6. Compounded half-stake each: all +3.97%/yr fall -15.8%; keep +4.12%/yr fall -13.2%.

## 2. Look-ahead / realism
- No look-ahead: Monday % uses Monday and prior closes; the week flag uses the two W-FRI closes that ended before the Monday.
- 1953-99: no Saturday rows (Saturday trading ended 1952); Mondays 442/878/965 by era, normal. No gap over 5 days. 1180 trades one night, 14 two nights (Tuesday holidays). 1968 Wednesday closures do not touch Mon/Tue.
- 1953-61 closes are real dailies: 252 days/yr, 2.2% unchanged days (index 25-70 quoted to 2dp), median move 39bp, same as 1962-79.
- Before 1982 no index future: the pre-1982 numbers are index arithmetic, not a tradeable return. Comment only.

## 3. Other markets
- DJI 1992-99: KEEP 33 +22.4, DEAD 114 -3.1, t 0.61 (4/8 years; too small, and overlaps S&P).
- Nothing else pre-2000 with daily data in data_hist (Shiller is monthly). S&P 1928-52 for interest only (Saturdays missing from file): KEEP 315 +17.8, DEAD 283 -16.4, t 2.48.
- 2000-26, each of 14 indices KEEP > DEAD: KEEP +12 to +37bp, DEAD -15 to +2bp (only ASX +2.2, KOSPI +1.7 above zero). By-year t: 12 of 14 above 2 (KOSPI 1.48, TSX 1.50).
- Pooled, one observation per date: 14 indices KEEP +24.8bp (t 4.98), DEAD -3.3bp (t -1.20), keep-minus-dead by year +27.7bp, t 6.89, 26/27. 12 non-US: KEEP +24.0, DEAD -4.6 (t -1.64), diff t 6.30, 24/27.

## 4. Threshold grid - DEAD net bp
- S&P 1953-99: DEAD between -4.6 and -8.9 in all 12 cells. KEEP-DEAD t above 2 for Monday cut 1%/1.5% (all week cuts) but fails at Monday cut 0.5% (t 0.0-0.6, KEEP about 0).
- S&P+Nasdaq 2000-26: DEAD -6.2 to +3.2; ten of 12 cells at or below +0.8; highest is week -3%/Monday 1.5% at +3.2. t 3.3-5.4 everywhere.

## 5. Is it just the 1980s-90s? Largely yes for KEEP; no for DEAD
- 1953-79: KEEP 204 -4.7bp net (+0.2 gross), DEAD 546 -14.5 net (-9.5 gross), diff t 0.84, 14/25.
- 1980-99: KEEP 139 +36.2 net, DEAD 305 +2.6 net (+7.6 gross), diff t 2.55, 14/20.
- 1953-86 diff t 0.97; ex-1987 whole period t 2.41 (not a crash artefact).
- DEAD before costs 1953-99: -3.4bp (t -1.3 v zero); net -8.3 (t -3.25). So DEAD is "nothing", made negative by costs. KEEP did not pay before 1980.

## 6. S&P 2000-26 detail
- DEAD by year (n, mean bp): 00 16 -7; 01 14 +42; 02 8 -78; 03 10 +28; 04 19 +19; 05 16 -22; 06 16 +1; 07 22 -16; 08 10 +146; 09 10 -6; 10 13 -28; 11 11 0; 12 20 -24; 13 20 -15; 14 17 +2; 15 19 +3; 16 20 +10; 17 19 +4; 18 11 -11; 19 19 -14; 20 6 +71; 21 15 -15; 22 13 +24; 23 8 +47; 24 15 +3; 25 12 -10; 26 14 -22. Positive 13/27 years. Total +5.5% in 27 years; 2008 alone is +14.6%.
- Worst KEEP: 6 Oct 2008 -5.79%; 2 Apr 2001 -3.49%; 4 Feb 2008 -3.25%; 28 Jun 2010 -3.15%; 20 Apr 2020 -3.12%.
- Max drawdown equal stake: all -14.0%, keep-only -16.9% (dead alone -19.0%). Keep-only is not smoother on S&P alone.
- 2024-26: S&P KEEP 13 +11.3bp (+1.5% total), DEAD 41 -9.4bp (-3.9% total), keep ahead 3/3 years. S&P+Nasdaq KEEP 35 +37.5, DEAD 73 -13.4.

## Verdict: STANDS (with two caveats)
Skipping DEAD removes two-thirds of the trades at no cost: DEAD is zero or negative in 1953-79, 1980-99, 2000-26, 13 of 14 other indices pooled, and across the grid. Caveats: (a) it does not raise S&P return or cut the worst fall (+3.44 v +3.65%/yr, -16.9 v -14.0%) - the gain is fewer trades and freed capital; (b) the "KEEP pays" half is a post-1980 fact, so the out-of-sample t 2.35 leans on 1980-99.
