"""Doc 287 shadow replay: the LIVE decision function (src/ig_noise_engine.decide) run bar by bar over historical 5-min QQQ must take
the same trades as the backtest engine (NoiseMomo, 5-min, TWAP, base sizing). Compares entry times and sides for a window."""
import sys, os, types, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies")); sys.path.append(os.path.dirname(here))
sys.modules["ig_mode"] = types.SimpleNamespace(OUT="/tmp", LIVE=False)
import ig_noise_engine as N; from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
x = x[(x.index >= "2025-05-01") & (x.index < "2025-09-01")]
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(subset=["open"])
# backtest engine (sigma from 1-min table as in the backtest)
R = Engine(x5.assign(vol=1.0), Instrument("NQ", "XNYS", spread_bp=0.87), NoiseMomo(precompute(x), stop="vwap", sizing="base", brake=True), 100000, 4.0).run(); T = R["trades"]
eng = set((pd.Timestamp(t).floor("5min"), int(s)) for t, s in zip(T.entry_t, T.side))
# live decide() replay: decisions on the bar ending at each decision minute; market fill at the next bar open (bar start = decision end)
lt = x5.index.tz_convert("America/New_York"); live = set(); cur = 0
for i in range(len(x5)):
    ts = x5.index[i]; ny = (ts + pd.Timedelta(minutes=5)).tz_convert("America/New_York"); m = ny.hour * 60 + ny.minute
    cm = N.close_minute(ny.date())
    if cm is None: continue
    if m == cm: cur = 0; continue
    if m not in N.DECIDE or m >= cm: continue
    act, info = N.decide(x5.iloc[:i + 1], m, ny.date(), cur)
    if act in ("EXIT",): cur = 0
    if act in ("BUY", "SELL", "REV_BUY", "REV_SELL"):
        side = 1 if act.endswith("BUY") else -1; cur = side; live.add((ts + pd.Timedelta(minutes=5), side))
eng = {e for e in eng if e[0] >= pd.Timestamp("2025-06-01", tz="UTC")}; live = {e for e in live if e[0] >= pd.Timestamp("2025-06-01", tz="UTC")}
both = eng & live
print(f"engine entries {len(eng)}, live-replay entries {len(live)}, identical {len(both)} ({len(both)/max(len(eng),1):.0%})")
print("engine only:", sorted(eng - live)[:8]); print("live only:", sorted(live - eng)[:8])
