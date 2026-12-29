# checker 520 library. Own loader, own campaign simulation, own tagging. Only structure_scanner.walk is borrowed.
import sys, os, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore"); sys.dont_write_bytecode = True
sys.path.insert(0, "src"); import structure_scanner as S
OUT = "runs/research/checker520"; CACHE = OUT + "/cache"
COINS = ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC"); ALTS = COINS[1:]
WTS = (.2, .3, .3, .2)
V2 = (3, 0.30, 48, 0.03, 2.5, 14.0); V1 = (2, 0.45, 36, 0.05, 2.5, 16.0)
CPI_T = pd.DatetimeIndex(sorted(pd.Timestamp(x + " 08:30", tz="America/New_York").tz_convert("UTC") for x in open("data_cpi_dates.txt").read().split()))

def bars(c):
    f = f"{CACHE}/{c}_15m.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    b = pd.read_csv(f"data_binance/{c}USDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
    d = b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); d.columns = ["open", "high", "low", "close"]; d = d.loc["2021":]
    d.to_pickle(f); return d

def daily(d):
    dl = pd.DataFrame({"h": d.high.resample("1D").max(), "l": d.low.resample("1D").min(), "c": d.close.resample("1D").last()}).dropna()
    pc = dl.c.shift(); tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - pc).abs(), (dl.l - pc).abs()))
    dl["atrp"] = (tr.rolling(14).mean() / dl.c).shift(1)
    dl["up"] = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1)
    dl["hi20"] = dl.h.rolling(20).max().shift(1)
    dl["ema_up"] = (dl.c.ewm(span=50, adjust=False).mean() > dl.c.ewm(span=200, adjust=False).mean()).shift(1)
    dl["ret20"] = (dl.c / dl.c.shift(20) - 1).shift(1)
    return dl

def simulate(d, wts=WTS, skip=None, cancel_at_fill=None):
    """Own re-implementation of the DK v2 long campaign rules (paper-book rules, two ladders a day at 07:00 and 13:00 UTC).
    skip: fn(j, lvl) -> True = do not place this ladder (decided at placement; slot stays free).
    cancel_at_fill: fn(k, lvl) -> True = the ladder was not resting when the first rung would have filled (slot stays free).
    Returns one row per campaign with at least one fill."""
    H, L, C = d.high.values, d.low.values, d.close.values; U = d.index; N = len(C); dl = daily(d); day = U.floor("1D")
    atrp = dl.atrp.reindex(day).values; up = dl.up.reindex(day).fillna(False).values.astype(bool); hi20 = dl.hi20.reindex(day).values
    cpi = np.searchsorted(U.values, CPI_T.values); fee = 0.0014
    hr = U.hour.values; mn = U.minute.values; starts = np.nonzero(((hr == 7) | (hr == 13)) & (mn == 0))[0]; rows = []; busy = -1
    for j in starts:
        if j < 96 * 30 or j >= N - 96 * 8 or j <= busy or not np.isfinite(atrp[j]) or not np.isfinite(hi20[j]): continue
        lvl = L[j - 96:j].min() * 0.997; last = C[j - 1]
        if last > lvl * 1.03: continue
        if not (last <= hi20[j] * 0.85 or up[j]): continue
        if skip is not None and skip(j, lvl): continue
        step = min(max(0.3 * atrp[j], 0.006), 0.03); rung = [lvl * (1 - step * r) for r in range(4)]; stop = rung[3] * (1 - step)
        q = np.searchsorted(cpi, j + 1); nc = cpi[q] if q < len(cpi) else 10 ** 9
        qty = cost = bank = 0.0; part = False; got = [False] * 4; k1 = None; res = None; kend = min(N - 1, j + 96 * 7); dead = False
        for k in range(j, kend + 1):
            if k <= j + 192:
                for r in range(4):
                    if wts[r] > 0 and not got[r] and L[k] <= rung[r]:
                        if k1 is None:
                            if cancel_at_fill is not None and cancel_at_fill(k, lvl): dead = True; break
                            k1 = k
                        got[r] = True; qty += wts[r]; cost += wts[r] * rung[r]
            if dead: break
            if qty <= 0:
                if k > j + 192: break
                continue
            avg = cost / qty
            if L[k] <= stop: res = bank + qty * (stop * (1 - fee) - avg); break
            if k >= nc - 1: res = bank + qty * (C[k] * (1 - fee) - avg); break
            if not part and k > k1 and H[k] >= avg * 1.015: x = qty / 3; bank += x * avg * 0.015; qty -= x; cost = avg * qty; part = True
            if k > k1 and H[k] >= avg * 1.03: res = bank + qty * avg * 0.03; break
        if dead or (qty <= 0 and res is None): continue
        if res is None: avg = cost / qty; res = bank + qty * (C[kend] * (1 - fee) - avg); k = kend
        rows.append((U[j], res / lvl * 100, sum(got), k1, lvl, j, k)); busy = max(k, j + 96)
    return pd.DataFrame(rows, columns=["t", "r", "n", "k1", "px", "j", "kx"])

def set_scanner(v):
    S.MIN_SW, S.MAX_SLOPE, S.MIN_AGE, S.MAX_OUT, S.MIN_W, S.MAX_W = v

def four_hour(d, off=0):
    return pd.DataFrame({"open": d.close, "high": d.high, "low": d.low, "close": d.close, "vol": 1.0}).resample("4h", offset=f"{off}h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna()

def state(d, off=0, ver=V2, d4=None):
    """Range state per completed 4h bar. Returns dict: ct (bar CLOSE times), RH, RL (nan = no range live at that bar's close),
    ld (direction of last break, 0 none), si (days since last break)."""
    set_scanner(ver); d4 = four_hour(d, off) if d4 is None else d4; cl, cur, X = S.walk(d4); set_scanner(V2); n = len(d4)
    RH = np.full(n, np.nan); RL = np.full(n, np.nan); brk = np.zeros(n)
    for r in cl + ([cur] if cur else []):
        e = r.get("end", n); RH[r["det"]:e] = r["RH"]; RL[r["det"]:e] = r["RL"]
        if "end" in r: brk[r["end"]] = r["exit"]
    ld = np.zeros(n); si = np.full(n, np.nan); a = 0; b = -1
    for i in range(n):
        if brk[i] != 0: a, b = brk[i], i
        ld[i] = a; si[i] = (i - b) / 6 if b >= 0 else np.nan
    return dict(ct=d4.index + pd.Timedelta(hours=4), RH=RH, RL=RL, ld=ld, si=si, d4=d4)

ZN = ["range: below the low", "range: bottom fifth", "range: lower middle", "range: upper half",
      "no range: broke DOWN <10d ago", "no range: broke down longer ago", "no range: broke UP <10d ago", "no range: broke up longer ago", "no data"]
def tag(st, when, px, cut=0.5):
    """Zone of price px using the last 4h bar whose close time is <= when. Returns (zone, pos or nan)."""
    i = st["ct"].searchsorted(when, side="right") - 1
    if i < 0: return "no data", np.nan
    if np.isfinite(st["RH"][i]):
        p = (px - st["RL"][i]) / (st["RH"][i] - st["RL"][i])
        return ("range: below the low" if p < 0 else "range: bottom fifth" if p < 0.2 else "range: lower middle" if p < cut else "range: upper half"), p
    if st["ld"][i] < 0: return ("no range: broke DOWN <10d ago" if st["si"][i] < 10 else "no range: broke down longer ago"), np.nan
    if st["ld"][i] > 0: return ("no range: broke UP <10d ago" if st["si"][i] < 10 else "no range: broke up longer ago"), np.nan
    return "no data", np.nan

def cluster_diff(y, x, g):
    """OLS y = a + b*x, standard error of b clustered on g. Returns b, se, t."""
    y = np.asarray(y, float); X = np.column_stack([np.ones(len(y)), np.asarray(x, float)]); return ols_cluster(y, X, g, 1)
def ols_cluster(y, X, g, col=None):
    XtXi = np.linalg.pinv(X.T @ X); b = XtXi @ X.T @ y; e = y - X @ b; gi = pd.factorize(g)[0]; G = gi.max() + 1; k = X.shape[1]
    S_ = np.zeros((G, k)); np.add.at(S_, gi, X * e[:, None]); meat = S_.T @ S_; n = len(y)
    V = XtXi @ meat @ XtXi * (G / (G - 1)) * ((n - 1) / (n - k)); se = np.sqrt(np.diag(V))
    if col is None: return b, se, b / se
    return b[col], se[col], b[col] / se[col]
def dd(r): cs = np.cumsum(np.asarray(r, float)); return float((cs - np.maximum.accumulate(np.r_[0, cs])[1:]).min()) if len(cs) else 0.0
