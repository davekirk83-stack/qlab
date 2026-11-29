"""Doc 287 calibration 2: Beat-the-Market noise-area momentum on SPY 1-min (Alpaca SIP), the paper's costs ($0.0035 + $0.001 slip
per share), $100k start. Usage: python run_noise_calib.py SYM START END [spread_bp]"""
import sys, os, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute
sym, a, b = sys.argv[1], sys.argv[2], sys.argv[3]; sp = float(sys.argv[4]) if len(sys.argv) > 4 else None
x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
P = precompute(x); xs = x[(x.index >= a) & (x.index < b)]
inst = Instrument(sym, "XNYS", commission_per_unit=0.0045) if sp is None else Instrument(sym, "XNYS", spread_bp=sp)
def summ(R, label):
    T, cv = R["trades"], R["curve"]; d = cv.resample("1D").last().dropna(); dr = d.pct_change().dropna(); yrs = (d.index[-1] - d.index[0]).days / 365.25
    cagr = (d.iloc[-1] / d.iloc[0]) ** (1 / yrs) - 1; vol = dr.std() * math.sqrt(252); mdd = (d / d.cummax() - 1).min()
    # per-day P&L t from monthly sums of daily returns
    mo = dr.groupby(dr.index.to_period("M")).sum(); tm = mo.mean() / mo.std() * math.sqrt(len(mo))
    yr = dr.groupby(dr.index.year).sum()
    h = len(dr) // 2
    print(f"{label}: CAGR {cagr:+.1%}  vol {vol:.1%}  Sharpe {dr.mean()/dr.std()*math.sqrt(252):.2f}  maxDD {mdd:.1%}  trades {len(T)}  hit {(T.pnl>0).mean():.0%}  monthly t {tm:.2f}  halves {dr.iloc[:h].mean()*252:+.1%}/{dr.iloc[h:].mean()*252:+.1%}  years+ {(yr>0).sum()}/{len(yr)}")
    print("   by year:", (yr * 100).round(1).to_dict())
for stop, sizing, lab in (("band", "base", "base (opposite band, 100%)"), ("vwap", "base", "band+VWAP stop, 100%"), ("vwap", "dynamic", "band+VWAP stop, dynamic sizing")):
    summ(Engine(xs, inst, NoiseMomo(P, stop=stop, sizing=sizing), 100000, 4.0).run(), lab)
