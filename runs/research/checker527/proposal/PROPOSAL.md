# Proposal 527 (NOT applied): size the live noise-momentum book above IG's minimum stake
DK 29 Dec 18:14 Barbados: "Find ways to make me money. You decide." (doc 526). Risk/size decisions delegated to Claude 22 Nov. DK's 30 Nov approval put
noise momentum live "at minimum stake". CAP-021 limits unchanged: 5x exposure, -4% account day stop, floor (books stop at about 300 pounds).
Account 395.38; intraday sub-book equity 433.5; US Tech 100 about 28,100.

NOW: size = max(min 0.01, floor(book equity / price, 0.01)) = 0.01 a point = about 280 pounds of index = 0.7x the account.
PROPOSED: a config key "noise_x" (target notional as a multiple of book equity), set to 1.5:
  size = max(0.01, floor(book equity x noise_x / price, 0.01))  -> 0.02 a point today (about 560 pounds = 1.4x the account); 0.03 only from about 560 of equity.
  The 5x exposure cap (ig_book.cap) and the account day stop apply as now.
  Disaster stop stays 1.5% of price (0.02 a point: about 8.4 pounds = 2.1% of the account, a hair over the 2% risk-per-trade rule) - OR is capped so
  the disaster loss is at most 2% of the pot. Checker to say which.
EVIDENCE (src/research/map_nm_by_open.py reproduces doc 288 exactly: QQQ 1-minute 2016-Nov 2026, IG cost, 10.9% a year at 1x, Sharpe 1.25):
  0.7x (now):  +7.7% a year 2016-26, +8.7% 2023-26; worst fall -6.7%;  about 30-34 pounds a year on 395
  1.4x (0.02): +16.2% / +17.8%; worst fall -11.9%; worst day at 1x was -6.18% (so -8.6% unprotected; the account day stop is -4%); about 64-70 pounds a year
  2.1x (0.03): +25.6% / +27.2%; worst fall -17.5%; 9 day-stop days in 11 years
LIVE RECORD so far (runs/ig_live/noise_trades.csv): 10 trades 1-22 Dec at 0.01, -0.27 pounds; largest loss -171.9 points.
PATCH: noise_size.patch in this folder (src/ig_noise_engine.py open(); reads noise_x via live_limits; default 1.0 = today's behaviour).
