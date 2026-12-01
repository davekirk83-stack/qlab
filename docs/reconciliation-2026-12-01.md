# Reconciliation — Capital crash watch ↔ Investing Bot (1 Dec 2026, third fortnightly run)

Read-only research (CAP-021). Nothing placed, sized or suggested; no task altered. Filed in the repo (the project store has been at its 2,000,000-byte ceiling since November); a copy is attempted in the project at claude/capital/reconciliation-2026-12-01.md.

## 1. What each side has recorded since 15 Nov

**Investing Bot (long-term plan).** Still no new Drive file: *PA Operation > 01 Capital* holds only "CRASH ALERT — AMBER — 2026-10-16" and the Protocol file (checked by folder listing today). The memory file `/areas/long-term-investing.md` has not changed since 6 Nov. What has changed is its own tasking, amended **16 Nov**: the daily check now records the 13–16 Nov readings (S&P 7,562, 10-month average ~7,366, VIX 20.8, 10-year 5.15%, SOX −31%, Nvidia −32% after the CEO's resignation, Korea −44%, BTC $64k); the RED stress leg on yields is now "10-year above 5% for **20+ consecutive trading days**" (the Monday review's prompt still says "4+ weeks"); AMBER now also fires on a close below the 200-day or a VIX of 22+; and a fifth level, **GOLD** (the post-crash buying window: a 20%+ fall first, then a month-end close back above the 10-month line or a VIX back below 25 within 60 days of a close above 40), was added at DK's proposal. Its weekday alert check ran every evening through **Mon 30 Nov** and its Monday review ran **30 Nov 07:48**; all `SUCCEEDED`; none filed a new level, so by its own record the level is unchanged at AMBER. Its messages to DK are not readable here.

**Capital.** On **16 Nov** the 07:23 run read the 30-day-old AMBER file as EXIT under the old staleness rule and flattened all fourteen paper books (`pb_halt active=1, flatten=1`); DK cleared the halt the same day ("Change the rule") and the rule is now "age does not make a file unreadable" — the 25 Nov run read the file at 40 days old, level AMBER, no action. Since 15 Nov Capital has filed nothing on the equity crash itself beyond the daily reads; its new signals are all on Bitcoin: the retail-capitulation alert (OKX long/short ratio) fired **21 Nov** at BTC 60,397 and again **1 Dec 07:00Z** at 60,654 (ratio 2.32, down 36% from its 7-day high of 3.63), and the spot-CVD roll-over alert fired **1 Dec 00:18Z**. Capital's 1 Dec morning news call records a December Fed hike as fully priced, the 10-year ~4.96%, the dollar near a 20-month high, gold ~$3,605 and the S&P +5.6% last week.

**Where they stand:** both say **AMBER**. Neither has filed a verdict document since 15 Nov; the agreement is by the data, not by anything written down.

## 2. The fortnight's market (Yahoo daily closes to 30 Nov; protocol definitions)

The 15 Nov reconciliation said the nearest route to RED was the 10-year holding above 5% into early December. The opposite happened: the stress came through price. The S&P fell five sessions running from 7,562 (13 Nov) to **6,910 on Fri 20 Nov — 11.6% below the 6 Oct high of 7,819**, the VIX closed **35.89** that day (one close above 30) and HYG/IEF dipped to −1.9% vs its 200-day, while the 10-year **fell back below 5%** the same day after six closes above it (12–19 Nov), resetting the yield clock. So on 20 Nov the trend leg (A) of RED was met on the 10%-below-high test, and the stress leg (B) was not: one VIX close above 30, not two; credit −1.9%, not −3%; yields back under 5%. The Investing Bot's rule correctly stayed AMBER. Then a **+6.3% rebound** in six sessions to 7,344.7 on 30 Nov (+5.6% on the week).

| signal | 15 Nov recon | 30 Nov close | status |
|---|---|---|---|
| **Trend A (month-end vs 10-month avg)** | Oct 7,580 vs 7,304, intact | **Nov 7,344.73 vs 7,344.80 (avg Feb–Nov)** | **a dead heat — 0.07 pt below by Yahoo's closes; by the letter "broken", in substance on the line** |
| S&P vs 52-week high / 200-day | −3.3% / +3.0% | **−6.1% / −0.2%** (closed 0.2% below the 200-day) | A on the 10% test: not met (was −11.6% on 20 Nov) |
| Nasdaq-100 | −10.5% | 27,065, −13.3% | correction deepened, partly recovered |
| SMH (chips) | — | −32.8% from high | the leaders' bear continues |
| VIX | 19.3 | **21.96**; week high 28.3; 35.89 on 20 Nov; **0 closes above 30 in the last 5 days** | B: not met; a fading spike, not a plateau |
| US 10-year | 5.15%, above 5% since 11 Nov | **4.92%**; below 5% every close since 20 Nov | B: not met; clock reset |
| Credit HYG/IEF vs 200-day | +0.8% | **−1.3%** (worst −1.9% on 25 Nov) | B: not met; watch |
| Gold GLD | $355, −13% vs 200-day | **$332, −17.5%** | gold keeps falling (spot ~$3,605) |
| Brent / dollar | $95.84 | $89.42 / DXY 104.2 (20-month high) | — |
| Exit trigger | not met | **not met** — a December Fed HIKE is priced, the reverse of printing | — |
| GOLD level | n/a | not met (no 20% fall yet) | — |

RED needs A **and** B. A is a coin-flip on the month-end line and B is clear of all three thresholds, so **AMBER is the right level on both rule sets**. The honest reading of the trend: the S&P is sitting exactly on its 10-month average and just under its 200-day; December's month-end close decides it, and seven-hundredths of a point is not evidence either way.

## 3. DK's theses against the fortnight

- **Stocks battered soon:** the first real hit — a five-day 8.6% fall to −11.6% from the high on 20 Nov, chips −33%, Nasdaq-100 −13% — and then the fastest rebound of the year. The month closed on the trend line. Half-right so far; the Dalio sequence (rates up → stocks down) is intact in that a Fed hike is still priced into 9 Dec, which also keeps the exit trigger (printing) further away, not nearer.
- **Crypto bull regardless:** **against, and worse.** BTC 60,619 on 1 Dec: −25.6% since 16 Oct (S&P −4.1%), −37.5% from its 52-week high of 96,929. ETH 1,699, −49% from its high.
- **Bitcoin the escape mechanism (falls with stocks, then decouples):** it fell with stocks to the 20 Nov low (58,799) and then **did not rebound with them** — S&P +6.3% from 20 Nov, BTC +3.1%. Daily correlation since 16 Nov +0.54 (n=10). Over three reconciliations the April 2025 shape has not repeated; the decoupling on record is downward.
- **Bitcoin a separate animal from other coins:** holds on the downside — BTC −37% from its high against ETH −49%.
- **Only Capital is watching Bitcoin.** Its retail-capitulation alert has now fired twice at ~60.4–60.7k and the spot-CVD roll-over fired today; the Investing Bot's alert set still has no BTC signal.

## 4. The hand-off gap this fortnight (procedural, and the most important thing one side has missed)

The investing side added the **GOLD** level on 16 Nov. The Drive Protocol file (16 Oct) still defines four levels, and Capital's paper-books tasking still reads: a level "anything other than those four words" (GREEN / AMBER / RED / EXIT) is treated as **EXIT** and flattens all fourteen books. So the day the investing side files "CRASH ALERT — GOLD — <date>" — its signal to start buying — Capital's books would read it as the signal to flatten everything. Simulated money only, and GOLD is far off (it needs a 20% fall first), but it is the same class of mismatch that flattened the books on 16 Nov, and it is DK's edit to make (add GOLD to the Protocol file and to the paper-books prompt; GOLD should sit nearer GREEN than EXIT for the books). Smaller: the Monday review's prompt still carries the old "4+ weeks" yield test while the daily check says "20+ consecutive trading days".

## 5. Housekeeping
- The Trading & Investment project's memory files (`capital-research.md`, `crash-alert-handoff.md`) are out of this session's scope (Project-bound); the summary went to this project's copy at `/projects/01a04778-a71e-7620-91e4-01fdbde7c365/capital-research.md`.
- Nothing placed, sized or suggested. No task altered.
