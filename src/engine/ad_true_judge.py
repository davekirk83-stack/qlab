"""Doc 301: judge the two true-flow configs found on Apr-Nov 2026 with HIS exit stack fixed in advance, now including March 2026
(new, untouched). Monthly breakdown in NQ points per trade (net of ~2.5 pt IG spread)."""
import sys, os, glob, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; import ad_flow as AF, register
fs = sorted(f for f in glob.glob("data_nq_cache/nq_true_delta_5m*.csv.gz") if "partial" not in f)
t = pd.concat([pd.read_csv(f, index_col=0) for f in fs]); t.index = pd.to_datetime(t.index, utc=True, format="ISO8601"); t = t[~t.index.duplicated()].sort_index()
t["share"] = (t.buy - t.sell) / t.vol.replace(0, np.nan); X = AF.context(t); B = t[["open", "high", "low", "close", "vol"]]
print("bars", len(t), t.index[0], t.index[-1], flush=True)
EX = dict(stop=3.0, be=1.0, trail=1.0, target=9.0, hold=36)
for name, kw in (("A: range70/flow90", dict(rq=70, aq=90, loc=0.6)), ("B: range80/flow80/close30", dict(rq=80, aq=80, loc=0.7))):
    R = Engine(B, Instrument("NQ", "XNYS", spread_bp=1.1), AF.ADFlow(X, paths=("any",), regime=False, **kw, **EX), 100000, 4.0).run(); T = R["trades"]
    T["pts"] = (T.exit - T.entry) * T.side - 2.5; T["m"] = pd.to_datetime(T.entry_t).dt.strftime("%Y-%m")
    mo = T.groupby("m").pts.agg(["count", "mean", "sum"]).round(1)
    print(f"\n{name}: {len(T)} trades, {T.pts.mean():+.2f} pts/trade, t {T.pts.mean()/T.pts.std()*math.sqrt(len(T)):.2f}, win {(T.pts>0).mean():.0%}, months positive {(mo['sum']>0).sum()}/{len(mo)}")
    print(mo.to_string())
    T.to_csv(f"runs/research/ad_true_judge_{name[0]}.csv")
    register.log(idea="AuclairsDad rebuild on TRUE CME flow", variant=f"{name} his exit stack (fixed)", market="NQ (Databento)", period=f"{t.index[0].date()}..{t.index[-1].date()}", costs="2.5 pt spread", trades=len(T), t_month=round(T.pts.mean()/T.pts.std()*math.sqrt(len(T)), 2), verdict="EVIDENCE", doc="301", script="src/engine/ad_true_judge.py")
