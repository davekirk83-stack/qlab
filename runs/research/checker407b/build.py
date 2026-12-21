"""Checker 407b - independent build. Own loader, own features, own walk-forward. Nothing imported from src/research."""
import numpy as np, pandas as pd, sys, os
ROOT = "/home/claude/qlab/"
NAMES = ["AEX","ASX","CAC","DAX","DJI","FTSE","HSI","IBEX","KOSPI","N225","NDX","RUT","SMI","SPX","STOXX50","TSX"]
US = {"SPX","NDX","DJI","RUT"}
def load(n):
    d = pd.read_csv(ROOT + f"data_daily/{n}.csv")
    ts = pd.to_datetime(d.iloc[:, 0], utc=True)
    d = d.assign(ts=ts, date=ts.dt.tz_localize(None).dt.normalize()).drop(columns=d.columns[0])
    d = d.dropna(subset=["close"]).drop_duplicates("date").set_index("date").sort_index()
    return d
def wilder_rsi(c, n):
    x = c.diff(); up = x.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 * up / (up + dn).replace(0, np.nan)
def features(d):
    c, h, l, o = d.close, d.high, d.low, d.open
    lc = np.log(c); r = lc.diff(); v20 = r.rolling(20).std(); v60 = r.rolling(60).std(); v250 = r.rolling(250).std()
    X = pd.DataFrame(index=d.index)
    for n in (1, 2, 3, 5, 10, 20, 60, 120, 250): X[f"ret{n}"] = (lc - lc.shift(n)) / (v60 * np.sqrt(n))
    for n in (10, 20, 50, 100, 200): X[f"ma{n}"] = (lc - np.log(c.rolling(n).mean())) / (v60 * np.sqrt(n))
    for n in (2, 4, 14): X[f"rsi{n}"] = wilder_rsi(c, n) / 100 - 0.5
    X["vol5_20"] = np.log(r.rolling(5).std() / v20); X["vol20_250"] = np.log(v20 / v250)
    for n in (10, 250):
        hh, ll = h.rolling(n).max(), l.rolling(n).min(); X[f"rng{n}"] = (c - ll) / (hh - ll).replace(0, np.nan) - 0.5
    X["ddown"] = (lc - np.log(c.rolling(250).max())) / (v250 * np.sqrt(250))
    X["ibs"] = ((c - l) / (h - l).replace(0, np.nan) - 0.5).fillna(0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    X["atr5_60"] = np.log(tr.rolling(5).mean() / tr.rolling(60).mean())
    dn = (r < 0).astype(int); X["downrun"] = dn.groupby((dn == 0).cumsum()).cumsum().clip(upper=6) / 6
    X["gap"] = (np.log(o) - lc.shift()) / v60
    X = X.clip(-6, 6)
    out = X.copy()
    out["y5"] = ((lc.shift(-5) - lc) / (v20 * np.sqrt(5))).clip(-5, 5)
    out["r5"] = c.shift(-5) / c - 1
    out["r5_nextopen"] = c.shift(-5) / o.shift(-1) - 1          # enter next open, exit same close
    out["r1"] = c.shift(-1) / c - 1
    out["end5"] = pd.Series(d.index, index=d.index).shift(-5)    # date the 5-day target ends
    out["hour"] = d.ts.dt.hour
    return out, list(X.columns)
def context():
    """general-market features: S&P trend/momentum and VIX. lag=1 -> previous calendar-date row (safe); lag=0 -> same date label (leaks for Asia/Europe)."""
    s = load("SPX").close; vx = load("VIX").close.reindex(s.index).ffill(); v = np.log(s).diff().rolling(20).std()
    return pd.DataFrame({"g_trend": np.log(s / s.rolling(200).mean()) / (v * np.sqrt(200)), "g_mom60": np.log(s / s.shift(60)) / (v * np.sqrt(60)), "g_vix": np.log(vx / 20), "g_ret1": np.log(s).diff() / v}).clip(-6, 6)
if __name__ == "__main__":
    ctx = context(); frames = []
    for n in NAMES:
        d = load(n); f, cols = features(d)
        for lag in (1, 0):
            cx = ctx.reindex(d.index.union(ctx.index)).ffill().reindex(d.index).shift(lag)
            for k in cx: f[f"{k}_lag{lag}"] = cx[k]
        f["mkt"] = n; f["us"] = n in US; frames.append(f.reset_index())
        print(n, d.index.min().date(), d.index.max().date(), len(d), "hour(UTC) mode", int(d.ts.dt.hour.mode()[0]), "max |1d ret|", round(float(np.log(d.close).diff().abs().max()), 3), "zero-range days", int((d.high == d.low).sum()))
    P = pd.concat(frames, ignore_index=True)
    P.to_pickle(sys.argv[1]); pd.Series(cols).to_csv(os.path.dirname(os.path.abspath(__file__)) + "/own_features.txt", index=False, header=False)
    print(len(P), "rows;", len(cols), "own features")
