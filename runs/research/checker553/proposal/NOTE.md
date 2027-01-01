# Proposal 553: noise momentum, demo-only early close (register S7)
File: proposal/ig_noise_engine.py (replaces src/ig_noise_engine.py). Diff: proposal/patch.diff.
Intent: with IG_NOISE_CLOSE_EARLY=5 on DEMO only, an open end-of-day position is closed on the 5-minute bar ending 15:55 NY (cm-5; half days 12:55) instead of 16:00.
With the flag unset, or on LIVE whatever the flag, behaviour must be identical to the current file.
Evidence: runs/research/nm_close_early/ (RULES.md, run.py, out.txt): on 790 end-of-day trades 2016-26 the last 5 minutes moved -1.1 points against held positions (t -0.8; both halves negative), so leaving early costs nothing in the backtest; live cash-close fills were ~12.7 points worse than modelled (doc 548, 13 trades).
Planned workflow line (ig-demo.yml only): IG_NOISE_CLOSE_EARLY: "5"
