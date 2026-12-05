# 354 — Month-end FX hedge rebalancing into the London 4pm fix (5 Dec 2026): CLOSED, lost money

**Where the idea came from:** global equity investors hold foreign shares and hedge the currency. After a month when US shares beat the local market, the US holding outgrows the hedge, so they must sell USD forward at month end (bulk at the 4pm London fix); after a US lag they buy USD (Melvin & Prins 2015). Different people and asset from doc 299 (equity pension rebalancing in SPY/QQQ, failed). For IG spread bets, intraday, one hour, 12 trades a year per pair.

**Rules (script src/research/fx_fix_rebalance.py, committed 4d326f9 before the run):** last weekday of month; S = SPX month-to-date minus local index month-to-date (STOXX50, FTSE, N225, ASX) to the prior close; S>0 sells USD (long EURUSD/GBPUSD/AUDUSD, short USDJPY); enter 15:00 London bar open, exit 16:00 open; costs 0.9/1.1/0.7/1.8bp assumed (not checked against live quotes); placebo = the 10 weekdays before. Train 2020-22, verdict on test 2023-Nov 2026. Data: data_dukas 1-minute, data_daily.

## 1. Did it make money? No.
| TEST 2023-26, W1 | month-end trades | net per trade | hit | monthly t |
|---|---|---|---|---|
| pooled 4 pairs | 183 (46 months) | **-1.91bp** (gross -0.78) | 47% | -0.96 |
| 2023-24 / 2025-26 | 96 / 87 | -2.88 / -0.84 | | |
| EURUSD / GBPUSD / USDJPY / AUDUSD | | -1.7 / +1.1 / -2.8 / -4.3 | | |
Secondary window 12:00-16:00: -1.00bp net on test. Train 2020-22 W1: -2.18bp net; W2 -9.03bp (t -2.2: the wrong way round in train, gone in test). Placebo days gross -0.04bp (test) against -0.78bp on month-end: no month-end effect at all. Worst stretch not computed: it never made money.
## 2. Proven? Moot (t -0.96).
**Verdict: CLOSED (M1 failed: lost money after cost on unseen data; M2 failed). No event check run (nothing to filter).**
**Independent checker** (own code from raw data) reproduced every number to the second decimal and found no logic, timezone/DST or look-ahead error. Notes: 2026-11-30 not testable (data ends 26 Nov); the EURUSD data is in non-year files (any loader must glob them).
