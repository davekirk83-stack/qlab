"""Doc 293 batch C: crypto retest. Grid (filt x side x exits) chosen on BTC + ETH 2021-2023 at the perp-venue cost (10 bp round trip),
judged on all 10 coins 2021 - Oct 2026 as an equal-weight book (pass marks), plus the long-only best at Revolut X spot cost (28 bp)."""
import sys, os, math, itertools, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies")); sys.path.insert(0, os.path.join(os.path.dirname(here), "research"))
from core import Engine, Instrument; import crypto_set as CS, gates, register, dk_v2_all_charts as A
COINS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT")
def run(x, X, cls, cost, **kw):
    R = Engine(x, Instrument("C", "24/7", spread_bp=cost), cls(X, **kw), 100000, 3.0, flatten_eod=False).run()
    d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return d.pct_change().dropna(), len(R["trades"])
def mt(r):
    mo = r.groupby(r.index.to_period("M")).sum(); return mo.mean() / mo.std() * math.sqrt(len(mo)) if mo.std() > 0 else 0.0
if __name__ == "__main__":
    names = sys.argv[1:] or list(CS.CSTRATS); data = {}
    for s in COINS:
        x = A.coin(s)[["open", "high", "low", "close"]]; x.index = pd.to_datetime(x.index, utc=True); data[s] = (x, CS.ctx(x))
    rows = []
    for name in names:
        cls = CS.CSTRATS[name]; grid = list(itertools.product(("none", "trend", "calm"), ("both", "long"), cls.exits)); res = []
        for f, sd, ex in grid:
            rr = []
            for s in ("BTCUSDT", "ETHUSDT"):
                x, X = data[s]; k = x.index < "2024-01-01"; r, n = run(x[k], X[k], cls, 10.0, filt=f, side=sd, exit=ex); rr.append(r)
            r = pd.concat(rr, axis=1).fillna(0).mean(axis=1); t = mt(r); res.append((t, f, sd, ex))
            register.log(idea=f"crypto {name}", variant=f"filt={f} side={sd} exit={ex}", market="BTC+ETH", data="Binance 15m", period="train 2021-2023", costs="10bp rt (perp)", t_month=round(t, 2), verdict="TRAIN", doc="293", script="src/engine/retest_crypto.py")
        res.sort(reverse=True); t, f, sd, ex = res[0]
        for cost, lab, side_force in ((10.0, "perp 10bp", None), (28.0, "Revolut X spot 28bp, long only", "long")):
            if t <= 0 and side_force is None:
                rows.append(dict(strategy=name, cost=lab, best="-", train_t=round(t, 2), verdict="FAIL (nothing positive on train)")); print(rows[-1], flush=True)
                register.log(idea=f"crypto {name}", variant="best of grid", market="10 coins", verdict="FAIL", reason="no variant positive on train", doc="293"); break
            sd2 = side_force or sd; per = {}; ntr = 0
            for s in COINS:
                x, X = data[s]; r, n = run(x, X, cls, cost, filt=f, side=sd2, exit=ex); per[s] = r; ntr += n
            B = pd.concat(per, axis=1).fillna(0).mean(axis=1); g = gates.evaluate(B, ntr, len(grid) * 2)
            coins_pos = sum((1 + per[s]).prod() > 1 for s in COINS)
            rows.append(dict(strategy=name, cost=lab, best=f"{f}/{sd2}/{ex}", train_t=round(t, 2), verdict="PASS" if g["passed"] else "FAIL", coins_positive=f"{coins_pos}/10",
                             **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "trades")},
                             failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
            print(rows[-1], flush=True)
            register.log(idea=f"crypto {name}", variant=f"best: filt={f} side={sd2} exit={ex}", market="10-coin book", data="Binance 15m", period="2021-Oct 2026", costs=lab,
                         trades=ntr, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", reason=rows[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_crypto.py")
    pd.set_option("display.width", 280); O = pd.DataFrame(rows); O.to_csv("runs/research/retest_crypto.csv", index=False); print(O.to_string(index=False))
