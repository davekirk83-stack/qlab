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

Earlier improvements (before 28 Dec 2026) are in the project docs and are added here as each book is next worked on.
