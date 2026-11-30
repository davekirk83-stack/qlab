"""Doc 300: OVERNIGHT NASDAQ - long US Tech 100 from the cash close to the next cash open (the overnight drift: most of the equity premium
is earned close->open). IG costs: spread 0.87bp per round trip + 1.9bp funding per night held (Fri->Mon = 3 nights).
Variants (6, chosen on train 2016-2022): nights {all, Mon-Thu only (skip weekends)} x filter {none, close > 200-day mean, 20-day vol calm}.
Also the same on US500 (spread 1.2bp) for confirmation."""
import sys, os, itertools, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import gates, register
def sessions(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601")
    import exchange_calendars as xc
    sch = xc.get_calendar("XNYS").schedule.loc[str(x.index[0].date()):str(x.index[-1].date())]
    ts = x.index.values.astype("datetime64[ns]"); so = sch.open.values.astype("datetime64[ns]"); sc = sch.close.values.astype("datetime64[ns]")
    k = np.searchsorted(so, ts, side="right") - 1; kk = np.clip(k, 0, len(so) - 1); inside = (k >= 0) & (ts >= so[kk]) & (ts < sc[kk])
    r = x[inside].copy(); r["d"] = sch.index.values[kk[inside]]
    return r.groupby("d").agg(o=("open", "first"), c=("close", "last"))
rows = []; keep = {}
for sym, lab, spr in (("QQQ", "US Tech 100", 0.87), ("SPY", "US500", 1.2)):
    S = sessions(sym); S.index = pd.DatetimeIndex(S.index)
    on = S.o.shift(-1) / S.c - 1; nights = (S.index.to_series().shift(-1) - S.index.to_series()).dt.days.clip(upper=4)
    ma = S.c.rolling(200).mean(); v = S.c.pct_change().rolling(20).std(); calm = v <= 1.5 * v.rolling(250, min_periods=120).median()
    res = []
    for nset, filt in itertools.product(("all", "weekdays"), ("none", "trend", "calm")):
        take = pd.Series(True, index=S.index)
        if nset == "weekdays": take &= nights == 1
        if filt == "trend": take &= S.c > ma
        if filt == "calm": take &= calm
        net = (on - spr / 1e4 - 1.9e-4 * nights)[take].dropna()
        net.index = net.index + pd.Timedelta(days=1)     # credit to the next day (when it is realised); daily series
        tr = net[net.index < "2023-01-01"]; mo = tr.groupby(tr.index.to_period("M")).sum(); t = mo.mean() / mo.std() * math.sqrt(len(mo))
        res.append((t, nset, filt, net))
        register.log(idea="overnight long", variant=f"nights={nset} filt={filt}", market=lab, data="Alpaca SIP 1m sessions", period="train 2016-2022", costs=f"IG {spr}bp + 1.9bp/night", trades=len(tr), t_month=round(t, 2), verdict="TRAIN", doc="300", script="src/engine/overnight_nasdaq.py")
        g = gates.evaluate(net, len(net), 6)
        print(lab, nset, filt, "n", len(net), "avg bp", round(net.mean() * 1e4, 2), "train t", round(t, 2), "| full", f"{g['annual']:+.1%}", "Sharpe", g["sharpe"], "out", g["sharpe_out"], "win", g["windows_pos"], "->", "PASS" if g["passed"] else "FAIL", flush=True)
    t, nset, filt, net = max(res, key=lambda z: z[0]); g = gates.evaluate(net, len(net), 12); eq = (1 + net).cumprod()
    rows.append(dict(market=lab, best=f"{nset}/{filt}", train_t=round(t, 2), nights=len(net), avg_bp=round(net.mean() * 1e4, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], t_needed=g["t_needed"], maxdd=round((eq / eq.cummax() - 1).min(), 3), verdict="PASS" if g["passed"] else "FAIL"))
    keep[lab] = net; print("CHOSEN", rows[-1], "by year %", (net.groupby(net.index.year).sum() * 100).round(1).to_dict(), flush=True)
    register.log(idea="overnight long", variant=f"best: {nset}/{filt}", market=lab, period="2016-2026", trades=len(net), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], doc="300", script="src/engine/overnight_nasdaq.py")
pd.DataFrame(rows).to_csv("runs/research/overnight_nasdaq.csv", index=False); pd.DataFrame(keep).to_csv("runs/research/overnight_nasdaq_daily.csv")
