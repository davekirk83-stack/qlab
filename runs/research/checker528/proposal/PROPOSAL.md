# Proposal 528 (NOT applied): Score book from 1 to 2 minimum lots (1p -> 2p a point), loss limit in pounds unchanged
DK 29 Dec 18:14 Barbados: "Find ways to make me money. You decide." (doc 526); risk/size decisions delegated to Claude 22 Nov.
DK put Score live on 15 Dec at IG's minimum stake with its own loss limit of 15 pounds (config/live_pot.json).

LIVE FILL AUDIT (this is what prompted it; runs/ig_live/*_trades.csv, 15-29 Dec):
  Score: 33 trades, +566.6 points = +5.69 pounds, 73% won, average win +39.7 / loss -42.9 points, 18 trades a week; up on 6 of 10 trading days.
         Entry fill against the signal bar's close: +0.20 points adverse on average (spread 1.27). No measurable slippage problem.
  Coil:  43 trades, -295 points = -2.94 pounds, 49% won; entry slip +0.33 points; stop fills 0.56 points beyond the stop level on average.
  Noise momentum: 10 trades, -0.27 pounds; exits 8.5 points worse than the bar close on 9 trades (checker 527).
  So slippage is NOT the leak on Coil or Score (about 45p in total since 15 Dec). Doc 527's "the leak is the fills" was drawn from the 9 noise trades and
  is corrected: it applies to noise momentum's exits only.
THE CHANGE: config key "score_lots": 2 -> stake 0.02 a point (about 540 pounds of index, 1.4x the account) instead of 0.01. Patch: score_lots.patch
  (inert when the key is absent; ceiling 2). book_loss_limits_gbp.score stays 15 pounds, so the most the book can lose before it stops itself is the
  same number of pounds DK already accepted; at 2p it would stop after roughly half as many losing points. Coil and noise momentum unchanged.
WHY: it is the one live book that has made money (demo 33 trades +1.15 pounds; live 33 trades +5.69). Its long backtest is weak (doc: live-faithful
  rebuild +0.30 points a trade 2020-25, t 0.5; hold-out +1.4), so the case rests on a capped downside and a doubled upside, not on proof of edge.
  A typical loss at 2p is about 86p (0.2% of the pot); the 2% risk rule allows about 8 pounds.
