# 565 — Nikkei SQ-day opening fade (original idea, 2 Jan 2027): made a little on 37 trades, not proven, paper only

Live pot: runs/ig_live/book_eq.json pot.acc = 395.2 (day 2026-12-31). Rules committed before the run (runs/research/sq_nikkei/RULES.md). Scripts src/research/sq_nikkei.py, sq_nikkei_daily.py; outputs runs/research/sq_nikkei/. Checker (own code, written before seeing mine): runs/research/checker565/ — REPRODUCED every cell.

## Where it came from / why it should work
Nikkei futures and options settle on the SQ value, built from the FIRST traded price of each of the 225 stocks on SQ morning (2nd Friday; quarterly Mar/Jun/Sep/Dec is the big one, when futures expire too). Arbitrageurs and hedgers holding expiring positions must trade at that opening auction whatever the price, so the opening jump carries flow that is not information and should give back once the auction is done. US analogue (VIX-expiry Wednesday, doc 367) lost; no Nikkei SQ test existed. IG Japan 225 daily bet, one intraday trade.

## Rule
Fade the first five minutes of the cash session (close of 00:04 UTC bar minus the last close before 09:00 JST); enter at the open of the 00:05 bar; exit at the 02:24 bar close (end of morning session); 5bp round trip. TRAIN 2013-19, TEST 2020-26.

## 1. Did it make money?
| Net of 5bp | n | per trade | t | hit | worst trade |
|---|---|---|---|---|---|
| Major SQ, all | 37 | +5.7bp | 0.57 | 54% | −103bp |
| Major, TRAIN | 11 | +3.8bp | 0.19 | 55% | −78bp |
| Major, TEST | 26 | +6.4bp | 0.55 | 54% | −103bp |
| All 12 months, TEST | 81 | −9.5bp | −1.43 | 41% | −157bp |
| Control: other days / other Fridays | 2,051 / 343 | −6.1 / −6.7bp | −4.3 / −2.0 | 44% | |
- Major SQ by year: +49 (2018), +3, +45, −18, +31, +14, −45, −3, +39 (2026); 2013-14 −39/−12. At 3bp cost +7.7bp; at 8bp +2.7bp. Exit at cash close (T2): major +11.2bp (TRAIN −6.9, TEST +18.8).
- Minor (options-only) SQ months lose (−11.6bp). Mirror (follow the move) on major TEST −16bp (lead only).
- Money: about 4 trades a year at ~6bp is pennies at IG minimum stake. Worst stretch: −103bp on one trade.
## 2. Proven? No. TRAIN n is 11 (mark n≥25 fails), TEST t 0.55. **Data hole:** the CFD feed has essentially no cash-hours bars in 2015-17 and gaps in 2013-14, so 18 of 55 major SQ days are untestable.
## Cross-check, NOT registered, post-hoc (daily Yahoo N225 2000-26, 108 major SQ days)
Fading the daily open-vs-prior-close gap open→close LOSES: major SQ −38bp (t −3.5), other days −22bp (t −16): Nikkei gaps tend to continue (overnight US news), SQ days more so (−16bp worse). So the intraday fade is not corroborated by the long daily record; the two measure different things (first 5 minutes vs whole overnight gap).
## Checker notes
Timestamps are UTC bar-start (00:00 bar is the cash open); no look-ahead; SQ date rule matches real holidays (3 cases). Caveat: the CFD trades nearly 24h, so the 08:45 JST futures open is already in the reference close and only part of the cash-auction jump is visible. Event/calendar check: not meaningful (37 trades, 4 a year).
## Verdict
**IN TESTING, weak. Made money on thin data (+5.7bp net, positive in TRAIN and TEST) but not distinguishable from zero and the daily cross-check disagrees. Paper tracking only, no demo.** Next major SQ: Fri 12 Mar 2027 (then Jun 11, Sep 10, Dec 10): log 00:04 signal, 00:05 entry, 02:24 exit from IG's own feed, which also fixes the bid-only/24h-CFD caveat.
## Next
1. Fetch 2015-17 Japan minute data (Dukascopy refill) and re-run; needs ≥25 train trades.
2. Other settlement-auction markets on the same logic: Hang Seng (5-minute snapshot average, day before month end), KOSPI 200 (2nd Thursday close), ASX SPI (3rd Thursday): not yet run.
3. Pick up doc 564 Next: options breakout stage 5 is dealable only on demo/paper at this pot (IG options £1/pt, doc 525).
## Score book demo (doc 312a, 2 Jan)
0 'score engine error'; 39 trades, net +£1.89 (computed from runs/ig_demo/score_trades.csv gbp column; last closed 29 Dec 19:20); signals 131 rows, most recent 31 Dec skipped on the 5x exposure cap.
