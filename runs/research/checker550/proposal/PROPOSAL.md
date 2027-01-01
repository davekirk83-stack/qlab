# Proposal 550 - live IBS book: US 500 entry threshold IBS < 0.20 -> IBS < 0.10 (a small gain / loss reduction)
DK 1 Jan 2027: "Every small improvement / loss reduction gets us closer to profit"; 6 Dec: "if it makes the same money with a higher win rate and lower drawdown,
it's a better technique"; 18:56: "keep looking online for new ideas".
Source: Quantpedia 21-22 Dec 2026 re-audit of the Internal Bar Strength effect (original rule IBS < 0.10; long side survives 2013-26 out of sample).
Own test on the live rule in simplified form (src/research/ibs_trend.py, runs/research/ibs_trend/threshold.py; data_daily 2000-2026; buy the close when IBS < th,
sell the first close above the previous day's high, 5 days max; 2bp a round trip + 2bp a night):
  US 500  th 0.20 (live): 842 trades, +20.6bp, total +173.7% (2000-12 +63.4 / 2013-26 +110.4), +6.10% a year, worst fall -40.0%
          th 0.15       : 745 trades, +28.0bp, total +208.4% (+79.0 / +129.3), +7.60% a year, worst fall -33.1%
          th 0.10       : 622 trades, +32.0bp, total +199.1% (+70.6 / +128.5), +7.32% a year, worst fall -24.0%
          the 0.10-0.20 band on its own: 315 trades, -1.6bp (t -0.1), 2000-12 -15.0bp, 2013-26 +8.0bp
  US Tech 100  th 0.20 (live): +10.60% a year, worst fall -58.2%;  0.15: +11.35%, -53.7%;  0.10: +10.57%, -53.7%  (the 0.10-0.20 band still earns +27.5bp both halves)
  Wall Street: 0.15 best (+6.56% a year against +4.85% at 0.20).  Russell is already 0.10 (demo).
Proposed: US 500 -> 0.10 (one line, IBS_TH). US Tech 100 left at 0.20 unless the check finds 0.15 clearly better on the runner's own replay.
The simplified test leaves out what the live book also does: the staggered half-sale (doc 322), the add, the stop, the ibs_exception sizing on US Tech 100, the pot,
the 5x cap, the one-US-index rule and the index risk cap. The check should settle it on the runner's own replay.
