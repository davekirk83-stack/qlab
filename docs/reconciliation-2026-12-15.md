# Reconciliation — Capital crash watch ↔ Investing Bot (15 Dec 2026, fourth fortnightly run)

Read-only research (CAP-021). Nothing placed, sized or suggested; no task altered. Filed in the repo (the project store is still at its 2,000,000-byte ceiling — the 14 Dec paper-books log was refused too); a copy is attempted in the project at claude/capital/reconciliation-2026-12-15.md.

## 1. What each side has recorded since 1 Dec

**Investing Bot (long-term plan).** Nothing new that this run can read. Drive *PA Operation > 01 Capital* still holds only "CRASH ALERT — AMBER — 2026-10-16" and the Protocol file (folder listed today; the alert file is 60 days old). The memory file `/areas/long-term-investing.md` has not changed since 6 Nov. Its Trading & Investment project memory (`crash-alert-handoff.md`, `capital-research.md`) is out of this session's scope and could not be read. So by its own written record the level is unchanged at AMBER, and whatever it has told DK in chat since 1 Dec is not readable here.

**Capital.** The paper books read the AMBER file every morning (59 days old on 14 Dec; under the 16 Nov rule age does not make it unreadable) and took no action. Its new material since 1 Dec:
- **Morning news calls** (runs/news_calls): the Fed **hiked 25bp on 9 Dec to 4.00–4.25%**, unanimous, dots pencilling in two more hikes in 2027; a late-January hike ~75% priced; the S&P fell 2.9% on the 10 Dec CPI day and 1.1% on 14 Dec on AI-valuation worries (Nscale halted a $45bn data-centre build; Oracle's backlog fell on new chip-export limits; Nvidia's delayed 10-Q disclosed federal probes). Overall call every day: "watch", all books trade.
- **Bitcoin retail-capitulation alert** (OKX long/short): fired a **third time on 7 Dec 19:42Z at 47,663** (after 21 Nov at 60,397 and 1 Dec at 60,654). Each firing has been followed by lower prices; the retire condition (a daily close ≥52,430) has not been met — best close since was 50,433 on 9 Dec. 15 Dec morning: no fire, ratio 2.40.
- **A hand-off failure on 14 Dec**: the paper-books run could not read the kill switch (`pb_halt` in Cloudflare D1 — the connector was disconnected). It ran the fourteen books on the last known HALT.json state (inactive, written 11 Dec) and queued 2,182 D1 statements for the next run. Simulated money only, but for that run the Drive alert → kill-switch chain was open at the switch end.

**Where they stand:** both say **AMBER**, and neither has written a verdict down since 16 Oct. The agreement is by default, not by anything filed.

## 2. The signals at the 14 Dec close (FMP daily closes for the S&P, VIX, Treasury curve and BTC; local data files for the 200-day and 10-month averages and the HY spread; protocol definitions)

| signal | 1 Dec recon (30 Nov close) | 14 Dec close | status |
|---|---|---|---|
| **S&P 500** | 7,344.73 | **6,984.58** (−5.7% in the fortnight, −8.8% since 16 Oct) | 20 Nov low 6,910 not yet broken |
| vs 52-week high (7,818.93, 6 Oct) | −6.1% | **−10.7%** | **RED trend leg (A) met on the 10%-below-high test** |
| vs 10-month average | dead heat (−0.07 pt at Nov month-end) | **5.0% below** (Mar–Dec-to-date average 7,355) | if December closes anywhere near here, the month-end test is broken outright |
| vs 200-day | −0.2% | **−5.3%** (200-day 7,375) | investing-side AMBER trigger firing |
| VIX | 21.96 | **24.61**; 26.23 on 10 Dec; **0 closes above 30 since 20 Nov** | stress leg (B): not met; above 22 on 4 of the last 7 closes |
| US 10-year | 4.92% | **4.86%**; 5.01–5.08% on 1–8 Dec (6 closes above 5%), then back under | B: not met; the 20-day clock reset at 6 |
| Credit (ICE BofA HY OAS, to 10 Dec) | 3.60% | **3.76%** — equal to the 20 Nov peak and the 2026 high of 3.77%, vs a 200-day average of 2.97% | widest of the year, but not stress by historic standards; HYG/IEF not readable this run |
| Gold | ~$3,605 | ~$3,684–3,700 (news call, 14 Dec) | up on the fortnight; still ~16% below its 200-day and ~31% below its 2026 high (local file) |
| Exit trigger (Fed printing) | not met; hike priced | **not met — the Fed hiked.** The opposite of the trigger | the Dalio sequence (rates up → stocks down) is on track; the exit is further away, not nearer |
| GOLD level (post-crash buying window) | not met | not met (needs a 20% fall first; at −10.7%) | — |

**Verdict on the rules as written:** RED needs A **and** B. A is now met by the 10%-below-high route and all but confirmed on the month-end route; B is not — one VIX spike to 26, no close above 30, yields back under 5%, credit wide but not blown out. **AMBER is still the correct level on both rule sets**, but it is a much heavier AMBER than on 1 Dec: every one of the investing side's AMBER triggers (below the 200-day, VIX 22+, 10%+ off the high) is now live at once. December's month-end close is the next thing that matters.

## 3. DK's theses against the fortnight

- **Stocks battered soon:** the clearest "so far, yes" of the four reconciliations — a 10.7% drawdown, both trend lines broken by 5%, and a central bank hiking into it. The short is paying. The Rickards AI-bubble shape (valuation worries, data-centre funding failing) and the Dalio rates shape (hike, 2027 dots higher) are now both present at once.
- **Crypto bull regardless:** **against, decisively.** BTC 44,030 on 15 Dec: −26% since 1 Dec (59,624), −55% from its 52-week high of 96,929, lowest close 43,032 on 5 Dec. The 3–5 Dec leg alone was −27% in three days (58,873 → 52,786 → 45,409 → 43,032).
- **Bitcoin the escape mechanism (falls with stocks, then decouples):** **no.** Over the fortnight stocks fell 5.7% and Bitcoin 26% — it fell four to five times as far and has not rebounded on the days stocks did (9 Dec: S&P flat, BTC +6.5%, then gave it all back next day). The decoupling on record is still downward only; the April 2025 shape has not repeated in four reconciliations.
- **Bitcoin a separate animal from other coins:** not testable this run (no fresh ETH/alt data readable). On 1 Dec it held on the downside (BTC −37% vs ETH −49% from highs).
- **Only Capital is watching Bitcoin,** and its capitulation alert has now fired three times at successively lower prices without marking a floor. The Investing Bot's alert set still has no BTC signal — the thing DK calls the escape mechanism is unwatched on the side that holds the plan.

## 4. What one side has missed (the most important thing)

1. **Nobody has filed a verdict since 16 Oct, and the market has moved to the edge of RED.** The paper books are reading a 60-day-old AMBER written when the S&P was 7,780 and above its trend; it is now 6,985 and below both trend lines, after a Fed hike. The investing side's own AMBER triggers are all firing and the trend leg of RED is met. If the Monday review has reached a different view in chat, it has not reached the Drive folder or memory, and Capital cannot see it. (Investing side's call to make — or DK's.)
2. **The kill switch was unreadable on 14 Dec** (Cloudflare connector disconnected). Any level the investing side files only reaches the books through that switch. Worth DK reconnecting the Cloudflare connector before the next level change, not after.
3. Carried from 1 Dec: a future **GOLD** file would still be read by the books as EXIT (Protocol file and paper-books prompt both still four-level); the Monday review's prompt still says "4+ weeks" on yields while the daily check says "20+ consecutive days".

## 5. Housekeeping
- The Trading & Investment project's memory files are out of this session's scope (Project-bound); the summary went to this project's copy at `/projects/01a04778-a71e-7620-91e4-01fdbde7c365/capital-research.md`.
- FMP's plan refused the HYG/IEF and GLD history calls; the credit read is from the local FRED HY-OAS file (to 10 Dec), gold from Capital's 14 Dec news call.
- Nothing placed, sized or suggested. No task altered.
