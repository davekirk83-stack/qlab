"""Doc 287: fill-rule tests on hand-made bars. Run: python src/engine/test_core.py"""
import sys, os, math, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import Engine, Instrument, Order
def bars(rows, start="2024-03-05 14:30"):  # XNYS session 14:30-21:00 UTC (winter-ish: 5 Mar 2024 is EST -> 14:30 UTC)
    t = pd.date_range(start, periods=len(rows), freq="5min", tz="UTC"); return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=t)
class Once:
    def __init__(self, order, at=0): self.o, self.at, self.done = order, at, False
    def on_bar(self, c):
        if not self.done and c.session_bar == self.at: c.place(self.o); self.done = True
def run(rows, order, at=0, inst=None, **kw):
    e = Engine(bars(rows), inst or Instrument("X"), Once(order, at), equity0=10000, max_leverage=100, **kw); return e.run()["trades"]
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name)
# 1 market order fills at NEXT bar open, not the signal bar
T = run([[100, 101, 99, 100], [102, 103, 101, 102], [102, 102, 102, 102]], Order(1, "market", stop=90))
check("market fills next bar open", T.entry.iloc[0] == 102)
# 2 stop and target both inside one bar -> stop first
T = run([[100, 100, 100, 100], [100, 100, 100, 100], [100, 111, 89, 100]], Order(1, "market", stop=90, target=110))
check("same-bar stop+target -> stop", T.why.iloc[0] == "stop" and T.exit.iloc[0] == 90)
# 3 gap through the stop fills at the open (worse)
T = run([[100, 100, 100, 100], [100, 100, 100, 100], [85, 86, 84, 85]], Order(1, "market", stop=90))
check("gap through stop fills at open", T.exit.iloc[0] == 85)
# 4 stop entry gapped over fills at the open
T = run([[100, 100, 100, 100], [105, 106, 104, 105], [105, 105, 105, 105]], Order(1, "stop", level=101, stop=95))
check("gapped stop entry fills at open", T.entry.iloc[0] == 105)
# 5 limit touch is not a fill
T = run([[100, 100, 100, 100], [100, 100, 98, 99], [99, 99, 99, 99]], Order(1, "limit", level=98, stop=90))
check("limit touch not filled", len(T) == 0)
# 6 risk sizing: 1% of 10000 = 100 risk, stop 10 pts away -> size 10; stopped -> R = -1
T = run([[100, 100, 100, 100], [100, 100, 100, 100], [100, 100, 90, 95]], Order(1, "market", stop=90, risk_frac=0.01))
check("risk sizing and R=-1", abs(T["size"].iloc[0] - 10) < 1e-9 and abs(T.R.iloc[0] + 1) < 1e-9)
# 7 spread and commission charged both sides
T = run([[100, 100, 100, 100], [100, 100, 100, 100], [100, 100, 100, 100]], Order(1, "market", size=10), inst=Instrument("X", spread_pts=1.0, commission_per_unit=0.01))
check("spread+commission cost", abs(T.pnl.iloc[0] - (-(1.0 * 10) - 0.2)) < 1e-9)
# 8 end-of-day flatten at the session's last bar close (21:00 UTC close -> last 5-min bar 20:55)
rows = [[100, 100, 100, 100]] * 78; rows[-1] = [100, 100, 100, 104]
T = run(rows, Order(1, "market", stop=90))
check("EOD exit at last bar close", T.why.iloc[0] == "end of day" and T.exit.iloc[0] == 104)
# 9 bars outside the calendar session are dropped (pre-market bar at 13:00 UTC never trades)
T = run([[100, 100, 100, 100]] * 3, Order(1, "market", stop=90), at=0)
e = Engine(bars([[1, 1, 1, 1]] * 3, start="2024-03-05 13:00"), Instrument("X"), Once(Order(1, "market", stop=0.5)))
check("pre-market bars dropped", len(e.T) == 0)
print("ALL PASS" if ok else "SOME FAILED")
