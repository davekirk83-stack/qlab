"""Doc 288: the noise-momentum rule exactly as the IG runner can run it: 5-minute bars (resampled from 1-min), time-weighted
average price instead of VWAP (IG has no real volume), IG US Tech 100 spread. Compare with the 1-min / real-VWAP version."""
import sys, os, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
P = precompute(x)
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(subset=["open"])
def summ(R, lab):
    T, cv = R["trades"], R["curve"]; d = cv.resample("1D").last().dropna(); dr = d.pct_change().dropna(); yrs = (d.index[-1] - d.index[0]).days / 365.25
    mo = dr.groupby(dr.index.to_period("M")).sum(); yr = dr.groupby(dr.index.year).sum(); post = dr[dr.index >= "2024-05-01"]
    print(f"{lab}: CAGR {(d.iloc[-1]/d.iloc[0])**(1/yrs)-1:+.1%} Sharpe {dr.mean()/dr.std()*math.sqrt(252):.2f} maxDD {(d/d.cummax()-1).min():.1%} trades {len(T)} monthly t {mo.mean()/mo.std()*math.sqrt(len(mo)):.2f} years+ {(yr>0).sum()}/{len(yr)} | post-pub Sharpe {post.mean()/post.std()*math.sqrt(252):.2f}", flush=True)
for sp in (0.87, 1.5):
    inst = Instrument("NQ", "XNYS", spread_bp=sp)
    for bars, vw, lab in ((x, "vol", "1-min, VWAP"), (x5, "vol", "5-min, VWAP"), (x5.assign(vol=1.0), "twap", "5-min, TWAP (IG)")):
        summ(Engine(bars, inst, NoiseMomo(P, stop="vwap", sizing="base"), 100000, 4.0).run(), f"{sp}bp {lab} 100%")
        summ(Engine(bars, inst, NoiseMomo(P, stop="vwap", sizing="dynamic"), 100000, 4.0).run(), f"{sp}bp {lab} dynamic")
