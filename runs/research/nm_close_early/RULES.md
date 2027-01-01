# Noise momentum: close five minutes before the cash close (register S7) - rules fixed before the run, 1 Jan 2027

Why: on 13 live trades the cash-close exits filled about 12.7 points worse than modelled, dealt at 21:00:01-03 UTC when IG's spread widens (doc 548).
Question: what are the last N minutes of the session worth to a position the live rule is still holding at the close?

Data: QQQ 1-minute 2016-Nov 2026 (data_alpaca/QQQ_1m.csv.gz); the live rule's own backtest trades (runs/research/nm_exit_fixes_base_trades.csv),
those with why == "end of day". For each, signed move (in bp of price, x side) from the 1-minute close at 15:55 / 15:50 / 15:45 / 15:58 NY to the 16:00 close.
Cost of leaving early = mean signed move (what the position would have earned). Converted to index points at the current US Tech 100 level.
Saving = the live fill shortfall at the cash close (12.7 points on the live sample; the modelled spread is already charged in the backtest).

Judged: leaving early is a gain if (saving - cost) > 0 in both halves (2016-20, 2021-26) and the cost is not significantly positive (t of the mean signed move).
Pre-stated weakness: the saving is from only a handful of live fills; whether an exit at 20:55 UTC fills at the modelled spread is an assumption that demo must test.
Saved in improvements/ whatever it shows. If a gain: env flag in src/ig_noise_engine.py, demo only, independent check first.
