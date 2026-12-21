"""Independent checker for doc 413 (build 3). Own code; only the file lists were taken from the original."""
import glob, os, pickle, numpy as np, pandas as pd
ROOT = "/home/claude/qlab/"
CACHE = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/chk413_panels.pkl"
IDX = ["AEX","ASX","CAC","DAX","DJI","FTSE","HSI","IBEX","KOSPI","N225","NDX","RUT","SMI","SPX","STOXX50","TSX"]

def read_daily(f, shift_asx=False):
    d = pd.read_csv(f, index_col=0)
    ts = pd.to_datetime(d.index, utc=True).tz_localize(None)
    if shift_asx:  # bars stamped 23:00 UTC belong to the NEXT calendar day in Sydney
        ts = ts + pd.to_timedelta(np.where(ts.hour >= 12, 1, 0), unit="D")
    d.index = ts.normalize()
    d = d[~d.index.duplicated()].dropna(subset=["close"]).astype(float)
    return d

def load_panels():
    if os.path.exists(CACHE): return pickle.load(open(CACHE, "rb"))
    P = {}
    P["indices"] = pd.DataFrame({n: read_daily(ROOT+f"data_daily/{n}.csv").close for n in IDX})
    P["indices_asxfix"] = pd.DataFrame({n: read_daily(ROOT+f"data_daily/{n}.csv", n == "ASX").close for n in IDX})
    S = {}
    for f in sorted(glob.glob(ROOT+"data_stocks/*.csv.gz")):
        if ".L." in f: continue
        d = pd.read_csv(f); d.columns = [c.lower() for c in d.columns]
        d.index = pd.to_datetime(d["date"]); d = d[["open","high","low","close"]].dropna()
        if len(d) > 600 and (d.close > 0).all(): S[os.path.basename(f).replace(".csv.gz","")] = d.close
    P["shares"] = pd.DataFrame(S)
    C, E = {}, {}
    for f in sorted(glob.glob(ROOT+"data_commod/*.csv")):
        n = os.path.basename(f).replace(".csv","")
        d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower)[["open","high","low","close"]].apply(pd.to_numeric, errors="coerce").dropna()
        d = d[(d.close > 0) & (d.index >= "2000-01-01")]
        if n.startswith("ETF_"): E[n[4:]] = d.close
        elif len(d) > 600: C[n] = d.close
    P["commodities"] = pd.DataFrame(C); P["etf"] = pd.DataFrame(E)
    K = {"BTC": read_daily(ROOT+"data_daily/BTC.csv").close, "ETH": read_daily(ROOT+"data_daily/ETH.csv").close}
    for f in sorted(glob.glob(ROOT+"data_binance/*USDT_5m.csv.gz")):
        n = os.path.basename(f).replace("USDT_5m.csv.gz","")
        if n in K: continue
        x = pd.read_csv(f, usecols=["t","c"]); x.index = pd.to_datetime(x.t, unit="ms"); K[n] = x.c.resample("1D").last().dropna()
    P["crypto"] = pd.DataFrame(K)
    pickle.dump(P, open(CACHE, "wb")); return P

def rsi(c, n):
    """Wilder RSI per column, computed on each column's own non-missing bars."""
    out = {}
    for k in c.columns:
        s = c[k].dropna(); d = s.diff()
        up = d.clip(lower=0).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
        dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False, min_periods=n).mean()
        out[k] = 100 - 100/(1 + up/dn.replace(0, np.nan))
        out[k] = out[k].where(~((dn == 0) & up.notna()), 100.0)
    return pd.DataFrame(out).reindex(c.index)

def percol(c, fn):
    return pd.DataFrame({k: fn(c[k].dropna()) for k in c.columns}).reindex(c.index)

def signals(c):
    r2, r14 = rsi(c, 2), rsi(c, 14)
    ma = percol(c, lambda s: s.rolling(200).mean())
    hi = percol(c, lambda s: (s >= s.rolling(50).max()).where(s.rolling(50).count() == 50, False))
    lo = percol(c, lambda s: (s <= s.rolling(50).min()).where(s.rolling(50).count() == 50, False))
    f = lambda x: x.fillna(False).astype(bool)
    return {"DIP": f(r2 < 10), "RUN": f(r2 > 90), "DIP_UP": f((r2 < 10) & (c > ma)), "DIP_DN": f((r2 < 10) & (c < ma)),
            "HIGH50": f(hi == True), "LOW50": f(lo == True), "RSI14_70": f(r14 > 70), "RSI14_30": f(r14 < 30)}

def fwd(c, h=5, delay=1):
    """% move from the close `delay` bars after the signal to the close h bars later, on each market's own bars."""
    return percol(c, lambda s: (s.shift(-(delay+h))/s.shift(-delay) - 1)*100)

def cl_t(x, groups):
    """mean and cluster-robust t of series x with clusters `groups`."""
    x = x.dropna(); g = groups.reindex(x.index) if hasattr(groups, "reindex") else groups
    m = x.mean(); s = (x - m).groupby(g).sum()
    G = len(s); se = np.sqrt((s**2).sum() * G/(G-1)) / len(x)
    return m, m/se if se > 0 else np.nan

def score(sig, F, valid=None, start=None, end=None):
    """timing: pooled signal obs v all obs (month-clustered t). edge: per date, signal markets minus the other markets."""
    ok = F.notna() if valid is None else (F.notna() & valid)
    if start: ok = ok & (F.index >= start)[:, None]
    if end: ok = ok & (F.index <= end)[:, None]
    Fv = F.where(ok); s = sig & ok
    n = int(s.values.sum()); allm = np.nanmean(Fv.values)
    if n < 30: return dict(n=n)
    after = np.nanmean(Fv.where(s).values)
    # timing: cluster by calendar month the pooled sums of (fwd - allmean) over signal obs
    dev = (Fv.where(s) - allm)
    mon = pd.Series(F.index.to_period("M"), index=F.index); qtr = pd.Series(F.index.to_period("Q"), index=F.index)
    def tclu(g):
        S = dev.sum(axis=1).groupby(g).sum(); G = (dev.notna().sum(axis=1).groupby(g).sum() > 0).sum()
        return S.sum()/n / (np.sqrt((S**2).sum()*G/(G-1))/n)
    yr = pd.Series(F.index.year, index=F.index)
    ys = Fv.where(s).stack().groupby(level=0).agg(["sum","count"]).groupby(yr).sum()
    ya = Fv.stack().groupby(level=0).agg(["sum","count"]).groupby(yr).sum()
    ysm = (ys["sum"]/ys["count"])[ys["count"] >= 5]; yam = (ya["sum"]/ya["count"]).reindex(ysm.index)
    # edge within date
    ns = (~s) & ok
    d = (Fv.where(s).mean(axis=1) - Fv.where(ns).mean(axis=1)).dropna()
    em, et = cl_t(d, mon); ey = d.groupby(yr.reindex(d.index)).mean()
    # obs-weighted edge (each signal obs minus same-date mean of the others)
    do = Fv.where(s).sub(Fv.where(ns).mean(axis=1), axis=0)
    S = do.sum(axis=1).groupby(mon).sum(); N = do.notna().values.sum()
    ew = S.sum()/N; ewt = ew/(np.sqrt((S**2).sum())/N)
    return dict(n=n, after=after, alld=allm, tim=after-allm, tim_t=tclu(mon), tim_tq=tclu(qtr),
                tim_yrs=f"{int((ysm > yam).sum())}/{len(ysm)}", tim_yrs_abs=f"{int((ysm > allm).sum())}/{len(ysm)}",
                edge=em, edge_t=et, edge_yrs=f"{int((ey > 0).sum())}/{len(ey)}", edge_ow=ew, edge_ow_t=ewt, ndates=len(d))

def fmt(r, keys=("n","after","alld","tim","tim_t","tim_tq","tim_yrs","tim_yrs_abs","edge","edge_t","edge_yrs","edge_ow","edge_ow_t")):
    return "  ".join(f"{k}={r[k]:.3f}" if isinstance(r.get(k), float) else f"{k}={r.get(k)}" for k in keys)
