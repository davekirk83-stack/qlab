# Doc 547 - Coil: later entry + volume gate together. Rules fixed 1 Jan 2027 14:00 UTC before the run
DK 1 Jan: "To me, coil is only one or two tweaks from succeas". Aim: find the version to run on demo beside the live book. Every version is saved in improvements/.
Window with true CME volume: 1 Apr - 20 Nov 2026 (data_nq_cache/nq_true_delta_5m.csv.gz), halves Apr-Jul / Aug-Nov; price path Dukascopy 1-minute; costs 1.2 / 2.2 points.
Signals: the live price-only Coil rule (as src/research/coil_delayed_gate.py). Exit unchanged (stop 50, trail arms +47, trails 27.5), from the fill.
Entry versions:  NOW = market at the next bar;  D10 = market 10 minutes later;  H30 = 10 minutes later only if price never traded 30 points against the signal close
and is not more than 25 beyond it;  H20 = the same with 20 points.
Gate versions:  none;  G = signal bar's volume at least 1.386 x its 20-bar average (doc 473's cut, fixed).  A gated-out or held-out signal frees the slot after the wait.
12 combinations, all reported. The demo version is the one with the most money after cost that is positive in both halves with a worst stretch no deeper than NOW;
ties go to the higher win rate. The cut 1.386 was found on this same window (doc 473), so the gate's in-sample figures are evidence, not proof; the unseen test is the
demo log. Entry-only versions on 2024-Nov 2026 are in runs/research/coil_entry/ (register 001-003).
