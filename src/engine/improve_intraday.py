"""Doc 295: improve the near-miss day trades. Choice on train 2016-2022, judged 2016-2026, variants counted.
NM US500: band width vm {1.0, 1.25} x volatility gate {none, high (yesterday's 14-day vol above its 1-year median - the paper finds the edge
concentrates on volatile days)}; brake on. WVB US500 / Russell 2000: k {0.3, 0.5, 0.7} x filt {none, trend, calm}."""
import sys, os, itertools, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; import intraday_set as S, gates, register, retest_intraday as RI
class NMgate(NoiseMomo):
    def __init__(self, P, gate="none", **kw):
        super().__init__(P, **kw); self.gate = gate; dv = P["dvol"]; self.hi = dv > dv.rolling(250, min_periods=120).median()
    def on_session_start(self, c):
        super().on_session_start(c); d = c.t.tz_convert("America/New_York").normalize().tz_localize(None)
        if self.gate == "high" and not bool(self.hi.get(d, False)): self.ok = False
def load(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0); return P, x5
def judge(name, mkt, grid, mk, x5, inst, extra=""):
    res = []
    for v in grid:
        R = Engine(x5[x5.index < "2023-01-01"], inst, mk(v), 100000, 4.0).run(); r = RI.daily_ret(R); res.append((RI.mt(r), v))
        register.log(idea=name, variant=str(v), market=mkt, period="train 2016-2022", costs=f"IG {inst.spread_bp}bp", trades=len(R["trades"]), t_month=round(res[-1][0], 2), verdict="TRAIN", doc="295", script="src/engine/improve_intraday.py")
    res.sort(key=lambda z: -z[0]); t, v = res[0]
    R = Engine(x5, inst, mk(v), 100000, 4.0).run(); r = RI.daily_ret(R); g = gates.evaluate(r, len(R["trades"]), len(grid))
    row = dict(idea=name, market=mkt, best=str(v), train_t=round(t, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"],
               t_month=g["t_month"], t_needed=g["t_needed"], trades=g["trades"], verdict="PASS" if g["passed"] else "FAIL", failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k]))
    register.log(idea=name, variant=f"best: {v}", market=mkt, period="2016-2026", trades=g["trades"], annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=row["verdict"], reason=row["failed"] or "all gates", doc="295", script="src/engine/improve_intraday.py")
    r.to_frame(name).to_csv(f"runs/research/improve_{name.replace(' ', '_')}_{mkt.replace(' ', '_')}.csv"); print(row, flush=True); return row
rows = []
P, x5 = load("SPY"); inst = Instrument("SPY", "XNYS", spread_bp=1.2)
rows.append(judge("NM gated", "US500", list(itertools.product((1.0, 1.25), ("none", "high"))), lambda v: NMgate(P, gate=v[1], vm=v[0], stop="vwap", sizing="base", brake=True), x5, inst))
for sym, mkt, sp in (("SPY", "US500", 1.2), ("IWM", "Russell 2000", 1.3)):
    if sym != "SPY": P, x5 = load(sym)
    inst = Instrument(sym, "XNYS", spread_bp=sp); e0 = Engine(x5, inst, S.Base(None)); xc = e0.b[["open", "high", "low", "close", "vol"]]; C = S.daily_context(xc)
    class W(S.WVB): pass
    rows.append(judge("WVB tuned", mkt, list(itertools.product((0.3, 0.5, 0.7), ("none", "trend", "calm"))),
                      lambda v: S.WVB(C, filt=v[1], side="both", exit="base", k=v[0]), xc, inst))
pd.DataFrame(rows).to_csv("runs/research/improve_intraday.csv", index=False); print(pd.DataFrame(rows).to_string(index=False))
