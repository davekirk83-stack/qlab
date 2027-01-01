# Noise momentum: short mean-reversion "streak" as an entry-timing overlay - rules before the run, 1 Jan 2027 (late)

Source: Concretum, "Improving Performance with Fast Alphas" (2026): a streak-based mean-reversion signal on 5-minute SPY bars, not profitable alone, improves an
intraday trend strategy when used to time execution. Their exact rules are behind a paywall, so this is my own construction, declared in full.

Data: QQQ 1-minute 2016-Nov 2026; the live rule's backtest entries (runs/research/nm_exit_fixes_base_trades.csv, 2,372 trades, entry at a 30-minute check).
Streak at entry = number of consecutive 5-minute bars, ending at the entry bar, that closed in the trade's direction (close > previous close for a long).
Map: for streak 0,1,2,3,4,5+, the signed move (bp, in the trade's direction) over the next 5, 10 and 15 minutes after the entry price.
A negative mean after long streaks = price tends to come back, so waiting is cheaper.
Overlay tested: if streak >= K (K = 3,4,5), delay the entry by D minutes (D = 5,10,15); gain per trade = -(signed move over D) on delayed trades; no
cancellation (the trade is always taken, just later), so nothing is lost by missing trades. 6 bp... no extra cost assumed (same one entry).
Build 2016-2020, judged 2021-2026. Pass: the same (K, D) cell gains > 0 with t >= 2 on delayed trades in both halves. Otherwise saved as a map only.

## Second run, 2 Jan 2027 00:10: the source's ACTUAL rule (DK 1 Jan 23:58: "you killed the first one without really trying to make it work I suspect")
He was right: the first run was my guess at the rule. The paper itself is public (Zarattini & Pagani, QuanTips #2, Feb 2026, concretumgroup.com PDF). Its rule:
- ENTRY: when the trend model signals, do not deal at once; wait for ONE 5-minute bar that closes against the trade (a down bar for a long), deal at its close.
- EXIT at a stop: do not close at once; wait for ONE 5-minute bar in the position's favour, close at its close. End-of-day exit unchanged.
- No maximum wait in the paper. Their result on SPY 2007-Jan 2026 with an ATR breakout base: net CAGR +2 points, Sharpe 0.86 -> 0.99.
Applied to OUR live rule's backtest trades (2,372; QQQ 5-minute; entries and stop/reverse exits at 30-minute checks). The position path is set by bands/TWAP, not
by fill prices, so only the fills move. Declared versions: wait cap none / 15 / 30 minutes (at the cap deal anyway); entries only, exits only, both.
A trade whose entry wait runs past its own exit time is not taken (its backtest result is forgone and counted).
Gain per trade in bp of price = entry improvement + exit improvement - forgone trades. Build 2016-20, judged 2021-26. Pass: gain > 0 with t >= 2 in both halves.
