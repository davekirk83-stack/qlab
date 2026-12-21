"""Independent check of doc 407 build 2 (size forecast). Own loader, own features, own model. Builds a panel per class."""
import glob, sys, numpy as np, pandas as pd
OUT = "runs/research/checker407/"
def daily(f):
    d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize()
    d.columns = [c.lower() for c in d.columns]; d = d[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce")
    return d[~d.index.duplicated()].dropna().sort_index()
def load(cls, nshares=100, seed=7):
    M = {}
    if cls == "indices":
        for n in "AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split(): M[n] = daily(f"data_daily/{n}.csv")
    elif cls == "shares":
        fs = [f for f in sorted(glob.glob("data_stocks/*.csv.gz")) if ".L." not in f]
        if nshares: fs = sorted(np.random.default_rng(seed).choice(fs, nshares, replace=False))
        for f in fs:
            d = pd.read_csv(f); d.columns = [c.lower() for c in d.columns]; d.index = pd.to_datetime(d["date"]); d = d[["open", "high", "low", "close"]].dropna().sort_index()
            if len(d) > 600 and (d.close > 0).all(): M[f.split("/")[-1][:-7]] = d
    elif cls == "commodities":
        for f in sorted(glob.glob("data_commod/*.csv")):
            n = f.split("/")[-1][:-4]
            if n.startswith("ETF_"): continue
            d = daily(f); d = d[(d.close > 0) & (d.index >= "2000-01-01")]
            if len(d) > 600: M[n] = d
    else:
        M["BTC"] = daily("data_daily/BTC.csv"); M["ETH"] = daily("data_daily/ETH.csv")
        for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
            n = f.split("/")[-1].replace("USDT_5m.csv.gz", "")
            if n in ("BTC", "ETH"): continue
            x = pd.read_csv(f, usecols=["t", "o", "h", "l", "c"]); x.index = pd.to_datetime(x.t, unit="ms")
            M[n] = x.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().set_axis(["open", "high", "low", "close"], axis=1)
    return M
def panel(d):
    c = np.log(d.close); r = c.diff(); X = pd.DataFrame(index=d.index)
    v = {n: r.rolling(n).std() for n in (5, 10, 20, 60, 120, 250)}
    v20 = v[20].where(v[20] > 0)
    # --- features: everything uses data up to and including today's close ---
    for n in (5, 10, 60, 120, 250): X[f"lv{n}"] = np.log(v[n].where(v[n] > 0) / v20)
    X["ewma"] = np.log(np.sqrt((r ** 2).ewm(alpha=0.06, adjust=False).mean()) / v20)
    pk = np.sqrt((np.log(d.high / d.low) ** 2) / (4 * np.log(2)))
    for n in (5, 20): X[f"pk{n}"] = np.log(np.sqrt((pk ** 2).rolling(n).mean()).where(lambda s: s > 0) / v20)
    X["a1"] = r.abs() / v20; X["a5"] = (c - c.shift(5)).abs() / (v20 * np.sqrt(5)); X["amax20"] = r.abs().rolling(20).max() / v20
    for n in (5, 20, 60, 250): X[f"m{n}"] = (c - c.shift(n)) / (v20 * np.sqrt(n))
    for n in (20, 50, 200): X[f"d{n}"] = (c - np.log(d.close.rolling(n).mean())) / (v20 * np.sqrt(n))
    X["dd"] = (c - c.rolling(250).max()) / (v20 * np.sqrt(250)); X["volofvol"] = np.log(v[5].where(v[5] > 0)).rolling(60).std()
    X = X.replace([np.inf, -np.inf], np.nan).clip(-8, 8)
    for n in (5, 10, 20, 60, 250): X[f"rawv{n}"] = v[n]          # raw daily vols, for the raw-terms test (not model features)
    X["rawewma"] = np.sqrt((r ** 2).ewm(alpha=0.06, adjust=False).mean())
    for h in (5, 20):
        fwd = (c.shift(-h) - c).abs(); X[f"raw{h}"] = fwd; X[f"y{h}"] = (fwd / (v20 * np.sqrt(h))).clip(upper=5)   # same target definition as claimed
        # variant target for look-ahead test: skip a day (entry at next close)
        X[f"ylag{h}"] = ((c.shift(-h - 1) - c.shift(-1)).abs() / (v20 * np.sqrt(h))).clip(upper=5)
    return X
if __name__ == "__main__":
    for cls in sys.argv[1:]:
        M = load(cls); P = pd.concat([panel(d).assign(mkt=n) for n, d in M.items()]).reset_index(names="date")
        P.to_pickle(OUT + f"panel_{cls}.pkl"); print(cls, len(M), "markets", len(P), "rows", P.date.min().date(), P.date.max().date(), flush=True)
