# Doc 551 - IBS dip book: which US index holds the single US slot. Rules fixed 1 Jan 2027 before the runs
Lead from checker 550: the US 500 IBS trade is about 6 trades and GBP 1 a year on the live book; under the one-US-index rule it blocks US Tech 100 IBS entries (about GBP 40 a year).
Tool: checker 550's replay of the live runner (runs/research/checker550/replay550.py), today-equivalent setting (395 pounds reset each January, minimum lots scaled,
wide spread, policy rate + 2.5% financing, real config, gamma rule as live), 2010-2026.
Versions:  ORIG (now);  DROP = US 500 out of the IBS book (threshold 0);  PRIO = a US Tech 100 IBS signal is not blocked by an open US 500 IBS position (both may be held);
S15 = checker 550's approved US 500 threshold 0.15 (for reference);  S15PRIO = both.
Reported for each: whole live daily book pounds a year, against ORIG (t across years, years better / worse), halves 2010-18 / 2019-26, worst year, worst fall inside a year,
worst 12 months, peak exposure, IBS book pounds a year by market, and what changes in the other books.
A gain is: more money for the whole book in both halves with a worst year and worst fall no deeper than ORIG (DK 6 Dec: same money with a lower drawdown also counts).
PRIO holds two US indexes at once in the IBS book, which is what the one-US-index rule was made to stop (doc 254), so its worst fall and peak exposure decide it.
Whatever they show, all versions are saved in improvements/ and the winner goes to an independent check before any change to the runner.
