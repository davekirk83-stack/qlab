# Noise momentum: how often to check - rules before the run, 2 Jan 2027 (lead from register 017: the move continues straight after the 30-minute check)

Engine: the live rule (src/engine/strategies/noise_momo.py, stop "vwap", 100% notional, 3% brake, IG 0.87bp spread), QQQ 1-minute 2016-Nov 2026 on 5-minute bars.
Versions (entry check every E minutes, stop check every S minutes, first decision 10:00, none after 15:30 as live):
 B0 E30/S30 (live) ; A E15/S15 ; B E15/S30 (faster entries only) ; C E30/S15 (faster stops only) ; D E10/S10 ; E E60/S60 (slower, as a control).
Published source uses 30 minutes "to mitigate overtrading"; its 2026 note uses 15 minutes on an ATR model.
Reported: trades, per-trade bp, annual, Sharpe, worst month, max drawdown, halves, hold-out May 2024 on, and the result at DOUBLE spread (more trades pay more).
To demo if: annual and Sharpe above live overall and in both halves, max drawdown not worse by more than a tenth, and still above live at double spread.
