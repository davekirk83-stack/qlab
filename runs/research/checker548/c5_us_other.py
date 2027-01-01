"""Checker 548 step 5: (a) CONTRAST - the US open job (09:35 New York), same strict method, dip books on US 500 / US Tech 100 / Wall Street;
(b) the other things the eu_open job deals: demo-only BBD (Bollinger dip) on Germany 40 / FTSE and RSI4 on France 40."""
import pandas as pd, numpy as np, glob, sys
sys.path.insert(0, "runs/research/checker548")
from c2_signals import daily
def load(sym, tz):
    x = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"]) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))]); x["ts"] = pd.to_datetime(x.ts)
    x = x.drop_duplicates("ts").set_index("ts").sort_index().tz_localize("UTC").tz_convert(tz); x.index = x.index.tz_localize(None); return x
SP = daily("SPX"); spbear = SP.close < SP.ma200
def dip(d, th):
    out = []; pos = None; idx = d.index
    for i in range(201, len(d)):
        t = idx[i]; b = d.iloc[i - 1]; s = spbear[spbear.index < t]; bear = bool(len(s) and s.iloc[-1])
        if pos is not None and (b.r4 > 55 or i - pos["i"] >= 10): out.append((t, "SELL")); pos = None
        if pos is None and not bear and b.close > b.ma200 and b.r4 < th: out.append((t, "BUY")); pos = dict(i=i, stop=d.open.iloc[i] - 3 * b.atr)
        if pos is not None and d.low.iloc[i] <= pos["stop"]: pos = None
    return out
def bbd(d):
    out = []; pos = None; c = d.close; ma = c.rolling(20).mean(); sd = c.rolling(20).std(); v = c.pct_change().rolling(20).std(); wild = v > 1.5 * v.rolling(250, min_periods=120).median()
    for i in range(260, len(d)):
        t = d.index[i]; j = i - 1
        if pos is not None and (c.iloc[j] >= ma.iloc[j] or i - pos >= 60): out.append((t, "SELL")); pos = None
        if pos is None and c.iloc[j] < ma.iloc[j] - 2 * sd.iloc[j] and not wild.iloc[j]: out.append((t, "BUY")); pos = i
    return out
def run(label, mk, tz, ref, times, sigfn):
    R = []
    for name, sym, df in mk:
        x = load(sym, tz); d = daily(df); sig = pd.DataFrame(sigfn(d), columns=["day", "act"]).drop_duplicates()
        sig = sig[(sig.day >= "2020-01-03") & (sig.day <= "2026-11-25")]
        for t, act in sig.itertuples(index=False):
            row = dict(market=name, day=t, act=act)
            for tm in times:
                w = t + pd.Timedelta(hours=int(tm[:2]), minutes=int(tm[3:])); row[tm] = float(x.open.loc[w]) if w in x.index else np.nan
            R.append(row)
        del x
    M = pd.DataFrame(R); print(f"\n== {label}: STRICT price at hh:mm:00 against {ref}:00, bp | buy market-days {int((M.act=='BUY').sum())} on {M[M.act=='BUY'].day.nunique()} dates, sell {int((M.act=='SELL').sum())} on {M[M.act=='SELL'].day.nunique()} dates")
    for tm in times:
        if tm == ref: print(f"   {tm}   (dealing time now)"); continue
        f = lambda X: ((X[tm] / X[ref] - 1) * 1e4).groupby(X.day).mean().dropna(); b, s_ = f(M[M.act == "BUY"]), f(M[M.act == "SELL"]); se = (b.var() / len(b) + s_.var() / len(s_)) ** .5
        print(f"   {tm}   buy {b.mean():+6.2f} (t {b.mean()/(b.std()/len(b)**.5):+4.1f})  sell {s_.mean():+6.2f} (t {s_.mean()/(s_.std()/len(s_)**.5):+4.1f})  round trip {s_.mean()-b.mean():+6.2f} (t {(s_.mean()-b.mean())/se:+4.1f})")
US = [("US500", "USA500IDXUSD", "SPX"), ("NQ", "USATECHIDXUSD", "NDX"), ("WALLST", "USA30IDXUSD", "DJI")]
both = lambda d: dip(d, 25.0) + dip(d, 35.0)
run("US open job, dip books RSI4 + RSI4L (contrast)", US, "America/New_York", "09:35", ["09:30", "09:31", "09:32", "09:33", "09:34", "09:35", "09:36", "09:37", "09:38", "09:40"], both)
EU = [("DAX", "DEUIDXEUR", "DAX"), ("FTSE", "GBRIDXGBP", "FTSE")]; T = ["08:00", "08:01", "08:02", "08:03", "08:04", "08:05", "08:06", "08:07"]
run("eu_open, demo-only BBD (Bollinger dip) on Germany 40 + FTSE", EU, "Europe/London", "08:05", T, bbd)
run("eu_open, demo-only RSI4 on France 40", [("CAC", "FRAIDXEUR", "CAC")], "Europe/London", "08:05", T, lambda d: dip(d, 25.0))
