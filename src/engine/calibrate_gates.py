"""Doc 292: check the pass marks are achievable - known real edges must pass, known failures must fail. Logs every case to the register."""
import sys, os, math, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; from orb import ORB
import gates, register, numpy as np
def s3_trades(r):  # per-trade returns: consecutive non-zero days form one trade
    out, cur = [], None
    for v in r.values:
        if v != 0: cur = (cur or 0) + v
        elif cur is not None: out.append(cur); cur = None
    return out
X = pd.read_csv("runs/research/combined_book_daily.csv", index_col=0, parse_dates=True)
def eng_ret(sym, strat_fn, sp, five=True):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
    bars = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0) if five else x
    R = Engine(bars, Instrument(sym, "XNYS", spread_bp=sp), strat_fn(x), 100000, 4.0).run()
    d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return d.pct_change().dropna(), len(R["trades"])
cases = [  # (idea, variant, market, expected, returns-fn, variants tried, doc)
    ("noise momentum", "VWAP stop, 100%, 3% brake", "US Tech 100 (QQQ)", "pass", lambda: eng_ret("QQQ", lambda x: NoiseMomo(precompute(x), stop="vwap", sizing="base", brake=True), 0.87), 8, "288/290"),
    ("S3 dip", "RSI2<10, exit >5d mean", "US500 (SPY)", "pass", lambda: (X.S3[X.S3.index.dayofweek < 5], 128), 30, "280/289"),
    ("overnight fear", "RSI2<10 close -> next open", "US Tech 100 (QQQ)", "pass", lambda: (X.ONF[X.ONF.index.dayofweek < 5], 248), 12, "284/289"),
    ("noise momentum", "VWAP stop, 100%", "US500 (SPY)", "fail", lambda: eng_ret("SPY", lambda x: NoiseMomo(precompute(x), stop="vwap", sizing="base"), 1.2), 8, "288"),
    ("noise momentum", "VWAP stop, 100%", "Russell 2000 (IWM)", "fail", lambda: eng_ret("IWM", lambda x: NoiseMomo(precompute(x), stop="vwap", sizing="base"), 1.5), 8, "288"),
    ("ORB", "5-min, 10R, 1% risk", "US500 (SPY)", "fail", lambda: eng_ret("SPY", lambda x: ORB(5, 10.0, 0.01, 1), 1.2, five=False), 216, "288"),
    ("ORB", "5-min, 10R, 1% risk", "US Tech 100 (QQQ)", "weak", lambda: (X.ORB[X.ORB.index.dayofweek < 5], 2690), 216, "288"),
]
rows = []
for idea, var, mkt, exp, fn, nv, doc in cases:
    r, n = fn(); g = gates.evaluate(r, n, nv, trade_returns=s3_trades(r) if idea == "S3 dip" else (r[r != 0].values if idea == "overnight fear" else None),
                                       confirmed_elsewhere=(idea == "S3 dip"))   # S3 confirmed on Nasdaq/Wall St/Russell/Japan and US stocks (docs 280, 286)
    rows.append(dict(idea=idea, market=mkt, expected=exp, **g)); print(rows[-1], flush=True)
    register.log(idea=idea, variant=var, market=mkt, data="Alpaca SIP 1-min 2016-Nov 2026", period="2016-2026", costs="IG spread, flat nightly / funding",
                 trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL",
                 reason=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k]) or "all gates", doc=doc, script="src/engine/calibrate_gates.py")
pd.set_option("display.width", 260); print(pd.DataFrame(rows).drop(columns=["variants"]).to_string(index=False))
