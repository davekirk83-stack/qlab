"""Doc 293: retest the failed US-index day-trading ideas in the engine, with the improvement menu.
Per strategy x market: grid (filters x side x exits) run on TRAIN 2016-2022; best train variant by monthly t (must be > 0) is then run on
the full 2016 - Nov 2026 period and judged by the pass marks (variants = grid size). Every grid cell is logged to the register."""
import sys, os, math, itertools, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; import intraday_set as S, gates, register
COST = {"QQQ": ("US Tech 100", 0.87), "SPY": ("US500", 1.2)}
def bars(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
    return x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
def daily_ret(R):
    d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return d.pct_change().dropna()
def mt(r):
    mo = r.groupby(r.index.to_period("M")).sum(); return mo.mean() / mo.std() * math.sqrt(len(mo)) if mo.std() > 0 else 0.0
if __name__ == "__main__":
    names = sys.argv[1:] or list(S.STRATS)
    out = []
    for sym, (mkt, sp) in COST.items():
        x5 = bars(sym); eng0 = Engine(x5, Instrument(sym, "XNYS", spread_bp=sp), S.Base(None), 100000, 4.0)
        x5c = eng0.b[["open", "high", "low", "close", "vol"]]; C = S.daily_context(x5c); tr = x5c[x5c.index < "2023-01-01"]
        for name in names:
            if f"{sym}:{name}" in os.environ.get("SKIP", "").split(","): continue
            cls = S.STRATS[name]; grid = list(itertools.product(("none", "trend", "brake", "calm"), ("both", "long"), cls.exits)); res = []
            for f, sd, ex in grid:
                R = Engine(tr, Instrument(sym, "XNYS", spread_bp=sp), cls(C, filt=f, side=sd, exit=ex), 100000, 4.0).run(); r = daily_ret(R)
                t = mt(r); ann = (1 + r).prod() ** (252 / max(len(r), 1)) - 1; res.append((t, f, sd, ex, len(R["trades"]), ann))
                register.log(idea=name, variant=f"filt={f} side={sd} exit={ex}", market=mkt, data="Alpaca SIP 1m->5m", period="train 2016-2022", costs=f"IG spread {sp}bp",
                             trades=len(R["trades"]), annual=round(ann, 4), t_month=round(t, 2), verdict="TRAIN", doc="293", script="src/engine/retest_intraday.py")
            res.sort(reverse=True); t, f, sd, ex, n, ann = res[0]
            base = [z for z in res if z[1:4] == ("none", "both", cls.exits[0])][0]
            if t <= 0:
                out.append(dict(strategy=name, market=mkt, best=f"{f}/{sd}/{ex}", train_t=round(t, 2), base_train_t=round(base[0], 2), verdict="FAIL (nothing positive on train)")); print(out[-1], flush=True)
                register.log(idea=name, variant="best of grid", market=mkt, period="2016-2026", verdict="FAIL", reason="no variant positive on train", doc="293"); continue
            R = Engine(x5c, Instrument(sym, "XNYS", spread_bp=sp), cls(C, filt=f, side=sd, exit=ex), 100000, 4.0).run(); r = daily_ret(R)
            g = gates.evaluate(r, len(R["trades"]), len(grid) * 2)
            out.append(dict(strategy=name, market=mkt, best=f"{f}/{sd}/{ex}", base_train_t=round(base[0], 2), train_t=round(t, 2), verdict="PASS" if g["passed"] else "FAIL",
                            **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "trades")},
                            failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
            print(out[-1], flush=True)
            register.log(idea=name, variant=f"best: filt={f} side={sd} exit={ex}", market=mkt, data="Alpaca SIP 1m->5m", period="2016-2026", costs=f"IG spread {sp}bp",
                         trades=g["trades"], annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", reason=out[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_intraday.py")
    pd.set_option("display.width", 280); O = pd.DataFrame(out); print(O.to_string(index=False)); O.to_csv(f"runs/research/retest_intraday_{os.environ.get('TAG', 'all')}.csv", index=False)
