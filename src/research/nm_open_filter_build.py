"""Doc 519 - BUILD on 2016-22 only, then ONE judged run on 2023-26: noise momentum does not take a trade AGAINST a decisive first five minutes.
From the map (src/research/map_nm_by_open.py): days whose first trade went against a decisive open (strength over 0.5) lost 7bp a day in both periods,
against +11.6bp when it agreed. Strength = |09:34 close - 09:30 open| / 14-day average first-candle range (known at 09:35; first decision is 10:00).
RULE FAMILY (fixed before running): on days with strength over THR, entries on the side opposite to the first five minutes are not taken
  THR in 0.5, 0.8;  WINDOW: all day / only decisions up to 12:00 New York.   Four versions + the book as it is.
  A blocked reversal still closes the position held (the book's own stop would have closed it).
FIT: the version with the best Sharpe on 2016-22 is frozen (file runs/research/maps/nm_open_filter_frozen.txt), then run once on 2023-Nov 2026.
PASS MARKS on 2023-26 (set now): return a year above the unfiltered book's AND worst fall no deeper AND Sharpe higher. Anything less = no change.
Engine and costs as the calibrated book (QQQ 1-minute, 0.87bp, band + VWAP stop, 100% notional)."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src/engine"); sys.path.insert(0, "src/engine/strategies")
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True); P = precompute(x)
ny = x.tz_convert("America/New_York").between_time("09:30", "09:34"); g = ny.groupby(ny.index.normalize().tz_localize(None)); F = pd.DataFrame(dict(o=g.open.first(), c=g.close.last(), h=g.high.max(), l=g.low.min(), n=g.close.count())); F = F[F.n >= 4]
F["usual"] = (F.h - F.l).shift(1).rolling(14).mean(); F["strength"] = (F.c - F.o).abs() / F.usual; F["dir"] = np.sign(F.c - F.o); ST = F.strength.to_dict(); DR = F["dir"].to_dict()
class NMF(NoiseMomo):
    def __init__(self, P, thr=None, until=None, **k): super().__init__(P, **k); self.thr, self.until = thr, until
    def on_session_start(self, c):
        super().on_session_start(c); d = c.t.tz_convert("America/New_York").normalize().tz_localize(None); s = ST.get(d, np.nan); self.block = -DR.get(d, 0) if (self.thr is not None and s == s and s > self.thr) else 0
    def on_bar(self, c):
        if self.block == 0: return super().on_bar(c)
        t = c.t.tz_convert("America/New_York"); m = t.hour * 60 + t.minute
        if self.until is not None and m > self.until: return super().on_bar(c)
        orig = c.place; blk = self.block; c.place = lambda o, *a, **k: None if getattr(o, "side", 0) == blk else orig(o, *a, **k)
        try: super().on_bar(c)
        finally: c.place = orig
def run(a, b, **kw):
    xs = x[(x.index >= a) & (x.index < b)]; R = Engine(xs, Instrument("QQQ", "XNYS", spread_bp=0.87), NMF(P, stop="vwap", sizing="base", **kw), 100000, 4.0).run(); d = R["curve"].resample("1D").last().dropna(); dr = d.pct_change().dropna(); yrs = (d.index[-1] - d.index[0]).days / 365.25
    return dict(cagr=(d.iloc[-1] / d.iloc[0]) ** (1 / yrs) - 1, sharpe=dr.mean() / dr.std() * math.sqrt(252), dd=(d / d.cummax() - 1).min(), n=len(R["trades"]), yr=(dr.groupby(dr.index.year).sum() * 100).round(1).to_dict()), dr
def show(lab, s): print(f"  {lab:34s} {s['cagr']:+.1%} a year | Sharpe {s['sharpe']:.2f} | worst fall {s['dd']:.1%} | trades {s['n']} | by year {s['yr']}", flush=True)
V = {"as it is": {}, "THR 0.5, all day": dict(thr=0.5), "THR 0.5, to 12:00": dict(thr=0.5, until=720), "THR 0.8, all day": dict(thr=0.8), "THR 0.8, to 12:00": dict(thr=0.8, until=720)}
mode = sys.argv[1]
if mode == "build":
    print("BUILD 2016-2022"); res = {}
    for k, kw in V.items(): res[k], _ = run("2016-01-01", "2023-01-01", **kw); show(k, res[k])
    best = max([k for k in V if k != "as it is"], key=lambda k: res[k]["sharpe"]); open("runs/research/maps/nm_open_filter_frozen.txt", "w").write(best); print("FROZEN:", best, "| beats the book on 2016-22:", res[best]["sharpe"] > res["as it is"]["sharpe"])
else:
    best = open("runs/research/maps/nm_open_filter_frozen.txt").read().strip(); print(f"JUDGED 2023 - Nov 2026, frozen: {best}"); b, d0 = run("2023-01-01", "2027-01-01"); f, d1 = run("2023-01-01", "2027-01-01", **V[best]); show("as it is", b); show(best, f)
    diff = (d1 - d0).dropna(); mo = diff.groupby(diff.index.to_period("M")).sum(); print(f"  difference: {diff.sum() * 100:+.1f}% over the period; days changed {(diff.abs() > 1e-9).sum()}; of those better {(diff > 1e-9).sum()}; monthly t {mo.mean() / mo.std() * len(mo) ** .5:+.2f}")
    print("  PASS:", f["cagr"] > b["cagr"] and f["dd"] >= b["dd"] and f["sharpe"] > b["sharpe"]); pd.DataFrame(dict(book=d0, filtered=d1)).to_csv("runs/research/maps/nm_open_filter_judged_daily.csv")
