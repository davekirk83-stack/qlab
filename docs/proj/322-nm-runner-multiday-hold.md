# 322 — NM runner: keep noise-momentum winners for days (4 Dec 2026): FAIL, confirmed by checker

Source: doc 321 (leaderboard traders earn in multi-day holds; our books are flat at the close). Script src/engine/nm_runner.py, rules, costs (IG 0.87bp, 1.9bp per calendar night incl. weekends) and pass marks committed before the run (commit "NM runner test: rules...").
Rule: when NM on US Tech 100 ends the day in the market at the 15:50+ close, keep it with a 1.5x or 3x daily-ATR trailing stop for up to 5/10 days (exit next open); R3 also holds shorts. Train 2016–22 picks, test 2023–Nov 2026 judges. Control: excess over QQQ's own drift for the days held.

| Variant | Train n / excess bp / t | Test n / mean bp / excess bp / t |
|---|---|---|
| R0 one-night carry (doc 296) | 240 / −7.1 / −0.88 | 140 / +11.7 / +1.6 / 0.18 |
| R1 long 1.5 ATR, 5d | 163 / −26.3 / −1.22 | 92 / +27.1 / −23.2 / −0.98 |
| R2 long 3 ATR, 10d (train pick) | 116 / −26.5 / −0.72 | 63 / +102.6 / +4.6 / 0.10 |
| R3 both sides 1.5 ATR, 5d | 212 / −55.7 / −2.77 | 120 / −7.2 / −56.5 / −2.80 |

Marks: P1 (excess t ≥ 2) FAIL, P2 pass-by-beta only (book +33% vs +17%/yr on test, but it is QQQ's 7bp/day drift over 14 days held), P3 pass, P4 pass. Verdict FAIL.
**Independent checker** (own code, same rules): R2 test excess +4.6bp, t 0.10; one-night carry excess +1.6bp, t 0.18; train negative. No bug or look-ahead found. Agrees.

**Finding that matters:** the NM overnight carry (doc 296, +1.3pp/yr) is also just drift: excess over QQQ's drift is zero. It is long-Nasdaq exposure, not an edge, so it should not be built as a sleeve on its own merit. Holding shorts overnight loses (R3 −56bp/trade).
Second idea considered and not run: S&P 500 index additions (forced index-fund buying) — same family as the single-share anomalies closed in doc 219 (too small at IG share spreads); no announcement dates in our data. Closed by that record.
Register: 4 rows, idea "NM runner". Nothing goes to demo.
