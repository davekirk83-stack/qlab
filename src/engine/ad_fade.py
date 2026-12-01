"""Doc 301: FLOW-SURGE FADE - AuclairsDad's 4th algo type (mean reversion where the surge exhausts). Same real-flow trigger as the rebuild
(big bar, one-sided QQQ flow, close at the extreme) but traded AGAINST the surge. Train 2016-2022, judged 2016-2026 (hold-out 2023-26)."""
import sys, os, itertools, math, json, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; import ad_flow as AF, gates, register
OUT = "runs/research/ad_flow_full"; b, X = pd.read_pickle(f"{OUT}/bars_ctx.pkl"); B = b[["open", "high", "low", "close", "vol"]]; inst = Instrument("QQQ", "XNYS", spread_bp=0.87)
def run(lo, hi, daily=False, **kw):
    k = (B.index >= lo) & (B.index < hi); R = Engine(B[k], inst, AF.ADFlow(X[k], fade=True, regime=False, paths=("any",), be=0, trail=0, **kw), 100000, 4.0).run(); T = R["trades"]
    r = (T.exit / T.entry - 1) * T.side * 1e4 - 0.87; days = pd.Index(B.index[k].tz_convert("America/New_York").date).nunique()
    out = dict(n=len(T), per_day=round(len(T) / days, 2), bp=round(r.mean(), 2), t=round(r.mean() / r.std() * math.sqrt(len(r)), 2), win=round((r > 0).mean(), 2))
    if daily: d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return out, d.pct_change().dropna(), T
    return out
rows = []
for (rq, aq, loc), st, tg, hd in itertools.product(((60, 60, 0.6), (70, 90, 0.6), (80, 80, 0.7)), (1.5, 3.0), (1.0, 2.0), (6, 24)):
    kw = dict(rq=rq, aq=aq, loc=loc, stop=st, target=tg, hold=hd); a = run("2016-01-01", "2023-01-01", **kw); rows.append(dict(**kw, **a)); print(kw, a, flush=True)
    register.log(idea="flow-surge fade (AD 4th type)", variant=str(kw), market="US Tech 100 (QQQ flow)", period="train 2016-2022", costs="IG 0.87bp", trades=a["n"], t_month=a["t"], verdict="TRAIN", doc="301", script="src/engine/ad_fade.py")
G = pd.DataFrame(rows).sort_values("t", ascending=False); G.to_csv(f"{OUT}/fade_grid.csv", index=False); pd.set_option("display.width", 250); print(G.head(6).to_string(index=False))
bk = G.iloc[0]; kw = dict(rq=int(bk.rq), aq=int(bk.aq), loc=float(bk["loc"]), stop=float(bk.stop), target=float(bk.target), hold=int(bk.hold))
a, r, T = run("2016-01-01", "2026-12-31", daily=True, **kw); g = gates.evaluate(r, len(T), len(rows)); ho = run("2023-01-01", "2026-12-31", **kw)
res = dict(best=kw, full=a, holdout_2023_26=ho, **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "passed")}, by_year=(r.groupby(r.index.year).sum() * 100).round(1).to_dict())
print("JUDGED:", res, flush=True); json.dump(res, open(f"{OUT}/fade_verdict.json", "w"), indent=1, default=str); r.to_csv(f"{OUT}/fade_daily.csv")
register.log(idea="flow-surge fade (AD 4th type)", variant=f"best {kw}", market="US Tech 100 (QQQ flow)", period="2016-2026", trades=len(T), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="301", script="src/engine/ad_fade.py")
