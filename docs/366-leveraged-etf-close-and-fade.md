# 366 — Leveraged-ETF closing rebalance (new idea) and the fade-into-close hypothesis (9 Dec 2026): 366A CLOSED, 366B hypothesis in paper tracking

Live pot for reference: runs/ig_live/book_eq.json pot.acc = 377.64 (day 2026-12-09, cash -0.69). Scripts: src/research/lev_etf_close.py (rules/pass marks committed e27ce00 before the run), src/research/fade_to_close_other_mkts.py (rules committed before its run). Checker for A: runs/research/checker366/ (written before it saw my script).

## A. Leveraged-ETF closing rebalance (original idea; IG US Tech 100 / US500 spread bet, 30 minutes, 12 months of the year)
**Where it came from / why:** 3x and inverse index ETFs must hold L x NAV in exposure at the close. After an up day, 3x long funds must buy L(L-1) x AUM x r, and 3x short funds must buy too; after a down day all sell. Arithmetic, not information, concentrated in the last 30 minutes, growing with the day's move and AUM. Published (Cheng & Madhavan; Shum et al.; Bogousslavsky). Not in earlier docs (315 was the overnight signal from last-half-hour imbalance; 318 an unconditional time-of-day scan).
**Rule:** r = price at 15:30 NY / previous close - 1; if |r| >= k go with the sign, exit 16:00 close; 1.5bp cost. k 0.5/1.0/1.5%, primary 1.0%. QQQ and SPY 5-min (Alpaca) TRAIN 2021-23, TEST 2024-Nov 2026; Dukascopy 1-min US Tech 100 and US500 from 2020.
### 1. Did it make money? No.
| primary k=1.0% | TRAIN net bp | TEST n | TEST gross | TEST net | TEST t | by TEST year net (24/25/26) |
|---|---|---|---|---|---|---|
| QQQ | -0.47 | 269 | -3.52 | **-5.02** | -2.86 | -3.4 / -5.4 / -6.0 |
| SPY | -2.31 | 155 | -2.28 | -3.78 | -1.73 | -2.8 / -6.4 / -1.8 |
| US Tech 100 CFD | +1.22 | 267 | -3.95 | -5.45 | -3.09 | -4.3 / -5.5 / -6.3 |
| US500 CFD | -1.33 | 152 | -2.79 | -4.29 | -1.95 | -2.5 / -7.1 / -2.6 |
Other tiers (0, 0.5, 1.5%) are negative in TEST on all four. TRAIN is about zero (2020 and 2022 positive). Stress 3x cost: -7 to -8.5bp. Worst trade about -140bp.
### 2. Proven? Not applicable. The sign is the opposite of the mechanism in 2024-26. Marks: M1 fails (TEST negative), M2 fails, M3 fails (no dose pattern), M4 fails: the 11:00->11:30 placebo loses as much as the real window (QQQ -3.4 vs -3.5 gross). Event check (QQQ list): no CPI/FOMC/payrolls sit-out qualifies (not worse in both halves); May, Jul, Sep, Oct negative in both halves is descriptive only.
**Checker: reproduced all numbers to 0.1-0.5bp from its own code; sign survives bar-start vs bar-end stamping, open-vs-close prices, exit a bar early; not outlier driven; no data bug.** Qualifiers it raised: the four series are one test (QQQ vs CFD correlation 0.999); "close" is the last pre-close print, not the auction; bid-only; cost assumed.
**Verdict: CLOSED (lost money in TEST on every series, all three test years).**

## B. Hypothesis from A: the day's move fades into the close since 2024 (found after seeing TEST, so a hypothesis)
**Why it might be real:** in A the reverse trade (fade) would have earned +2 to +5bp in 2024-26, the same on the 11:00 placebo, while the 2020-23 data show no fade. A regime change around 2023-24 fits the growth of 0DTE index options: dealers long gamma buy dips and sell rallies. That is a story fitted after the fact.
**Test on markets not used to find it** (rules fixed first: fade at -30min vs close if |r|>=1%, 1.5bp, TEST 2024-Nov 2026; passes if >= 3 of 4 markets positive, pooled positive in >= 2 of 3 years, pooled t >= 2):
| market (local close) | TRAIN net | TEST n | TEST net | t |
|---|---|---|---|---|
| Dow CFD (NY 16:00) | -6.36 | 136 | +2.43 | 1.10 |
| Russell 2000 CFD (NY 16:00) | -3.07 | 271 | +2.69 | 1.59 |
| FTSE CFD (London 16:30) | -8.09 | 99 | -0.67 | -0.25 |
| DAX CFD (Berlin 17:30) | -7.61 | 188 | -3.20 | -1.99 |
Pooled TEST n 694, +0.57bp net, t 0.58 (by year +1.9 / +0.3 / -0.2); at 3x cost -2.4. US-only (post-hoc split) n 407, +2.61bp, t 1.94. Every market loses in TRAIN (-3 to -8bp). **Registered marks: M1 fails (2 of 4 markets), M2 fails.** Nothing in this was independently checked (script is 40 lines; the checker for A supports the US CFD sign on US Tech 100/US500).
**Verdict:** the registered rule fails; it is not demo material. It did not lose money in the US markets (+2.6bp a trade, 2024 and 2025 positive, 2026 about zero, thin), so it is NOT closed: the US-only fade stays IN TESTING as a paper ledger. Europe (no 0DTE market of size) does not show it, which fits the story but is also post-hoc.

## Score book demo check (doc 312a): 0 'score engine error' in runs/ig_demo/last_run.log; score_trades.csv still 3 trades (all 7 Dec, -£0.98 at 1p a point); score_signals.csv 22 lines. Not 20+ trades. Still on the job list.

## Next
1. Paper ledger for the US-only fade (|r|>=1% at 15:30 NY, fade to 16:00, US Tech 100/US500/Dow/Russell) from 10 Dec: unseen data. Judge after 40+ signals (about 2 months).
2. Cheaper test of the 0DTE story: does the afternoon reversal grow with 0DTE share by year, and show on days with no 0DTE expiry (Mon-Fri all have it now)?
3. Open ideas still untried: EIA oil inventories, VIX-expiry Wednesday, S&P deletions rebound (price files cover only 27 of 495 deleted names: needs data on delisted stocks first), Russell reconstitution.
