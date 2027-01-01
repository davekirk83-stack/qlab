# Improvements register

DK, 1 Jan 2027 13:51: "Each time we make an improvement to a system - save the work, even if you think it's not good enough"

Rule: every improvement tried on a book is saved here the day it is made, whether or not it passed: what was changed, the exact code or settings to run it
again, the numbers, and where it stands (live / demo / paper / saved only). Nothing is thrown away because it missed a mark. A saved version can be picked
up, combined with a later one, or re-judged when there is more data. One line per improvement below; detail in a file of the same number in this folder.

| # | Date | Book | Improvement | Result | Status | Saved at |
|---|---|---|---|---|---|---|
| 001 | 1 Jan 2027 | Coil (live, US Tech 100) | Entry: resting limit 20 points better for 20 minutes, else market (unless price has run 25 points) | 2024-Nov 2026: +2.5 points a trade against +0.9, worst stretch -1,259 against -2,307 on a touch fill; +1.4 if the limit must trade 1.5 points through, +0.4 at 3 points | saved only (fill-sensitive) | improvements/001-coil-entry.md |
| 002 | 1 Jan 2027 | Coil | Entry: wait 20 minutes, enter only if price never went 30 points against the signal | 1,845 trades, +2.9 a trade, every year positive, 11 of 12 quarters, worst stretch -892; neighbours uneven; found by looking | saved only | improvements/001-coil-entry.md |
| 003 | 1 Jan 2027 | Coil | Entry: plain 10-minute delay | +2.1 a trade, every year positive, worst stretch -1,292; 20 and 30 minutes no better than now | saved only | improvements/001-coil-entry.md |
| 004 | 1 Jan 2027 | ONF fear-night book (demo) | One-night holds only; exempt from the one-US-index rule and the demo index cap; exit before the data fetch | replay 2020-26: 128 trades, +43.6 points a trade gross, 65% won, t 2.8 (58 trades before the fix) | on demo (commit c10963a8, checker 545) | runs/research/checker545/ |
| 005 | 1 Jan 2027 | Score (live) | Signal log records refused entries honestly | no trading change | live (commit e719951f, checker 543) | runs/research/checker543/ |
| 006 | 1 Jan 2027 | Score and Coil (live) | Book log keeps 5,000 rows so loss limits count the whole record | no trading change today | live (commit f8dd84c2, checker 544) | runs/research/checker544/ |
| 007 | 1 Jan 2027 | edgeful opening range (paper) | Refit on 252 sessions with a regime switch | +3.0bp a trade, t 1.4 (126-session version +1.85, schedule-dependent) | paper line C (commit d17f02a2, checker 536) | src/edgeful_paper.py |
| 008 | 28 Dec 2026 | DK v2 ladder (Revolut X paper) | Rung weights 10/20/30/40 -> 20/30/30/20 | +0.281% of budget a campaign against +0.162 | on paper (doc 488, checker 488) | src/revx_dkv2.py |
| 009 | 31 Dec 2026 | Daily dip books (live) | Gamma-day reading no longer treats near-zero readings as negative; skip message says why | no change in money (GBP 80-83 a year either way) | live (commit 0ec629fe, checker 537b) | runs/research/checker537b/ |
| 010 | 1 Jan 2027 | Coil | Wait 10 minutes, deal only if price never went 30 against and is not 25 beyond (H30), true-volume window Apr-Nov 2026 | 531 trades, +4.85 a trade against 758 trades +1.34 now; total +2,577 against +1,019; halves +895 / +1,682; worst stretch -696 against -916; won 57% against 55% | ON DEMO from the next session (exact engine file approved by checker 546; live identical in 48 comparisons) | improvements/010-coil-combo.md |
| 011 | 1 Jan 2027 | Coil | Plain 10-minute delay (D10), same window | 746 trades, +3.08, total +2,300, halves +927 / +1,373, worst stretch -952 | saved | improvements/010-coil-combo.md |
| 012 | 1 Jan 2027 | Coil | Volume gate (signal-bar volume 1.386 x average) with each entry version | with the slot freed for the next signal the gate adds little or costs: NOW+G +1.68 a trade (total +1,123), H20+G +3.77, H30+G +2.03, D10+G +0.82 | saved; the volume reading is logged per signal so the stay-out form (doc 474) can be scored on real signals | improvements/010-coil-combo.md |
| 013 | 1 Jan 2027 | IBS dip book (live, US 500) | Entry threshold IBS < 0.10 instead of < 0.20 (idea from Quantpedia's Dec 2026 re-audit of the IBS effect, tested on our rule) | 2000-2026: +7.3% a year against +6.1%, 622 trades against 842, worst fall -24% against -40%; the 0.10-0.20 band alone makes -1.6bp a trade over 315 trades. US Tech 100: 0.15 slightly better than 0.20 (+11.35% against +10.60% a year). Trend state: the book earns as much below the 200-day as above, so no trend filter | APPROVED at 0.15, not 0.10 (checker 550; file runs/research/checker550/ig_daily_books_amended.py): on the runner's own replay 2010-26 the whole book makes GBP 91.68 a year against 88.11 (+3.57, better in 12 years, worse in 3, both halves; worst year -24.56 against -27.27). 0.10 refused: its gain was one year and it doubled the worst year (fewer US 500 trades let more US Tech 100 trades in). Read at 15:40 when the job deals, the 0.10-0.20 band still earns, so the closing-bar test overstated it. NOT yet applied to the live runner - it changes what the live book trades, so it waits for DK to ask | runs/research/ibs_trend/ , src/research/ibs_trend.py |
| 014 | 1 Jan 2027 | Calendar books / any long hold | "Skip the euphoria": step out for the day after a close in the top fifth of the day's range (Quantpedia Dec 2026) | on our indexes 2013-26 it cost money (US Tech 100 +16.3% a year against +17.9% always long; US 500 +10.2% against +12.2%) with a third less time in the market; it paid 2000-12. Next-day return after such a close: +2.5bp against +6 to +10bp on other days | saved only | runs/research/ibs_trend/out.txt |
| 015 | 1 Jan 2027 | IBS dip book (live) | Lead from checker 550: the gain is about WHICH US index holds the single US slot, not depth. The US 500 IBS trade is about 6 trades and GBP 1 a year and mainly blocks US Tech 100 IBS entries (GBP 40 a year). Let a US Tech 100 IBS signal take priority over an open US 500 IBS position, or drop US 500 from IBS | not tested yet; the nearest run (US 500 at 0.05) gave +4.71 a year with a worse fall | next: rules, runner replay, independent check | runs/research/checker550/RESULT.txt section E |

Earlier improvements (before 28 Dec 2026) are in the project docs and are added here as each book is next worked on.

## Small gains found and not yet applied (started 1 Jan 2027)

DK, 1 Jan 2027 13:54: "You need to start seeing the value in small incremental improvements, and therefore to profits. Every small improvement / loss reduction gets us closer to profit"

Rule: a gain is not left unapplied because it is small. Each one below is carried to demo and then to the live path in turn (independent check on the exact change;
promotion to live is DK's). Pounds are at today's stakes on the present pot; they add up, and they scale with the stake.

| # | Book | Small gain | Worth | Where found | State |
|---|---|---|---|---|---|
| S1 | Coil | Enter 10 minutes later / only if price held | about +1.2 to +2 points a trade on about 1,000 trades a year: GBP 12-20 a year at 1p, worst stretch about halved | doc 544, register 001-003, 010 | ON DEMO (doc 547): 2 weeks and 20 trades, then DK's call for live |
| S2 | Coil | Volume gate on the signal bar | +9.0 against -8.0 points a trade on 50 unseen real trades | docs 473-474 | joins S1 on demo (the 10-minute wait lets the volume reading arrive) |
| S3 | ONF fear-night book | Now able to trade on demo | about GBP 6-7 a year at 1p | doc 545 | on demo from 4 Jan |
| S4 | European dip books (RSI4, RSI4L) | Deal at 08:02 London, not 08:05 | none: -0.5bp (t -0.4) priced at the second the job deals; the +5bp was the close of the 08:05 bar, one minute after the job deals (my map read the bars a minute late) | doc 538, checker 548 | checked 1 Jan: not a gain, not applied; work saved in runs/research/checker548/ and runs/research/eu_minute/. What it did show: dealing a minute LATE costs 2.4bp (t -3.6), so the job must never slip past 08:05 - it has not. Also found: the DEMO eu_open deals at 08:02-08:04, not 08:05 (no wait on the dispatch path) |
| S5 | Noise momentum | Sit out the Fed-meeting day and the two before | about +0.6% a year of notional, about GBP 2 a year at 1p | doc 530 | to check, then demo flag |
| S6 | Noise momentum | Breakeven stop once a check shows +1 band width | +0.2% a year, worst fall -7.2% against -8.4% | weekly review 5 Dec | to re-run and put on demo (DK 6 Dec: same money with a shallower drawdown is a better technique) |
| S7 | Noise momentum | Exit fills 8.5 points worse than modelled (9 trades) | up to 8 points a trade on about 100 trades a year: GBP 8 a year at 1p | doc 528 | find the cause (timer lag or order type) |
| S8 | Daily dip books | Gamma reading: SqueezeMetrics first (the series the rule was tested on), own recorder as fallback; recorder now refreshes SqueezeMetrics on every run (done) | own recorder said negative on 74% of US opens against 19% (15 of 27 days, never the other way); no past trade lost (trend filter was shut); protects about GBP 5-9 a year of dip trades, up to 14-16 | doc 537, doc 548, checker 549 | APPROVED by checker 549 with its corrected file (runs/research/checker549/ig_daily_books_amended.py); APPLIED to the live runner 1 Jan 18:25 (commit 843dd0a7; DK: "Just sort it") |
| S9 | Turnaround Tuesday | Extra indices while below their own 200-day | +25bp a trade below the 200-day | docs 411, 416 | on demo since 22 Dec; read its record |
| S10 | Score | Looser trail after 15:00 New York | 31 Dec: the fall ran 220-250 points past both exits; hour-15 trades average +35 points live | weekly report 31 Dec | to test on the score backtest and the 66 real trades |
| S11 | RSI4 / IBS | Part of the stake a day later | a little less money, worst fall -11.9% against -15.2% (RSI4) | doc 416 | sizing idea, to build |

Running tally of what is applied goes at the top of each Saturday statement: pounds a year added, and worst-stretch reduction, since 1 Jan 2027.
