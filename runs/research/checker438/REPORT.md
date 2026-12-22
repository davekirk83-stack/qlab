# Checker 438 - value formulas on the wide list, by size

Own code: a_panel.py (panel only), b_raw.py (SEC facts, 8.5 min), c_analyse.py. Outputs a_panel.out, c_analyse.out. value_wide.py not rerun or imported.

## 1 Recompute - matches exactly
List minus band, %/yr (t):

| band | MAGIC fifth | ACQ fifth | F 7-9 | F 7-9 minus 0-3 |
|---|---|---|---|---|
| LARGE | +1.6 (1.1) | +0.1 (0.0) | +1.3 (1.6) | +2.0 (0.9) |
| MID | +0.7 (0.4) | +0.8 (0.4) | +1.6 (1.4) | +3.3 (1.4) |
| SMALL | +1.2 (0.6) | +0.3 (0.1) | +1.3 (0.8) | +3.8 (1.4) |
| MICRO | +2.7 (0.7) | +5.1 (1.3) | +5.8 (1.7) | +6.8 (1.5) |
| ALL | +1.5 (0.9) | +1.1 (0.6) | +1.8 (1.4) | +3.8 (1.3) |

Tenths, halves and last-5-year figures also identical. Nothing passes.

## 2 Market value
- 24 names at Nov 2026 against cover-page share count x price: 20 within 8% (AAPL, MSFT, JPM, KO, F, WMT, NVDA, CROX and 12 small/micro); ETSY +29% (diluted count); QS, TRON, OZ differ (stale or multi-class counts). **XOM is not in the panel at all** (0 rows): accounts exist in data_fund/XOM.csv.gz but there is no XOM column in data_fund/wide_px.
- Whole panel, 357,071 rows with a cover-page count under 400 days old: **4,190 share-months (1.06%), 379 companies, differ by more than 3x.**
  - x1,000 too big: 737 LARGE rows from 52 companies that are really small (FLL, BEEM, BRBS, PROV, PLOW, LARK, RRBI...); CNA and NMR at over $10,000 trillion (95 rows, no band).
  - /1,000 too small: 113 MICRO rows are large companies (COP, DIOD); BRK-B sits in MICRO in 2013.
  - Jump rows (market value x3 or /3 in a month, price moves under 30%): 255, 210 companies, 39 in MICRO.
  - MICRO: 1,301 of 68,306 rows flagged (1.9%); 6.3% would be outside $50-300m on the cover-page count.
- Effect on MICRO (lists re-ranked): drop flagged rows F +5.9 (t 1.7), ACQ +4.4, MAGIC tenth +5.7. Strict (US-dollar 10-K filers, never flagged, both counts in band): **F +4.6 (t 1.2), ACQ +0.7, MAGIC tenth -0.3, MAGIC fifth -1.1.**
- monthly_raw is split-adjusted, so the $1 floor is applied to adjusted prices (NFLX excluded June 2012 at $0.98; reverse-split penny shares pass). Market value itself is consistent with this.

## 3 Look-ahead
- 20 random rows: 20/20 filed on or before the date; 19/20 from the newest filed year (MMSI Aug 2014 used FY2012).
- All 304,902 rows where opx matches a filed OperatingIncomeLoss: **2,727 (0.7%, 165 companies) use a figure first filed after the date**, median 298 days early (LHX FY2016 figure first tagged in the 2018 report). 2,145 (0.7%) use an older year than was available. 72,969 rows (19%) are the pre-tax + interest substitute or unmatched: not checked. F-Score inputs not checked for the same fault.
- Dropping the look-ahead rows: MICRO F +6.2 (t 1.8). Not the source of the result.

## 4 Returns
| band | 1st pct | median | 99th pct | above +100% | below -70% | at +200% cap |
|---|---|---|---|---|---|---|
| LARGE | -23.9% | +0.9% | +28.1% | 0.009% | 0.002% | 0 |
| MID | -28.8% | +0.8% | +34.5% | 0.028% | 0.015% | 1 |
| SMALL | -36.2% | +0.5% | +48.1% | 0.126% | 0.064% | 29 |
| MICRO | -46.1% | -0.5% | +74.6% | 0.471% | 0.180% | 44 |

- None of the 44 capped MICRO months is in the F list.
- Adjusted price zero or negative in 4 companies (VATE, CBIO, NFE, DEC; 170 rows), giving returns of -441% and -136%. No floor at -100%. Removing them changes nothing (F +5.8).
- MICRO winsorised 1/99 per month: F +6.7 (t 2.0), ACQ +6.1 (1.6), MAGIC tenth +6.7 (1.3). Median list v median band: F +6.5 (t 2.3), ACQ +8.0 (2.4), MAGIC fifth +6.0 (1.9). Not an outlier artefact.

## 5 Survivorship
- Companies a month, 2012 to 2026: LARGE 264 to 747, MID 408 to 872, SMALL 517 to 1,030, MICRO 240 to 595. Every band shrinks going back; only 1,507 of 4,052 companies are present in 2012.
- Average months in panel by usual band: LARGE 137, MID 127, SMALL 108, MICRO 49.
- (a) Band returns are overstated, most in MICRO and most in the early years (no bankruptcies, no delistings).
- (b) List minus band: direction unknown, size unmeasurable here. High F-Score names fail less often, so the missing failures would mostly have been in the band, which argues the true F edge is if anything larger; cheap-on-EV/EBIT names include distressed ones, so ACQ and MAGIC are more likely flattered.

## 6 MICRO F-Score robustness
- Ahead 11 of 15 years; 2018 (+26%) and 2014 (+17%) carry it. 313 different companies, 9-38 names a month.
- Without top 5 stock-months: +3.9 (t 1.1). Without top 20 (of 3,509): +0.2. Without best 5 months: +2.8 (t 0.8).
- **$500k daily volume floor: +0.4 (t 0.1), 10 names. $1m: -0.1.**
- Value-weighted list: +6.3 (t 1.7).
- Turnover 17.6% a month one way; 1% round trip costs 2.1%/yr: **+3.7 left**. ACQ +2.1, MAGIC tenth +2.0, MAGIC fifth -0.1.

## 7 Verdict
"Stronger in smaller companies" is not supported: MICRO minus LARGE edge is F +4.5 (t 1.3), ACQ +5.1 (t 1.4), MAGIC tenth +2.6 (t 0.4), and SMALL is no better than LARGE. Within noise. The MICRO F-Score edge is real in the arithmetic but sits entirely in shares trading under $500k a day and in about 20 stock-months. MAGIC and ACQ in MICRO fail the strict data screen. No list earns a tradeable paper ledger; F-Score 7-9 MICRO could be logged with quoted spreads as a watch item only.

Faults to fix before any rerun: x1,000 share scaling (52 false LARGE companies), CNA/NMR, XOM missing, returns below -100%, opx first-filed-later look-ahead, $1 floor on adjusted prices.
