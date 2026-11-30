"""Doc 301 first look (2025 train / 2026 test, the order flow on disk so far): exits first, then entries. IG US Tech 100 cost 0.87bp."""
import sys, os, glob, itertools, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; import ad_flow as AF, register
m = pd.concat([pd.read_csv(f, index_col=0) for f in sorted(glob.glob("data_alpaca/flow/QQQ_*.csv.gz"))]); m.index = pd.to_datetime(m.index, utc=True, format="ISO8601"); m = m.sort_index()
b = AF.flow_bars(m); X = AF.context(b); B = b[["open", "high", "low", "close", "vol"]]; inst = Instrument("QQQ", "XNYS", spread_bp=0.87)
def run(lo, hi, **kw):
    k = (B.index >= lo) & (B.index < hi); R = Engine(B[k], inst, AF.ADFlow(X[k], **kw), 100000, 4.0).run(); T = R["trades"]
    if len(T) < 5: return dict(n=len(T), bp=np.nan, t=np.nan, win=np.nan)
    r = (T.exit / T.entry - 1) * T.side * 1e4 - 0.87
    return dict(n=len(T), bp=round(r.mean(), 2), t=round(r.mean() / r.std() * math.sqrt(len(r)), 2), win=round((r > 0).mean(), 2))
TR, TE = ("2025-01-01", "2026-01-01"), ("2026-01-01", "2026-12-31")
rows = []
for st, be, tr in itertools.product((1.5, 2.0, 3.0), (0, 1.0), (0, 1.0)):
    kw = dict(paths=("any",), regime=False, stop=st, be=be, trail=tr); a = run(*TR, **kw); rows.append(dict(stage="exit", **{k: str(v) for k, v in kw.items()}, **a)); print(rows[-1], flush=True)
E = pd.DataFrame(rows); bestx = E.sort_values("t", ascending=False).iloc[0]; ex = dict(stop=float(bestx.stop), be=float(bestx.be), trail=float(bestx.trail)); print("EXITS chosen on 2025:", ex, flush=True)
rows2 = []
for reg, rq, aq, paths in itertools.product((False, True), (70, 80, 90), (70, 80, 90), (("any",), ("breakout", "conviction"))):
    kw = dict(paths=paths, regime=reg, rq=rq, aq=aq, **ex); a = run(*TR, **kw); rows2.append(dict(regime=reg, rq=rq, aq=aq, paths="+".join(paths), **a))
N = pd.DataFrame(rows2).sort_values("t", ascending=False); pd.set_option("display.width", 250); print(N.head(10).to_string(index=False))
for _, r in N.head(3).iterrows():
    kw = dict(paths=tuple(r.paths.split("+")), regime=r.regime, rq=r.rq, aq=r.aq, **ex); a = run(*TE, **kw)
    print("TEST 2026:", kw, "->", a, flush=True)
    register.log(idea="AuclairsDad real-flow rebuild (first look)", variant=str(kw), market="US Tech 100 (QQQ flow)", data="Alpaca SIP trades, tick-signed", period="test 2026 Jan-Sep (train 2025)", costs="IG 0.87bp", trades=a["n"], t_month=a["t"], verdict="FIRST LOOK", doc="301", script="src/engine/ad_flow_firstlook.py")
pd.concat([E.assign(stage="exit"), N.assign(stage="entry")]).to_csv("runs/research/ad_flow_firstlook.csv", index=False)
