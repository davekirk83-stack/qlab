# Doc 544 - Coil (live): a better entry. Rules fixed 1 Jan 2027 before the run
DK 26 Dec: "An optimal entry is almost the most important single part of entering a trade" / "Regularly being underwater suggests that the entry is not optimised".
Live Coil: 54 trades, -4.3 points a trade, median -15.6. Weekly review 31 Dec: "coil's stops were hit 30-80 points before its moves came".
Same book, signals, data (US Tech 100 1-minute, 2024 to date), costs (1.2 points cash hours / 2.2 otherwise) and periods as docs 384: TRAIN 1 Jan 2024 - 30 Nov 2025, TEST 1 Dec 2025 - end.
Control: market entry at the next bar's open, stop 50, trail arms +47 and trails 27.5 (the live book).
Entry variants (exit unchanged, measured from the fill):
  L k/W : resting limit k points better than the signal close (k = 5, 10, 15, 20, 30), live for W minutes (10, 20, 30); not filled -> no trade.
  LM k/W: the same, but if not filled by W minutes enter at market then, unless price is more than 25 points beyond the signal close in the trade's direction.
  S k   : two halves - half at market as now, half on the limit k better for 20 minutes (DK's staggered entry); result per full stake.
A pending limit holds the slot. Limit fills cost half the spread less (0.6 / 1.1 points saved) - NOT credited here (kept conservative); same cost charged.
The ONE variant with the most money after IG on TRAIN is the candidate. PASS: more money than the control on TRAIN and on TEST and worst stretch no deeper;
OR (DK 6 Dec: "if it makes the same money with a higher win rate and lower drawdown, it's a better technique") money within 5% of the control on both with a higher
win rate and a shallower worst stretch. Then: the 84 real trades of 15-31 Dec (live and demo bar logs) as the unseen check, and an independent check before any demo change.

## Addendum, 1 Jan 2027 12:50 UTC (written after the first run and the fill-strictness check; so this variant is FOUND BY LOOKING, and is labelled so)
The first run's gain does not survive a strict fill (limit counted only if traded 3 points through: LM 20/20 +0.4 a trade against control +0.9). The split of LM 20/20
shows why: trades filled on the pullback average -0.7; trades where price did NOT pull back and the book entered at market 20 minutes later average +3.4.
So the advantage is a CONFIRMATION, not a better price: a setup that holds for 20 minutes is the good one. New variant, needs no limit fill:
  H k/W : wait W minutes (10, 20, 30); enter at market then ONLY IF price never traded k points (10, 15, 20, 30) against the signal close during the wait
          and is not more than 25 points beyond it in the trade's direction. Otherwise no trade. Exit unchanged.
Same TRAIN/TEST and pass rule. Because it was found by looking, it also has to hold on: each year, cash and non-cash hours, the neighbouring k and W, and the
real trades of 15-31 Dec (unseen), and go through the independent check before any demo change.
