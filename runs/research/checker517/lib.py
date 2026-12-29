# checker 517 library: own trade simulation and own tagging. Only structure_scanner.walk is borrowed.
import sys, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore"); sys.dont_write_bytecode = True
sys.path.insert(0, "src"); import structure_scanner as S
OUT = "runs/research/checker517"
COST = {"NQ": 2.2, "US500": 0.7, "WALLST": 4.0, "DAX": 3.0}
MK = list(COST)
def bars(k): return pd.read_pickle(f"{OUT}/h1_{k}.pkl")

def ema(x, n):
    a = 2.0 / (n + 1); o = np.empty(len(x)); o[0] = x[0]
    for i in range(1, len(x)): o[i] = a * x[i] + (1 - a) * o[i - 1]
    return o
def indicators(h):
    c = h.close.values; hi_, lo_ = h.high.values, h.low.values
    E = np.vstack([ema(c, n) for n in (20, 50, 100, 200)]); top, bot = E.max(0), E.min(0)
    pc = np.r_[np.nan, c[:-1]]; tr = np.fmax(hi_ - lo_, np.fmax(np.abs(hi_ - pc), np.abs(lo_ - pc))); tr[0] = np.nan
    atr = pd.Series(tr).rolling(14).mean().values
    sq = (top - bot) / atr; thr = pd.Series(sq).rolling(500, min_periods=200).quantile(0.2).values
    tight = sq < thr
    slope = np.r_[np.full(10, np.nan), E[3][10:] - E[3][:-10]]
    return dict(c=c, E=E, top=top, bot=bot, atr=atr, sq=sq, tight=tight, slope=slope)

def simulate(h, mkt, tgt=3.0, noext=False, fresh=False, cash=False, skip=None, clock48=False, cost_mult=1.0):
    """skip: optional boolean array per 1h bar; True = do not take a signal on this bar (signal bar index)."""
    I = indicators(h); c, top, bot, atr, tight, slope = I["c"], I["top"], I["bot"], I["atr"], I["tight"], I["slope"]
    n = len(c); O, H, L = h.open.values, h.high.values, h.low.values; idx = h.index; hr = idx.hour.values
    if fresh: was = np.r_[False, tight[:-1]]
    else:
        was = np.zeros(n, bool)
        for k in range(6): was[k:] |= tight[:n - k] if k else tight
    pc = np.r_[np.nan, c[:-1]]; ptop = np.r_[np.nan, top[:-1]]; pbot = np.r_[np.nan, bot[:-1]]
    up = was & (c > top) & (pc <= ptop) & (slope > 0); dn = was & (c < bot) & (pc >= pbot) & (slope < 0)
    if noext: up &= (c - top) <= atr; dn &= (bot - c) <= atr
    if cash:
        ok = ((hr >= 7) & (hr < 16)) if mkt == "DAX" else ((hr >= 13) & (hr < 20)); up &= ok; dn &= ok
    # financing clock: each weekday 22:00 UTC counts 1 night, Friday 3
    t64 = idx.asi8; rows = []; free_from = 0
    for i in np.nonzero(up | dn)[0]:
        if i < free_from or i < 220 or i + 50 >= n or not (atr[i] > 0): continue
        if skip is not None and skip[i]: continue
        s = 1 if up[i] else -1; e = O[i + 1]; stop = e - s * 1.5 * atr[i]; lim = e + s * tgt * atr[i]; px = None
        last = i + 48
        if clock48:
            last = int(np.searchsorted(t64, t64[i + 1] + 48 * 3600 * 10**9, side="left")) - 1; last = min(max(last, i + 1), n - 1)
        for j in range(i + 1, last + 1):
            if s > 0:
                if L[j] <= stop: px = min(stop, O[j]); break
                if H[j] >= lim: px = lim; break
            else:
                if H[j] >= stop: px = max(stop, O[j]); break
                if L[j] <= lim: px = lim; break
        if px is None: j = last; px = c[j]
        t0, t1 = idx[i + 1], idx[j]; nights = 0; d = t0.normalize()
        while d <= t1.normalize():
            roll = d + pd.Timedelta(hours=22)
            if d.dayofweek < 5 and t0 < roll <= t1: nights += 3 if d.dayofweek == 4 else 1
            d += pd.Timedelta(days=1)
        fin = nights * e * (0.00019 if s > 0 else 0.00005); gross = s * (px - e); pts = gross - cost_mult * COST[mkt] - fin
        rows.append((t0, mkt, s, pts, pts / atr[i], gross, fin, i, j, atr[i])); free_from = j
    return pd.DataFrame(rows, columns=["t", "mkt", "side", "pts", "R", "gross", "fin", "i", "j", "atr"])

def four_hour(h, offset_h=0, weekdays_only=False):
    x = h[h.index.dayofweek < 5] if weekdays_only else h
    g = x.resample("4h", offset=f"{offset_h}h")
    d4 = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last()}).dropna(); d4["vol"] = 1.0; return d4

def range_state(d4, upto=None):
    """Per 4h bar b: is a range live AFTER bar b has closed (i.e. what is known at d4.index[b]+4h)."""
    closed, cur, X = S.walk(d4, upto=upto); n = len(d4) if upto is None else upto
    live = np.zeros(len(d4), bool); RH = np.full(len(d4), np.nan); RL = np.full(len(d4), np.nan); det = np.full(len(d4), -1); lastbrk = np.full(len(d4), -1); brkdir = np.zeros(len(d4))
    for r in closed:
        a, e = r["det"], r["end"]            # live after bars det .. end-1; at bar end it is broken
        live[a:e] = True; RH[a:e] = r["RH"]; RL[a:e] = r["RL"]; det[a:e] = a
    if cur is not None:
        a = cur["det"]; live[a:n] = True; RH[a:n] = cur["RH"]; RL[a:n] = cur["RL"]; det[a:n] = a
    ends = sorted((r["end"], r["exit"]) for r in closed); p = 0; lb, ld = -1, 0
    for b in range(len(d4)):
        while p < len(ends) and ends[p][0] <= b: lb, ld = ends[p]; p += 1
        lastbrk[b] = lb; brkdir[b] = ld
    st = pd.DataFrame(dict(live=live, RH=RH, RL=RL, det=det, lastbrk=lastbrk, brkdir=brkdir, C=X["C"], A=X["A"], b=np.arange(len(d4))), index=d4.index + pd.Timedelta(hours=4))
    return st, closed, cur

def tag(T, st):
    """Attach the state of the last 4h bar whose completion time is <= the trade's entry time."""
    ti = pd.DatetimeIndex(T.t); k = st.index.searchsorted(ti, side="right") - 1; ok = k >= 0; s = st.iloc[np.clip(k, 0, None)]
    T = T.copy(); T["live"] = s.live.values & ok; w = (s.RH - s.RL).values; p = (s.C.values - s.RL.values) / w
    T["pos"] = np.where(T.side.values > 0, p, 1 - p); T["wid"] = w / s.A.values
    T["age_d"] = np.where(T.live, (s.b.values - s.det.values) / 6.0, np.nan)             # days (6 four-hour bars) since detection
    T["since_d"] = np.where(~T.live & (s.lastbrk.values >= 0), (s.b.values - s.lastbrk.values) / 6.0, np.nan)
    T["brk"] = np.where(~T.live, s.brkdir.values * T.side.values, 0.0); T["k4"] = k
    return T
