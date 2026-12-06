# 357 — Two new ideas, 6 Dec 2026: gold festival stocking and S&P 500 addition run-up (both IN TESTING)

Daily session. Rules and pass marks committed before the run (commit "Doc 357: rules and pass marks..."). Live pot for reference: runs/ig_live/book_eq.json pot.acc = £378.50 (day 2026-12-04; weekly review quotes £384.78 at 4 Dec 20:37 UTC; I did not re-check which is later).

## A. Gold festival stocking (original idea; IG gold spread bet or gold ETC)
**Where it came from / why:** China and India are the biggest physical gold buyers and buy on fixed festival dates (Chinese New Year, Diwali). Wholesalers and jewellers must stock in the weeks before: a dated physical bid unrelated to the western price view.
**Rule:** long from the close 30 calendar days before the festival to the close before it; 6.5% funding per night, 3bp spread (assumed). Script src/research/gold_festival_stocking.py; train 2001-12, test 2013-26; control = 332 shifted calendars.
### 1. Did it make money?
| | events | mean net per event | hit |
|---|---|---|---|
| TRAIN 2001-12 | 24 | +0.91% | 58% |
| TEST 2013-26 (first run, Diwali 2026 missing) | 27 | +1.01% | 52% |
| TEST with Diwali 2026 added (checker's find; 9 Oct-6 Nov 2026 = -3.88%) | 28 | **+0.83%** | |
| TEST halves 2013-19 / 2020-26 | 14 / 13 | **-0.39%** / +2.50% (+2.05% with 2026 Diwali) | |
| CNY only, TEST | 14 | +1.75% (2013-19 +0.61%, 2020-26 +2.90%) | 71% |
| Diwali only, TEST | 13 | +0.20% (hit 31%) | |
Worst single event -7.8%. 2026 Chinese New Year event alone is +9.28%.
### 2. Proven? No. Percentile against shifted calendars: TEST 87 (86 with Diwali 2026), TRAIN 47. Per-event t on TEST 1.18.
**Verdict on the registered rule: M1 not met (first test half negative), M2 not met. Not a demo candidate.** It did not lose money in total, so it is not closed: the CNY leg (made money in both halves, 71% hit, +1.75%) stays IN TESTING as a split found after seeing the results (so it counts as a hypothesis, not a result). Next CNY window opens 7 Jan 2027 (Chinese New Year 2027 is 6 Feb; stated from memory, check); paper-track it then. Diwali leg adds nothing.
Checker: reproduced all figures from own code; flagged the missing 2026 Diwali (fixed above), Diwali 2024/2025 date ambiguity of a day (moves each event by 0.02/0.13%).

## B. S&P 500 addition run-up (forced buyers: index funds; share account or IG share spread bet)
**Why:** trackers must own a new member by the close before its effective date E; announcement is a few days earlier. **Rule:** buy close E-6, sell close E-1, abnormal vs SPX, 15bp cost. Script src/research/index_addition_runup.py. E = start_date in the membership file.
### 1. Did it make money?
| | trades | abnormal | net of 15bp (raw) |
|---|---|---|---|
| TRAIN 2005-12 | 82 | +2.59% | +2.73% |
| TEST 2013-26 | 205 | +0.97% (t 2.19) | **+1.06%**, hit 49%, worst -18.0% |
| 2013-19 / 2020-26 | 101 / 104 | -0.02% / +1.93% | +0.28% / +1.81% |
Random-draw control: percentile 100 on both train and test. Secondary: E-20..E-6 +2.10%; E-1..E+10 -0.47% (the pop reverses after the effective date).
**Entry-date sensitivity (run after the registered test; TEST abnormal):** E-6 +0.97, E-5 +0.95, E-4 +0.46, E-3 +0.18, E-2 -0.40. The gain sits in the early days; I have no announcement dates, so I cannot say what a trader who buys after the announcement gets. If announcement is E-3 or later, the tradeable gain is about +0.2%.
### 2. Proven? Registered marks M1, M2, M3 (t≥2) all met on paper, but the checker found weaknesses that stop me calling it real:
- **Survivorship is severe** (checker): only 8 of 216 later-removed additions have price files; the sample is almost entirely stocks still in the index. Train (2005-12, about half of additions) is hit hardest.
- **Fat tail:** test median abnormal -0.46%; dropping the 10 biggest winners (MRNA +31.8%, COIN +28.4%, XYZ +19.0%, DXCM +16.5%...) leaves +0.10%. Spin-off/merger lines (RTX, CARR, HPE) are among the big losers.
- 2013-19 flat; effect shows in 2020-26 only; year means range -3.2% (2018) to +4.0% (2025).
- About 60% of start_dates are not Mondays: many are replacement additions announced 1-3 days ahead, which cannot be bought at E-6.
**Verdict: IN TESTING. Made money after cost in the registered window, but not tradeable-proven.** Checker reproduced every figure.
## Next
1. Get true announcement dates (S&P press releases; try FMP/Bigdata/web) and delisted-stock prices, then redo: buy the first close after announcement, exit E-1; also test the post-effective fade E-1..E+10 as a short/avoid.
2. Paper ledger of new announcements from now (live forward test, no survivorship).
3. CNY gold: paper-track the Jan-Feb 2027 window.
4. Untried (from 355): EIA oil inventories, VIX-expiry Wednesday, quarter-end window dressing.
