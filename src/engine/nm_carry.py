"""Doc 296: NM CARRY - noise momentum on US Tech 100 (live rule) + when it is LONG at the 16:00 close, keep the position to the next
day's open (close -> next open return of QQQ, less IG funding 1.9bp/night; the spread is already paid on the eventual exit).
Variants (3): carry every long close | only if the day's close-to-close move was > +0.5% | never (baseline). Choice on train 2016-22."""
import sys, os, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; import gates, register, retest_intraday as RI
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
R = Engine(x5, Instrument("QQQ", "XNYS", spread_bp=0.87), NoiseMomo(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run()
T = R["trades"]
r = RI.daily_ret(R)
D = pd.read_csv("data_alpaca/QQQ_1day.csv.gz", index_col=0); D.index = pd.to_datetime(D.index, utc=True, format="ISO8601").tz_convert("America/New_York").normalize().tz_localize(None)
on = (D.open.shift(-1) / D.close - 1); cc = D.close.pct_change()
tx = pd.to_datetime(T["exit_t"]).dt.tz_convert("America/New_York")
eod = T[(tx.dt.hour * 60 + tx.dt.minute >= 15 * 60 + 50) & (T["side"] > 0)]
days = pd.to_datetime(eod["exit_t"]).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
res = []
for name, cond in (("never", lambda d: False), ("every long close", lambda d: True), ("long close after +0.5% day", lambda d: cc.get(d, 0) > 0.005)):
    add = pd.Series(0.0, index=r.index)
    for d in days:
        if d in on.index and cond(d) and not np.isnan(on[d]):
            nxt = D.index[D.index.get_loc(d) + 1] if D.index.get_loc(d) + 1 < len(D) else None
            if nxt is not None and nxt in add.index: add[nxt] += on[d] - 1.9e-4
    rr = r + add; tr = rr[rr.index < "2023-01-01"]; g = gates.evaluate(rr, len(T), 3); eq = (1 + rr).cumprod()
    res.append(dict(variant=name, train_t=round(RI.mt(tr), 2), carries=int((add != 0).sum()), annual=g["annual"], sharpe=g["sharpe"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], t_needed=g["t_needed"], maxdd=round((eq / eq.cummax() - 1).min(), 3), verdict="PASS" if g["passed"] else "FAIL"))
    register.log(idea="NM carry", variant=name, market="US Tech 100", data="Alpaca SIP 1m->5m + 1Day", period="2016-2026", costs="IG 0.87bp + 1.9bp/night", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=res[-1]["verdict"], doc="296", script="src/engine/nm_carry.py")
    rr.to_frame(name).to_csv(f"runs/research/nm_carry_{name.split()[0]}.csv")
O = pd.DataFrame(res); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/nm_carry.csv", index=False)
