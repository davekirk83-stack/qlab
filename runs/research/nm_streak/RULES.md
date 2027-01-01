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
