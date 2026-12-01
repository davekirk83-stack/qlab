"""Doc 301: the percentile-layer rebuild on TRUE CME NQ order flow (Databento trades with aggressor side, Apr-Nov 2026, data_nq_cache/
nq_true_delta_5m.csv.gz - bought 23 Nov with DK's free credit). Same layers/grid as ad_flow_full.py, both directions (follow / fade).
Short window (~7.7 months): choice on the first half, judged on the second half. IG US Tech 100 spread ~1 pt (~0.45bp at 22k)."""
import sys, os, itertools, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; import ad_flow as AF, register
t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0); t.index = pd.to_datetime(t.index, utc=True, format="ISO8601"); t = t.sort_index()
t["delta"] = t.buy - t.sell; t["share"] = t.delta / t.vol.replace(0, np.nan)
print("bars", len(t), t.index[0], t.index[-1], "buy share", round(t.buy.sum() / (t.buy.sum() + t.sell.sum()), 3), flush=True)
X = AF.context(t); B = t[["open", "high", "low", "close", "vol"]]; inst = Instrument("NQ", "XNYS", spread_bp=1.1)
mid = t.index[0] + (t.index[-1] - t.index[0]) / 2
def run(lo, hi, **kw):
    k = (B.index >= lo) & (B.index <= hi); R = Engine(B[k], inst, AF.ADFlow(X[k], **kw), 100000, 4.0).run(); T = R["trades"]
    if len(T) < 10: return dict(n=len(T), bp=np.nan, t=np.nan, win=np.nan, pts=np.nan)
    r = (T.exit / T.entry - 1) * T.side * 1e4 - 1.1; pts = ((T.exit - T.entry) * T.side).mean() - 2.5
    return dict(n=len(T), bp=round(r.mean(), 2), t=round(r.mean() / r.std() * math.sqrt(len(r)), 2), win=round((r > 0).mean(), 2), pts=round(pts, 2))
rows = []
for fade, reg, (rq, aq, loc), (st, be, tr, tg, hd) in itertools.product((False, True), (False, True), ((60, 60, 0.6), (70, 80, 0.6), (70, 90, 0.6), (80, 80, 0.7)),
        ((2.0, 1.0, 0.0, 3.0, 12), (3.0, 1.0, 1.0, 9.0, 36), (1.5, 0.0, 0.0, 2.0, 24))):
    if fade and reg: continue
    kw = dict(fade=fade, regime=reg, paths=("any",), rq=rq, aq=aq, loc=loc, stop=st, be=be, trail=tr, target=tg, hold=hd)
    a = run(t.index[0], mid, **kw); bb = run(mid, t.index[-1], **kw); rows.append(dict(**{k: str(v) for k, v in kw.items()}, **{f"h1_{k}": v for k, v in a.items()}, **{f"h2_{k}": v for k, v in bb.items()}))
    print(kw, "H1", a, "H2", bb, flush=True)
    register.log(idea="AuclairsDad rebuild on TRUE CME flow", variant=str(kw), market="NQ (Databento)", data="Databento GLBX trades aggressor side", period="Apr-Nov 2026 halves", costs="~1 pt spread", trades=a["n"], t_month=a["t"], verdict="TRAIN/TEST halves", doc="301", script="src/engine/ad_true_flow.py")
G = pd.DataFrame(rows); G.to_csv("runs/research/ad_true_flow.csv", index=False)
G["h1_t"] = G.h1_t.astype(float); best = G.sort_values("h1_t", ascending=False).head(5); pd.set_option("display.width", 300)
print(best[["fade", "regime", "rq", "aq", "loc", "stop", "be", "trail", "target", "hold", "h1_n", "h1_bp", "h1_t", "h1_pts", "h2_n", "h2_bp", "h2_t", "h2_pts"]].to_string(index=False))
