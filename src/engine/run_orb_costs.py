"""ORB on QQQ 5-min with IG US Tech 100 costs: spread as bp of price (IG NQ 1 pt at ~28,600 = 0.35 bp; 2.5 pts = 0.87 bp).
Also the 'make it work' cost filters: skip when the stop is under k x the round-trip cost."""
import sys, os, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies"))
from core import Engine, Instrument, Order; from orb import ORB
x = pd.read_csv("data_alpaca/QQQ_5m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
class ORBf(ORB):
    def __init__(self, min_stop_bp=0.0, **kw): super().__init__(**kw); self.ms = min_stop_bp
    def on_bar(self, c):
        if self.done: return
        o, h, l, cl = c.bar()
        if c.session_bar == 0: self.o = o
        self.hi, self.lo = max(self.hi, h), min(self.lo, l)
        if c.session_bar == self.k - 1:
            self.done = True
            side, stop = (1, self.lo) if cl > self.o else (-1, self.hi) if cl < self.o else (0, 0)
            if side == 0 or abs(cl - stop) / cl * 1e4 < self.ms: return
            c.place(Order(side, "market", stop=stop, target_R=self.tR, risk_frac=self.rf, tag="ORB"))
for sp in (0.0, 0.35, 0.87):
    for ms in (0, 10, 20, 30):
        R = Engine(x, Instrument("NQ-proxy", "XNYS", spread_bp=sp), ORBf(ms, or_minutes=5, target_R=10, risk_frac=0.01, bar_minutes=5), 25000, 4.0).run(); s = R["stats"]
        print(f"spread {sp:.2f}bp  min stop {ms:>2}bp | n {s['n']:4d}  R/trade {s['avg_R']:+.3f}  cost/R {s['avg_cost_R']:.3f}  t_month {s['t_month']:+.2f}  halves {s['R_h1']:+.3f}/{s['R_h2']:+.3f}  yrs+ {s['years_pos']}  CAGR {s['cagr']:+.1%}  maxDD {s['max_dd']:.1%}", flush=True)
