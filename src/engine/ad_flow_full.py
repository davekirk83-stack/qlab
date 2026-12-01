"""Doc 301 full run: AuclairsDad layered system on real QQQ order flow 2016-2026 (IG US Tech 100 cost 0.87bp, 1% risk per trade).
Stage 0: trade-rate calibration (his 3-5/day). Stage 1: exits on the stage-0 entry (train 2016-2022). Stage 2: entry layers with the
chosen exits (train). Stage 3: the train-best entry judged on 2016-2026 with the pass marks (variants = all tried), hold-out = 2023-26."""
import sys, os, glob, itertools, math, json, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; import ad_flow as AF, gates, register
OUT = "runs/research/ad_flow_full"; os.makedirs(OUT, exist_ok=True)
cache = f"{OUT}/bars_ctx.pkl"
if os.path.exists(cache): b, X = pd.read_pickle(cache)
else:
    m = pd.concat([pd.read_csv(f, index_col=0) for f in sorted(glob.glob("data_alpaca/flow/QQQ_*.csv.gz"))]); m.index = pd.to_datetime(m.index, utc=True, format="ISO8601"); m = m.sort_index()
    b = AF.flow_bars(m); X = AF.context(b); pd.to_pickle((b, X), cache)
print("bars", len(b), b.index[0], b.index[-1], flush=True)
B = b[["open", "high", "low", "close", "vol"]]; inst = Instrument("QQQ", "XNYS", spread_bp=0.87)
TRN = ("2016-01-01", "2023-01-01")
def run(lo, hi, daily=False, **kw):
    k = (B.index >= lo) & (B.index < hi); R = Engine(B[k], inst, AF.ADFlow(X[k], **kw), 100000, 4.0).run(); T = R["trades"]
    days = max(1, pd.Index(B.index[k].tz_convert("America/New_York").date).nunique())
    if len(T) < 20: out = dict(n=len(T), per_day=round(len(T) / days, 2), bp=np.nan, t=np.nan, win=np.nan)
    else:
        r = (T.exit / T.entry - 1) * T.side * 1e4 - 0.87
        out = dict(n=len(T), per_day=round(len(T) / days, 2), bp=round(r.mean(), 2), t=round(r.mean() / r.std() * math.sqrt(len(r)), 2), win=round((r > 0).mean(), 2))
    if daily:
        d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return out, d.pct_change().dropna(), T
    return out
log = []; nvar = 0
def rec(stage, kw, a):
    global nvar; nvar += 1; log.append(dict(stage=stage, **{k: str(v) for k, v in kw.items()}, **a)); print(stage, kw, a, flush=True)
    register.log(idea="AuclairsDad real-flow rebuild", variant=f"{stage} {kw}", market="US Tech 100 (QQQ flow)", data="Alpaca SIP trades tick-signed", period="train 2016-2022", costs="IG 0.87bp", trades=a["n"], t_month=a["t"], verdict="TRAIN", doc="301", script="src/engine/ad_flow_full.py")
    pd.DataFrame(log).to_csv(f"{OUT}/grid.csv", index=False)
# stage 0: trade rate (plain trigger, no regime, base exits)
base_x = dict(stop=3.0, be=1.0, trail=1.0)
for rq, aq, loc in ((60, 60, 0.6), (70, 70, 0.6), (70, 70, 0.7), (80, 70, 0.6)):
    kw = dict(paths=("any",), regime=False, rq=rq, aq=aq, loc=loc, **base_x); rec("rate", kw, run(*TRN, **kw))
G = pd.DataFrame(log); G["gap"] = (G.per_day - 4).abs(); r0 = G.sort_values("gap").iloc[0]
ent0 = dict(paths=("any",), regime=False, rq=int(r0.rq), aq=int(r0.aq), loc=float(r0["loc"])); print("ENTRY nearest 4/day:", ent0, flush=True)
# stage 1: exits
for st, be, tr, tg, hd in itertools.product((1.5, 2.0, 3.0), (0, 1.0), (0, 1.0), (3.0, 9.0), (12, 36)):
    kw = dict(**ent0, stop=st, be=be, trail=tr, target=tg, hold=hd); rec("exit", kw, run(*TRN, **kw))
E = pd.DataFrame([l for l in log if l["stage"] == "exit"]); E["t"] = E.t.astype(float); bx = E.sort_values("t", ascending=False).iloc[0]
ex = dict(stop=float(bx.stop), be=float(bx.be), trail=float(bx.trail), target=float(bx.target), hold=int(bx.hold)); print("EXITS:", ex, flush=True)
# stage 2: entry layers
for reg, rq, aq, loc, paths in itertools.product((False, True), (60, 70, 80), (60, 70, 80, 90), (0.6, 0.7), (("any",), ("breakout", "conviction"))):
    kw = dict(paths=paths, regime=reg, rq=rq, aq=aq, loc=loc, **ex); a = run(*TRN, **kw)
    if a["per_day"] >= 0.5: rec("entry", kw, a)
N = pd.DataFrame([l for l in log if l["stage"] == "entry"]); N["t"] = N.t.astype(float); bn = N.sort_values("t", ascending=False).iloc[0]
best = dict(paths=tuple(eval(bn.paths)), regime=bn.regime == "True", rq=int(bn.rq), aq=int(bn.aq), loc=float(bn["loc"]), **ex); print("BEST on train:", best, flush=True)
# stage 3: judge
a, r, T = run("2016-01-01", "2026-12-31", daily=True, **best); g = gates.evaluate(r, len(T), nvar)
ho = run("2023-01-01", "2026-12-31", **best)
res = dict(best=str(best), variants=nvar, full=a, holdout_2023_26=ho, **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "passed")})
res["by_year_pct"] = (r.groupby(r.index.year).sum() * 100).round(1).to_dict(); print("JUDGED:", res, flush=True)
json.dump(res, open(f"{OUT}/verdict.json", "w"), indent=1, default=str); r.to_csv(f"{OUT}/best_daily.csv"); T.to_csv(f"{OUT}/best_trades.csv")
register.log(idea="AuclairsDad real-flow rebuild", variant=f"best {best}", market="US Tech 100 (QQQ flow)", period="2016-2026", trades=len(T), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="301", script="src/engine/ad_flow_full.py")
