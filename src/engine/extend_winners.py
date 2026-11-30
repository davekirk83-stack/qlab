"""Doc 294: extend what works. (1) noise momentum exactly as the IG runner trades it (5-min, TWAP, VWAP-band stop, 100% notional, 3% brake)
on US Tech 100 / US500 / Russell 2000 proxies; (2) WVB base rule on the same three; (3) books of the winners, judged by the pass marks.
IG spreads: US Tech 100 0.87bp, US500 1.2bp, Russell 2000 1.3bp round trip."""
import sys, os, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; import intraday_set as S, gates, register
MK = {"QQQ": ("US Tech 100", 0.87), "SPY": ("US500", 1.2), "IWM": ("Russell 2000", 1.3)}
def dr(R):
    d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None); return d.pct_change().dropna()
out = {}; rows = []
for sym, (mkt, sp) in MK.items():
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601")
    P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    inst = Instrument(sym, "XNYS", spread_bp=sp)
    R = Engine(x5, inst, NoiseMomo(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run(); r = dr(R); out[f"NM {mkt}"] = r
    rows.append((f"NM {mkt}", r, len(R["trades"]), 1))
    e0 = Engine(x5, inst, S.Base(None)); xc = e0.b[["open", "high", "low", "close", "vol"]]; C = S.daily_context(xc)
    R = Engine(xc, inst, S.WVB(C, filt="none", side="both", exit="base"), 100000, 4.0).run(); r = dr(R); out[f"WVB {mkt}"] = r
    rows.append((f"WVB {mkt}", r, len(R["trades"]), 1)); print(sym, "done", flush=True)
D = pd.DataFrame(out).fillna(0); D.to_csv("runs/research/extend_winners_daily.csv")
for name, cols in (("NM book (3 indices)", [c for c in D if c.startswith("NM")]), ("WVB book (3 indices)", [c for c in D if c.startswith("WVB")]), ("NM + WVB book (6)", list(D.columns))):
    rows.append((name, D[cols].mean(axis=1), sum(n for nm, _, n, _ in rows if nm in cols), 1))
res = []
for name, r, n, v in rows:
    g = gates.evaluate(r, n, v)
    res.append(dict(name=name, annual=g["annual"], sharpe=g["sharpe"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], trades=n,
                    maxdd=round(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min(), 3), verdict="PASS" if g["passed"] else "FAIL"))
    register.log(idea=name, variant="as traded", market=name, data="Alpaca SIP 1m->5m", period="2016-2026", costs="IG spread", trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=res[-1]["verdict"], doc="294", script="src/engine/extend_winners.py")
O = pd.DataFrame(res); O.to_csv("runs/research/extend_winners.csv", index=False); pd.set_option("display.width", 250); print(O.to_string(index=False)); print(D.corr().round(2).to_string())
