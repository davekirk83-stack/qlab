# 365 — Earnings-announcement premium and quarter-end window dressing on S&P 500 shares (8 Dec 2026)

Rules and pass marks committed before the run (b819bcb; v2 amendment and bug fixes in the next commit). Script: src/research/calendar_attention_stocks.py. Checker code: runs/research/checker365/ (written before it saw mine). Live pot for reference: runs/ig_live/book_eq.json pot.acc = 377.72 (day 2026-12-07). Both ideas are for a share account held about a week (or IG share bets, 0.1%/side per doc 219; I charged double, 40bp round trip).

## A. Earnings-announcement premium with ex-ante dates (new to this project)
**Where it came from:** Frazzini & Lamont: stocks earn more in the weeks they report because reporting draws attention and buying before the result is known. Nobody is forced; the calendar says when. Firms report in the same week each year, so last year's date predicts this year's. The data hold no earnings dates, so I inferred them from volume spikes (relative to the market's), then predicted each from the same date a year earlier (+364 days).
**Rule:** buy 5 trading days before the predicted date, sell 1 day after; equal weight; TRAIN 2008-15, TEST 2016-26. v1 (any last-year spike) had only 22% of windows containing a real event (volume spikes also catch product launches, index days). v2, changed before the second run: only keep a prediction if the year before had an event within ±7 days of the same date (a repeating schedule). Hit rate rose to 36%.
### 1. Did it make money? (v2, TEST 2016-26, 3,555 trades)
| | raw net of 40bp | abnormal gross | abnormal net |
|---|---|---|---|
| TRAIN 2008-15 (1,636) | +11.2bp | +5.7bp | −34.3bp |
| TEST (3,555) | +21.0bp | +13.9bp | −26.1bp |
| 2016-20 | +31.7bp | +28.8bp | −11.2bp |
| 2021-26 | +12.5bp | +1.9bp | −38.1bp |
Hit rate 51%. Worst TEST years −67bp raw (2018), −50bp abnormal (2022). At IG's 20bp round trip, raw net would be about +41bp and abnormal net about −6bp. Most of the raw gain is market drift. The premium fades: nearly all of it is in 2016-20.
### 2. Proven? No.
- Checker found a mistake in my first benchmark (average of log returns, which biases the benchmark low by ~9.5bp a window). Fixed; abnormal fell from +23.9bp to +13.9bp (checker's own version ~+10bp). The "beats 100% of placebo windows" I first printed is not real evidence: real +13.9bp vs best placebo +13.5bp; checker ranks it 3rd of 11. Monthly t 0.85.
- Registered marks: M1 raw net positive in TEST and both halves: met; abnormal net positive: **failed**. M2: nominally met, margin within noise. M3 not met.
- Event check (event_check_trades.py, v2 list at the first benchmark): FOMC and payrolls windows are worse in both halves (ex-ante payrolls −65bp vs +24bp), September is −104bp in both halves, June −33bp. Not confirmed on other data, so no sit-out proposed.
**Verdict: IN TESTING, weak. Raw money positive, abnormal edge about the size of the cost and fading. Not a demo candidate.**

## B. Quarter-end window dressing (published: Lakonishok et al.; new to this project)
**Why:** fund managers are judged on the holdings list after quarter end, so they should buy the quarter's winners and shed losers in the last days, reversing after. Rule: QTD winners/losers deciles at 5 days before quarter end; leg 1 long winners to quarter end; leg 2 long losers for the 5 days after. 43 quarters in TEST (2016Q1-2026Q3).
### 1. Did it make money?
| | raw net of 40bp per quarter | abnormal gross | worst quarter |
|---|---|---|---|
| Leg 1 winners, TEST | **−22.5bp** (−12.5 / −31.3 by half) | −42.9bp (t −2.42) | −6.3% |
| Leg 1 TRAIN | −44.0bp | −3.8bp | |
| Leg 2 losers +5d, TEST | +32.5bp (+56.3 / +11.9) | +23.7bp, net of cost −16.3bp | −11.0% |
| Leg 2 TRAIN | +3.7bp | +32.3bp | −20.1% |
Leg 1 placebo: ranks 10th of 11 (worst-ish). The checker reproduced all of this to rounding.
**Verdict: leg 1 CLOSED (lost money in both halves; the opposite of window dressing). Leg 2 IN TESTING but tiny: about 32bp a quarter, one trade a quarter, −11% worst. Not worth a slot.** Short-term reversal of QTD winners is the likely explanation for leg 1; the mirror trade (short winners) was not registered, so it is not claimed.

## Next
1. A: not pursued unless real earnings dates are obtained (the volume-inferred date is noisy, 36% hit); if so test with actual dates and a 20bp cost in the same windows, and a pre-earnings-only window.
2. Untried and still open from doc 364: EIA oil inventories, VIX-expiry Wednesday, Russell reconstitution, tax-loss paper ledger (formation 30 Nov data needed: stock files end 9 Nov).
3. Machinery: demo history-allowance fix (doc 363).
