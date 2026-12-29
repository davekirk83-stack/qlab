"""Checker 527: own implementation of the LIVE noise-momentum rule (5-min bars, TWAP, decisions each half hour, fill at the next bar's open,
flat at the cash close), with optional brake and disaster stop. Independent of src/engine."""
import numpy as np, pandas as pd, exchange_calendars as xc
CAL = xc.get_calendar("XNYS")
def load(f, tz_naive_utc=False):
    x = pd.read_csv(f, index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True); return x[~x.index.duplicated()].sort_index()
def sessions(x):
    sch = CAL.schedule.loc[str(x.index[0].date()):str(x.index[-1].date())]
    ts = x.index.values.astype("datetime64[ns]"); so = sch.open.values.astype("datetime64[ns]"); sc = sch.close.values.astype("datetime64[ns]")
    k = np.searchsorted(so, ts, side="right") - 1; kk = np.clip(k, 0, len(so) - 1); ins = (k >= 0) & (ts >= so[kk]) & (ts < sc[kk])
    r = x[ins].copy(); r["d"] = sch.index.values[kk[ins]]; r["m"] = ((ts[ins] - so[kk[ins]]) / np.timedelta64(1, "m")).astype(int)   # minute since 09:30 (bar start)
    r["len"] = ((sc[kk[ins]] - so[kk[ins]]) / np.timedelta64(1, "m")).astype(int); return r
def run(x, brake=True, disaster=0.015, cost_bp=0.87, slip_bp=0.0, stop_slip_bp=0.0, twap=True, delay=0):
    r = sessions(x); days = []; trades = []; hist = []   # hist: per prior session dict(end-minute -> |C/O-1|), close
    for d, g in r.groupby("d"):
        n = int(g.len.iloc[0]); m = g.m.values; o = g.open.values; h = g.high.values; l = g.low.values; c = g.close.values; v = g.vol.values if "vol" in g else np.ones(len(g))
        if len(g) < 0.5 * n: continue
        op = o[0]; b5 = m // 5; nb = n // 5
        C5 = pd.Series(c, index=b5).groupby(level=0).last(); H5 = pd.Series(h, index=b5).groupby(level=0).max(); L5 = pd.Series(l, index=b5).groupby(level=0).min(); V5 = pd.Series(v, index=b5).groupby(level=0).sum()
        mv = {(k + 1) * 5: abs(C5[k] / op - 1) for k in C5.index}
        ret = 0.0; ntr = 0; nloss = 0
        ok = len(hist) >= 15
        if ok and brake and abs(hist[-1]["close"] / hist[-2]["close"] - 1) > 0.03 and hist[-1]["consec"]: ok = False
        if ok:
            pc = hist[-1]["close"]; pos = 0; ent = np.nan; ei = -1; H = hist[-14:]
            def close_pos(px, i, how, stopped=False):
                nonlocal ret, pos, ntr, nloss
                tr = pos * (px / ent - 1) - (cost_bp + 2 * slip_bp) / 1e4 - (stop_slip_bp / 1e4 if stopped else 0)
                ret += tr; ntr += 1; nloss += tr < 0; trades.append((d, pos, ent, px, tr, how, m[ei], m[i] if i < len(m) else n)); pos = 0
            for em in range(30, n, 30):       # decision at bar ending em minutes after 09:30 (10:00 .. 15:30)
                # disaster stop between the last check and now, on 1-min bars
                if pos != 0 and disaster:
                    lv = ent * (1 - pos * disaster); seg = (m > m[ei]) & (m < em) if False else (np.arange(len(m)) >= ei) & (m < em)
                    hit = np.where(seg & ((l <= lv) if pos > 0 else (h >= lv)))[0]
                    if len(hit): close_pos(lv, hit[0], "disaster", True)
                k = em // 5 - 1
                if k not in C5.index: continue
                sg = [hh["mv"].get(em) for hh in H]; sg = [s for s in sg if s is not None and s == s]
                if len(sg) < 10: continue
                sig = float(np.mean(sg)); cl = C5[k]; kk = C5.index[C5.index <= k]
                tp = (H5[kk] + L5[kk] + C5[kk]) / 3; tw = float(tp.mean()) if twap else float((tp * V5[kk]).sum() / V5[kk].sum())
                ub = max(op, pc) * (1 + sig); lb = min(op, pc) * (1 - sig); s = 1 if cl > ub else -1 if cl < lb else 0
                stopped = 0
                if pos > 0 and cl < max(ub, tw): stopped = 1
                if pos < 0 and cl > min(lb, tw): stopped = -1
                j = np.searchsorted(m, em) + delay        # next 1-min bar's open = the fill
                if j >= len(m): continue
                if stopped: close_pos(o[j], j, "rev" if s == -stopped else "stop")
                if pos == 0 and s != 0 and s != stopped: pos = s; ent = o[j]; ei = j
            if pos != 0:
                if disaster:
                    lv = ent * (1 - pos * disaster); hit = np.where((np.arange(len(m)) >= ei) & ((l <= lv) if pos > 0 else (h >= lv)))[0]
                    if len(hit): close_pos(lv, hit[0], "disaster", True)
                if pos != 0: close_pos(c[-1], len(m) - 1, "close")
        days.append((d, ret, ntr, nloss))
        prev = CAL.previous_session(pd.Timestamp(d)); hist.append(dict(mv=mv, close=c[-1], consec=(len(hist) > 0 and hist[-1]["d"] == prev), d=pd.Timestamp(d)))
        hist[-1]["consec"] = True if len(hist) < 2 else (CAL.previous_session(hist[-1]["d"]) == hist[-2]["d"])
    D = pd.DataFrame(days, columns=["d", "ret", "ntr", "nloss"]).set_index("d"); T = pd.DataFrame(trades, columns=["d", "side", "entry", "exit", "ret", "how", "em", "xm"])
    return D, T
def stats(r, lev=1.0):
    r = r * lev; eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25
    yr = r.groupby(r.index.year).apply(lambda z: (1 + z).prod() - 1)
    return dict(cagr=eq.iloc[-1] ** (1 / yrs) - 1, sharpe=r.mean() / r.std() * np.sqrt(252), worst_day=r.min(), mdd=(eq / eq.cummax() - 1).min(), worst_year=yr.min(), wy=int(yr.idxmin()), simple_yr=r.sum() / yrs)
