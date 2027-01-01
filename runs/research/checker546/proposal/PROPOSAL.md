# Proposal 546/547 - Coil engine: hold-confirmation entry and an every-signal log, DEMO ONLY
Why: docs 544, 546, 547. Later-entry versions of Coil beat the live rule in the backtest (2024-Nov 2026: plain 10-minute delay +2.1 points a trade against +0.9;
on the true-volume window Apr-Nov 2026 "wait 10 minutes, deal only if price never went 30 against and is not 25 beyond": 531 trades +4.85 against 758 trades +1.34,
both halves up, worst stretch -696 against -916). DK wants it run on real fills on demo beside the unchanged live book.
Spec (backtest: src/research/coil_entry.py mode LM with the limit leg removed, see src/research/coil_combo.py; rules runs/research/coil_combo/RULES.md):
 - flag IG_COIL_ENTRY=hold10, read ONLY when not LIVE (ENTRY = "" on live whatever the environment says). IG_COIL_TRACK=1 likewise.
 - a signal that would have been dealt ("taken") is instead stored in state["wait"] and logged "waiting 10 minutes (hold10)".
 - while waiting, later signals are logged "skipped: waiting on an earlier signal (hold10)" (the backtest holds the slot during the wait).
 - when the second completed 5-minute bar after the signal bar arrives: worst adverse = signal close minus the lowest low (long) / highest high minus signal close
   (short) over those two bars; run = side x (that bar's close - signal close). Deal at market through the ordinary open() if adverse < 30 and run <= 25 and the usual
   entry conditions still hold (no position, no unsettled exit, not the closed window, under 5 trades today, book day stop ok). Otherwise no trade. Either way clear the wait.
 - if a bar is missing during the wait or the decision bar is late: no trade.
 - every decision, and (TRACK) every setup's path 10 and 20 minutes later, is written to <OUT>/coil_hold_log.csv.
Files: proposal/ig_coil_engine_patched.py, proposal/coil_hold10.patch (against src/ig_coil_engine.py), proposal/ig-demo.yml.change.txt.
Claim to verify: with neither flag set (and always on LIVE) the engine is behaviourally identical to the original; with the flags it does what the spec says.
