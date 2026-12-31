import numpy as np, pandas as pd, glob, os, sys
sys.dont_write_bytecode = True
ROOT = "/home/claude/qlab/"; HERE = ROOT + "runs/research/checker535/"; NY = "America/New_York"
C1 = 0.87e-4
def load_alpaca(sym):
    f = HERE + f"cache_{sym}.parquet"
    if os.path.exists(f): return pd.read_parquet(f)
    d = pd.read_csv(ROOT + f"data_alpaca/{sym}_1m.csv.gz"); d["ts"] = pd.to_datetime(d.ts, utc=True); d = d.drop_duplicates("ts").set_index("ts").sort_index()
    d.index = d.index.tz_convert(NY); d = d.between_time("09:30", "15:59"); d.to_parquet(f); return d
def load_dukas(sym):
    f = HERE + f"cache_{sym}.parquet"
    if os.path.exists(f): return pd.read_parquet(f)
    fs = sorted(glob.glob(ROOT + f"data_dukas/{sym}_*1m.csv.gz"))
    main = [x for x in fs if "fill" not in x]; fill = [x for x in fs if "fill" in x]
    d = pd.concat([pd.read_csv(x) for x in main + fill]); d["ts"] = pd.to_datetime(d.ts, utc=True)
    d = d.drop_duplicates("ts", keep="first").set_index("ts").sort_index(); d.index = d.index.tz_convert(NY); d.to_parquet(f); return d
def load_nq5():
    fs = sorted(glob.glob(ROOT + "data_nq_cache/nq_5m_20*.csv.gz")) + [ROOT + "data_nq_cache/nq_5m.csv"]
    d = pd.concat([pd.read_csv(x, usecols=["ts", "open", "high", "low", "close", "vol"]) for x in fs]); d["ts"] = pd.to_datetime(d.ts, utc=True)
    d = d.drop_duplicates("ts").set_index("ts").sort_index(); d.index = d.index.tz_convert(NY); return d
def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return x.mean() / (x.std(ddof=1) / len(x) ** .5) if len(x) > 5 and x.std() > 0 else np.nan
def summ(df, col="bp", ycol="y"):
    """n, mean, t, half1, half2, years up -- halves split as the proposer: years sorted, second half starts at ys[len//2]"""
    if len(df) == 0: return dict(n=0)
    ys = sorted(df[ycol].unique()); half = ys[len(ys) // 2]; a = df[df[ycol] < half][col]; b = df[df[ycol] >= half][col]; yr = df.groupby(ycol)[col].sum()
    return dict(n=len(df), bp=df[col].mean(), t=tstat(df[col]), h1=a.mean(), h2=b.mean(), yup=int((yr > 0).sum()), ny=len(yr), win=(df[col] > 0).mean())
def fmt(s):
    if s.get("n", 0) == 0: return "n 0"
    return f"n {s['n']:5d} | {s['bp']:+6.2f}bp t {s['t']:+5.2f} | halves {s['h1']:+6.2f} / {s['h2']:+6.2f} | yrs+ {s['yup']}/{s['ny']} | won {s['win']:.0%}"
def sim(o, h, l, c, i, side, e, stop, tgt=None, be=None, cost=C1, mode="stopfirst", check_entry_bar=True):
    """Independent trade walker. Entry at price e during bar i. mode: stopfirst | neutral | tgtfirst.
    Entry bar: only the stop is checked (if check_entry_bar) - stop fills at stop level. Later bars: gap fills at open.
    be: price level which once touched moves the stop to entry (takes effect from the NEXT bar)."""
    n = len(c)
    for k in range(i, n):
        if k == i:
            if not check_entry_bar: continue
            if (side == 1 and l[k] <= stop) or (side == -1 and h[k] >= stop): return side * (stop / e - 1) - 2 * cost, 0.0
            if be is not None and ((side == 1 and h[k] >= be) or (side == -1 and l[k] <= be)): stop = max(stop, e) if side == 1 else min(stop, e)
            continue
        hs = (l[k] <= stop) if side == 1 else (h[k] >= stop)
        ht = tgt is not None and ((h[k] >= tgt) if side == 1 else (l[k] <= tgt))
        if hs or ht:
            ps = min(stop, o[k]) if side == 1 else max(stop, o[k]); rs = side * (ps / e - 1) - 2 * cost
            if ht: pt = max(tgt, o[k]) if side == 1 else min(tgt, o[k]); rt = side * (tgt / e - 1) - 2 * cost   # no positive slippage credited
            if hs and ht:
                if mode == "neutral": return (rs + rt) / 2, .5
                if mode == "tgtfirst": return rt, 1.0
                return rs, 0.0
            return (rs, 0.0) if hs else (rt, 1.0)
        if be is not None and ((side == 1 and h[k] >= be) or (side == -1 and l[k] <= be)): stop = max(stop, e) if side == 1 else min(stop, e)
    return side * (c[-1] / e - 1) - 2 * cost, np.nan
def days_cash(d, min_bars=370, start_min=570):
    """yield (day Timestamp, mins-from-open, o,h,l,c,v) for full cash sessions"""
    mins_all = (d.index.hour * 60 + d.index.minute).values; dates = d.index.normalize().tz_localize(None).values
    o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values; v = d.vol.values if "vol" in d else np.zeros(len(d))
    brk = np.r_[0, np.where(dates[1:] != dates[:-1])[0] + 1, len(d)]
    for a, b in zip(brk[:-1], brk[1:]):
        m = mins_all[a:b] - start_min
        yield pd.Timestamp(dates[a]), m, o[a:b], h[a:b], l[a:b], c[a:b], v[a:b], (b - a >= min_bars and m[0] == 0)
INF = 10 ** 9
def _first(mask):
    i = int(mask.argmax()); return i if mask[i] else INF
def fast(D, j, side, e, stop, tgt=None, be=None, cost=C1, mode="stopfirst", lock=None):
    """Vectorised version of sim(). D = (o,h,l,c,-o,-l,-h,-c). Returns (ret, won)."""
    if side == 1: o, h, l, c = D[0], D[1], D[2], D[3]; E, S, T, B = e, stop, tgt, be
    else: o, h, l, c = D[4], D[5], D[6], D[7]; E, S, T, B = -e, -stop, (None if tgt is None else -tgt), (None if be is None else -be)
    aE = abs(E); eb = mode != "neutral"
    if eb and l[j] <= S: return (S - E) / aE - 2 * cost, 0.0
    lo = l[j + 1:]; hi = h[j + 1:]
    if len(lo) == 0: return (c[-1] - E) / aE - 2 * cost, np.nan
    i_s = _first(lo <= S); i_t = _first(hi >= T) if T is not None else INF
    if B is not None:
        ib = -1 if (eb and h[j] >= B) else _first(hi >= B)
        if ib < i_s and ib < i_t:
            sub = lo[ib + 1:]; S = max(S, E if lock is None else (lock if side == 1 else -lock)); i2 = _first(sub <= S) if len(sub) else INF; i_s = i2 + ib + 1 if i2 < INF else INF
    if i_s == INF and i_t == INF: return (c[-1] - E) / aE - 2 * cost, np.nan
    rs = (min(S, o[j + 1 + i_s]) - E) / aE - 2 * cost if i_s < INF else None; rt = (T - E) / aE - 2 * cost if i_t < INF else None
    if i_s < i_t: return rs, 0.0
    if i_t < i_s: return rt, 1.0
    if mode == "neutral": return (rs + rt) / 2, .5
    return rs, 0.0
def mkD(o, h, l, c): return (o, h, l, c, -o, -l, -h, -c)
def sessions(d, start_min, length_min, label_shift_days=0, tz=None):
    """d: tz-aware 1m/5m bars. Session = [start_min, start_min+length) local minutes; may cross midnight. Yields day, m (minutes from session start), o,h,l,c."""
    idx = d.index if tz is None else d.index.tz_convert(tz)
    sh = idx - pd.Timedelta(minutes=start_min); m = (sh.hour * 60 + sh.minute).values; dates = sh.normalize().tz_localize(None).values
    keep = m < length_min; m = m[keep]; dates = dates[keep]; o, h, l, c = (d[x].values[keep] for x in ("open", "high", "low", "close"))
    brk = np.r_[0, np.where(dates[1:] != dates[:-1])[0] + 1, len(m)]
    for a, b in zip(brk[:-1], brk[1:]):
        day = pd.Timestamp(dates[a]) + pd.Timedelta(days=label_shift_days)
        yield day, m[a:b], o[a:b], h[a:b], l[a:b], c[a:b]
def first_break(h, l, o, i0, i1, H, L):
    """first bar in [i0,i1) trading beyond H or L. Returns (k, side, fill) or None; same-bar double break -> None."""
    up = h[i0:i1] > H; dn = l[i0:i1] < L; iu = _first(up) if len(up) else INF; idn = _first(dn) if len(dn) else INF
    if iu == idn: return None
    if iu < idn: k = iu + i0; return k, 1, max(H, o[k])
    k = idn + i0; return k, -1, min(L, o[k])
