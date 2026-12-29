"""Checker 518 - own code. Day matrices and the opening-candle trade."""
import glob, numpy as np, pandas as pd
ROOT = "/home/claude/qlab/"

def load_alpaca(sym):
    d = pd.read_csv(ROOT + f"data_alpaca/{sym}_1m.csv.gz")
    d["ts"] = pd.to_datetime(d.ts, utc=True)
    return d.drop_duplicates("ts").set_index("ts").sort_index()

def load_dukas(sym):
    fs = sorted(glob.glob(ROOT + f"data_dukas/{sym}_*1m.csv.gz"))
    d = pd.concat([pd.read_csv(f) for f in fs])
    d["ts"] = pd.to_datetime(d.ts, utc=True)
    d = d.drop_duplicates("ts").set_index("ts").sort_index()
    return d[(d.high > 0) & (d.low > 0)]

def matrices(d, tz, open_hm, pre=30, n=390, early=None, early_n=210):
    """Return dict: days (DatetimeIndex), O,H,L,C,V arrays [day, minute] with minute 0 = open_hm - pre minutes,
    columns pre .. pre+n-1 are the cash session. nsess[day] = session minutes (early closes shorter)."""
    x = d.tz_convert(tz)
    mod = x.index.hour * 60 + x.index.minute
    o0 = open_hm[0] * 60 + open_hm[1] - pre
    m = mod - o0
    keep = (m >= 0) & (m < pre + n)
    x = x[keep]; m = np.asarray(m[keep])
    day = x.index.normalize().tz_localize(None)
    days, code = np.unique(day.values, return_inverse=True)
    M = {}
    for k in ("open", "high", "low", "close", "vol"):
        a = np.full((len(days), pre + n), np.nan); a[code, m] = x[k].values; M[k[0].upper()] = a
    days = pd.DatetimeIndex(days)
    ns = np.full(len(days), n)
    if early is not None: ns[days.isin(early)] = early_n
    wk = days.dayofweek < 5
    M = {k: v[wk] for k, v in M.items()}
    M["days"] = days[wk]; M["nsess"] = ns[wk]; M["pre"] = pre
    return M

def candle(M, k, w=5):
    """OHLC of the w-minute candle starting at session minute k (k may be negative = before the open). NaN if any bar missing."""
    p = M["pre"] + k
    O, H, L, C, V = (M[z][:, p:p + w] for z in "OHLCV")
    ok = ~np.isnan(C).any(axis=1)
    o = O[:, 0]; h = np.nanmax(np.where(np.isnan(H), -np.inf, H), axis=1); l = np.nanmin(np.where(np.isnan(L), np.inf, L), axis=1); c = C[:, -1]
    v = np.nansum(V, axis=1)
    out = pd.DataFrame(dict(o=o, h=h, l=l, c=c, v=v), index=M["days"])
    out[~ok] = np.nan
    return out

def trade(M, k=0, w=5, target_R=None, min_frac=0.77, strict=False, sd_override=None, exit_m=None):
    """Opening-candle trade from the candle starting at session minute k: enter at the open of minute k+w in the candle's direction,
    stop at the candle's other end checked bar by bar (gap -> bar open), exit at the close of the session's last minute.
    Stop is assumed hit before a target inside the same bar. Returns gross numbers (no cost)."""
    cd = candle(M, k, w); pre = M["pre"]; rows = []
    for i, day in enumerate(M["days"]):
        o, h, l, c = cd.o.iloc[i], cd.h.iloc[i], cd.l.iloc[i], cd.c.iloc[i]
        if not np.isfinite(c): continue
        ns = M["nsess"][i] if exit_m is None else min(exit_m, M["nsess"][i]); a = pre + k + w; b = pre + ns
        if a >= b - 5: continue
        Ob, Hb, Lb, Cb = M["O"][i, a:b], M["H"][i, a:b], M["L"][i, a:b], M["C"][i, a:b]
        have = ~np.isnan(Cb)
        if np.isnan(Ob[0]): continue                         # the entry bar must exist
        if (~np.isnan(M["C"][i, pre:pre + M["nsess"][i]])).mean() < min_frac: continue
        R = h - l
        if R <= 0 or c == o: continue
        sd = (1 if c > o else -1)
        if sd_override is not None:
            sd = int(sd_override[i])
            if sd == 0: continue
        e = Ob[0]; stop = l if sd > 0 else h; risk = abs(e - stop)
        if risk <= 0: continue
        Ob, Hb, Lb, Cb = Ob[have], Hb[have], Lb[have], Cb[have]
        if sd > 0: hit = (Lb < stop) if strict else (Lb <= stop)
        else: hit = (Hb > stop) if strict else (Hb >= stop)
        js = int(np.argmax(hit)) if hit.any() else None
        how = "close"; x = Cb[-1]
        jt = None
        if target_R:
            tg = e + sd * target_R * risk
            th = (Hb >= tg) if sd > 0 else (Lb <= tg)
            jt = int(np.argmax(th)) if th.any() else None
        if js is not None and (jt is None or js <= jt):
            x = min(stop, Ob[js]) if sd > 0 else max(stop, Ob[js]); how = "stop"
        elif jt is not None:
            x = max(tg, Ob[jt]) if sd > 0 else min(tg, Ob[jt]); how = "target"
        rows.append(dict(day=day, sd=sd, o=o, h=h, l=l, c=c, e=e, x=x, risk=risk, how=how, rng=R, body=abs(c - o) / R,
                         vol=cd.v.iloc[i], last=Cb[-1], hold=sd * (Cb[-1] - e), gross=sd * (x - e), half=M["nsess"][i] < 390))
    return pd.DataFrame(rows).set_index("day")

def cost_bp(T, bp_side):      # cost as bp of price each side
    T = T.copy(); pnl = T.gross - 2 * bp_side * 1e-4 * T.e
    T["R"] = pnl / T.risk; T["bp"] = pnl / T.e * 1e4; T["riskbp"] = T.risk / T.e * 1e4; return T

def cost_pts(T, pts_rt):      # cost as points round trip
    T = T.copy(); pnl = T.gross - pts_rt
    T["R"] = pnl / T.risk; T["bp"] = pnl / T.e * 1e4; T["riskbp"] = T.risk / T.e * 1e4; T["pts"] = pnl; return T

def mt(s):                     # monthly t
    m = s.resample("ME").sum(); return m.mean() / m.std() * len(m) ** .5 if len(m) > 3 and m.std() > 0 else np.nan

def welch(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    se = (a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) ** .5
    return (a.mean() - b.mean()), (a.mean() - b.mean()) / se

def ols(y, X, names):
    """OLS with HC1 robust t."""
    y = np.asarray(y, float); X = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in X])
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y; u = y - X @ b
    V = XtXi @ (X.T * u ** 2) @ X @ XtXi * len(y) / (len(y) - X.shape[1])
    t = b / np.sqrt(np.diag(V)); r2 = 1 - u.var() / y.var()
    return pd.DataFrame(dict(coef=b, t=t), index=["const"] + names), r2
