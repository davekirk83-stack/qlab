# 001-003 Coil entry versions (1 Jan 2027, doc 544)

Run any of them again:  python3 -B src/research/coil_entry.py     (all limit / limit-else-market / staggered versions)
                        python3 -B runs/research/coil_entry/hold.py   (hold-confirmation and plain-delay versions)
                        python3 -B runs/research/coil_entry/robust.py (strict-fill check)
Rules as fixed before the runs: runs/research/coil_entry/RULES.md. Every version's trades: runs/research/coil_entry/trades_*.csv. Output: out.txt, hold.txt, robust.txt.
Exit in every version is the live one (stop 50, trail arms +47, trails 27.5), measured from the fill. Costs 1.2 points cash hours, 2.2 otherwise.

Versions worth keeping (2024 - Nov 2026, live rule = 2,993 trades, +0.9 a trade, total +2,710, worst stretch -2,307):
  LM 20/20  limit 20 better for 20 min, else market unless run 25:  2,720 trades, +2.5, total +6,809, worst -1,259  (strict fill 1.5 pts: +1.4; 3 pts: +0.4)
  LM 15/10                                                           2,839 trades, +3.1, total +8,720, worst -1,850
  H 30/20   wait 20 min, enter only if never 30 against:             1,845 trades, +2.9, total +5,324, worst -892, every year up, 11/12 quarters
  H 20/20                                                            1,483 trades, +2.6, total +3,892, worst -744
  delay 10  enter 10 minutes later, no condition:                    2,949 trades, +2.1, total +6,124, worst -1,292, every year up, 11/12 quarters
Why not applied yet: the limit versions depend on being filled at the touch; the hold and delay versions were found by looking and their neighbours are uneven;
the 86 real trades of 15-31 Dec do not yet confirm a later entry. What would move one forward: the demo Coil book logging, for every signal, the price 10 and 20
minutes later and the worst price in between, so each version is scored on real signals without changing a trade.
