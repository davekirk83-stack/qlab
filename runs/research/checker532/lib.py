"""Checker 532 - own engine. No imports from the proposer's script."""
import numpy as np, pandas as pd, warnings, sys
warnings.filterwarnings("ignore")
sys.dont_write_bytecode = True
R = "/home/claude/qlab/"
HZ = [1, 5, 10, 20, 40, 60]
COLS = ["d0"] + [f"f{h}" for h in HZ]


def fred(name, folder="data_geo"):
    x = pd.read_csv(R + f"{folder}/{name}.csv")
    x.columns = ["date", "v"]
    s = pd.Series(pd.to_numeric(x.v, errors="coerce").values, index=pd.to_datetime(x.date)).dropna()
    return s[~s.index.duplicated()].sort_index()


def ohlc(path):
    x = pd.read_csv(R + path)
    x = x.rename(columns={x.columns[0]: "date"})
    x.columns = [c.lower() for c in x.columns]
    x["date"] = pd.to_datetime(x.date.astype(str).str[:10])
    x = x.set_index("date").apply(pd.to_numeric, errors="coerce")
    return x[~x.index.duplicated()].sort_index()


def close(path):
    return ohlc(path)["close"].dropna()


def load_markets():
    spx = close("data_hist/SPX_yahoo.csv")
    s2 = fred("SP500")
    spx = pd.concat([spx, s2[s2.index > spx.index[-1]]])
    dm, db = fred("DTWEXM"), fred("DTWEXBGS")
    r = pd.concat([dm.pct_change()[:"2005-12-31"], db.pct_change()["2006-01-01":]]).dropna()
    usd = (1 + r).cumprod()
    br = fred("DCOILBRENTEU"); wt = fred("DCOILWTICO")
    M = {
        "SPX": (spx, "pct"), "NDQ": (fred("NASDAQCOM"), "pct"), "DAX": (close("data_daily/DAX.csv"), "pct"),
        "FTSE": (close("data_daily/FTSE.csv"), "pct"), "VIX": (fred("VIXCLS"), "pts"),
        "BRENT": (br[br > 0], "pct"), "WTI": (wt[wt > 0], "pct"), "GOLD": (close("data_commod/GOLD.csv"), "pct"),
        "Y10": (fred("DGS10"), "pts"), "Y2": (fred("DGS2"), "pts"), "USD": (usd, "pct"),
        "JPY": (fred("DEXJPUS"), "pct"), "CHF": (fred("DEXSZUS"), "pct"), "BTC": (close("data_daily/BTC.csv"), "pct"),
    }
    return M


def move_matrix(p, kind):
    """row i: d0 = move from i-1 to i ; f_h = move from i to i+h"""
    v = p.values.astype(float)
    n = len(v)
    out = np.full((n, len(COLS)), np.nan)
    if kind == "pct":
        out[1:, 0] = 100 * (v[1:] / v[:-1] - 1)
        for k, h in enumerate(HZ):
            out[:n - h, k + 1] = 100 * (v[h:] / v[:-h] - 1)
    else:
        out[1:, 0] = v[1:] - v[:-1]
        for k, h in enumerate(HZ):
            out[:n - h, k + 1] = v[h:] - v[:-h]
    return pd.DataFrame(out, index=p.index, columns=COLS)


def ev_index(p, dates, maxgap=10):
    """position of first obs on/after each date (or -1)"""
    idx = p.index.searchsorted(pd.to_datetime(dates))
    res = []
    for d, i in zip(pd.to_datetime(dates), idx):
        if i < 1 or i >= len(p) or (p.index[i] - d).days > maxgap:
            res.append(-1)
        else:
            res.append(i)
    return np.array(res)


class Mkt:
    def __init__(self, name, p, kind):
        self.name, self.p, self.kind = name, p, kind
        self.mm = move_matrix(p, kind)
        st = max(p.index[0], pd.Timestamp("1986-01-01"))
        self.base = self.mm[st:].mean()                       # whole-sample ordinary
        self.ybase = self.mm.groupby(self.mm.index.year).mean()  # year-matched ordinary
        self.years = self.mm.index.year.values

    def moves(self, E):
        """E: DataFrame with 'date'. returns E rows + moves (raw), ex (whole), exy (year matched)"""
        i = ev_index(self.p, E["date"])
        ok = i >= 0
        X = E[ok].copy().reset_index(drop=True)
        ii = i[ok]
        X["pos"] = ii
        X["day"] = self.p.index[ii]
        m = self.mm.iloc[ii].reset_index(drop=True)
        for c in COLS:
            X[c] = m[c]
            X["yb_" + c] = self.ybase[c].reindex(X["day"].dt.year).values
        return X


def tstat(x):
    x = pd.Series(x).dropna()
    if len(x) < 3 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


def stat(X, mk, c, wins=None):
    """summary of column c of event table X (already for market mk)"""
    Y = X.dropna(subset=[c]).sort_values("date")
    x = Y[c]
    n = len(x)
    if n < 3:
        return None
    ex = x - mk.base[c]
    exy = x - Y["yb_" + c]
    half = n // 2
    d = dict(n=n, mean=x.mean(), med=x.median(), up=(x > 0).mean(), ord=mk.base[c], ex=ex.mean(), t=tstat(ex),
             h1=ex.iloc[:half].mean(), h2=ex.iloc[half:].mean(), exy=exy.mean(), ty=tstat(exy), exmed=x.median() - mk.mm[c].median())
    if wins is not None:
        lo, hi = wins
        d["wex"] = x.clip(lo, hi).mean() - mk.mm[c].clip(lo, hi).mean()
        d["wt"] = tstat(x.clip(lo, hi) - mk.mm[c].clip(lo, hi).mean())
    return d


def fmt(d, unit="%"):
    if d is None:
        return "n<3"
    return (f"n {d['n']:3d} mean {d['mean']:+6.2f} med {d['med']:+6.2f} up {d['up']:4.0%} | excess {d['ex']:+6.2f}{unit} t {d['t']:+5.1f} "
            f"halves {d['h1']:+5.2f}/{d['h2']:+5.2f} | year-matched excess {d['exy']:+6.2f} t {d['ty']:+5.1f}")


def merge_overlap(E, cal, gap=20):
    """keep the first of any events within `gap` trading days (cal = trading-day index)"""
    E = E.sort_values("date").reset_index(drop=True)
    pos = cal.searchsorted(pd.to_datetime(E["date"]))
    keep, last = [], -10 ** 9
    for k, q in enumerate(pos):
        if q - last > gap:
            keep.append(k); last = q
    return E.iloc[keep].reset_index(drop=True)
