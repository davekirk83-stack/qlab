"""Doc 287 make-it-work stage for the opening range breakout on IG US indices (proxies: QQQ -> US Tech 100, SPY -> US500,
IWM -> Russell 2000; 1-minute Alpaca SIP data, complete). Costs as IG round-trip spread incl. slippage, conservative:
US Tech 100 2.5 pts (~0.87 bp), US500 1.2 bp, Russell 1.5 bp. No commission, no overnight (flat by the close).
Protocol: the grid is fixed in advance; variants are chosen on TRAIN = 2016-2022 only; the chosen rule is judged once on
HOLD-OUT = 2023-01-01 .. 2026-11-27. Results in R per trade, monthly t, years positive, CAGR / max drawdown at 1% risk, 4x cap.
Variants (all pre-declared):
  or      opening range length: 5, 15, 30 minutes
  exit    10R target + EOD (paper) | EOD only | trail: stop to breakeven at +1R then trail 1R
  filt    none | range >= 0.10 x 14-day ATR (skip noise) | range <= 0.25 x ATR (skip exhausted opens) | gap agrees with direction
  side    both | long only"""
import sys, os, math, itertools, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import Engine, Instrument, Order, stats
COST = {"QQQ": 0.87, "SPY": 1.2, "IWM": 1.5}
def load(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True); return x
def daily_atr(x):
    ny = x.tz_convert("America/New_York"); hm = ny.index.hour * 60 + ny.index.minute; r = ny[(hm >= 570) & (hm < 960)]
    d = r.groupby(r.index.normalize()).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    tr = np.maximum(d.h - d.l, np.maximum((d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()))
    d["atr"] = tr.rolling(14).mean().shift(1); d["pc"] = d.c.shift(1); d.index = d.index.tz_localize(None).date; return d
class ORBX:
    def __init__(self, D, or_min=5, exit="paper", filt="none", side="both"):
        self.D, self.k, self.exit, self.filt, self.sidem = D, or_min, exit, filt, side
    def on_session_start(self, c):
        self.hi, self.lo, self.o = -math.inf, math.inf, None; self.done = False; self.be = False
        dd = c.t.tz_convert("America/New_York").date(); row = self.D.loc[dd] if dd in self.D.index else None
        self.atr = row.atr if row is not None else math.nan; self.pc = row.pc if row is not None else math.nan
    def on_bar(self, c):
        o, h, l, cl = c.bar(); p = c.position
        if p is not None and self.exit == "trail":
            r = p.risk_pts
            if p.side > 0:
                if cl >= p.entry + r: c.move_stop(max(p.stop, cl - r, p.entry))
            else:
                if cl <= p.entry - r: c.move_stop(min(p.stop, cl + r, p.entry))
        if self.done: return
        if c.session_bar == 0: self.o = o
        self.hi, self.lo = max(self.hi, h), min(self.lo, l)
        if c.session_bar == self.k - 1:
            self.done = True
            side = 1 if cl > self.o else -1 if cl < self.o else 0
            if side == 0 or (self.sidem == "long" and side < 0): return
            rng = self.hi - self.lo
            if self.filt == "min_atr" and not (rng >= 0.10 * self.atr): return
            if self.filt == "max_atr" and not (rng <= 0.25 * self.atr): return
            if self.filt == "gap" and not (np.sign(self.o - self.pc) == side): return
            stop = self.lo if side > 0 else self.hi
            c.place(Order(side, "market", stop=stop, target_R=10.0 if self.exit == "paper" else math.nan, risk_frac=0.01, tag="ORB"))
def run(sym, x, D, **kw):
    R = Engine(x, Instrument(sym, "XNYS", spread_bp=COST[sym]), ORBX(D, **kw), 25000, 4.0).run(); return R
if __name__ == "__main__":
    syms = sys.argv[1:] or ["QQQ", "SPY", "IWM"]; rows = []
    for sym in syms:
        x = load(sym); D = daily_atr(x); tr = x[x.index < "2023-01-01"]
        for orm, ex, fl, sd in itertools.product((5, 15, 30), ("paper", "eod", "trail"), ("none", "min_atr", "max_atr", "gap"), ("both", "long")):
            s = run(sym, tr, D, or_min=orm, exit=ex, filt=fl, side=sd)["stats"]
            rows.append(dict(sym=sym, or_min=orm, exit=ex, filt=fl, side=sd, **{k: s.get(k) for k in ("n", "avg_R", "t_month", "R_h1", "R_h2", "years_pos", "cagr", "max_dd")}))
            print(rows[-1], flush=True)
    G = pd.DataFrame(rows); G.to_csv("runs/research/orb_train_grid.csv", index=False)
