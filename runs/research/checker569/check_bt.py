"""Checker 569: own backtest of G1 (bear-rally fade). Own code; reads data_daily only."""
import numpy as np, pandas as pd, sys
R = "/home/claude/qlab/"
def load(k):
    d = pd.read_csv(R + f"data_daily/{k}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    d = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()))
    d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean()
    x = d.close.diff(); u = x.clip(lower=0).ewm(alpha=.25, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=.25, adjust=False).mean()
    d["r4"] = 100 - 100 / (1 + u / dn.replace(0, np.nan)); return d
MK = ["SPX", "NDX", "DJI", "DAX", "FTSE"]; D = {k: load(k) for k in MK + ["RUT", "N225"]}
spdn = (D["SPX"].close < D["SPX"].ma200)
COST = 0.0002
def trades(k, gated=True, immediate_reentry=False):
    d = D[k]; g = spdn.reindex(d.index).ffill().fillna(False).values if gated else np.ones(len(d), bool)
    O, H, C, A, r, m = d.open.values, d.high.values, d.close.values, d.atr.values, d.r4.values, d.ma200.values; ix = d.index; n = len(d); out = []; i = 0
    while i < n - 2:
        if not (g[i] and C[i] < m[i] and r[i] > 75 and np.isfinite(A[i]) and A[i] > 0): i += 1; continue
        j0 = i + 1; e = O[j0]; st = e + 3 * A[i]; j = j0; px = None; why = None
        while j < n:
            if H[j] >= st: px = max(st, O[j]); why = "stop"; xd = j; break
            if (r[j] < 45 or (j - j0 + 1) >= 10) and j + 1 < n: px = O[j + 1]; why = "rsi" if r[j] < 45 else "time"; xd = j + 1; break
            j += 1
        if px is None: break
        out.append(dict(k=k, sig=ix[i], ent=ix[j0], ext=ix[xd], R=((e - px) - COST * 2 * e) / A[i], pct=100 * ((e - px) / e - 2 * COST), why=why))
        i = xd if why != "stop" else j   # next signal looked for from the exit day's close (as the study)
        if immediate_reentry and why == "time": i = xd - 1   # runner: after a 10-day exit the same open can re-enter on the prior close
    return out
def rep(t, lab):
    if not len(t): print(f"  {lab}: 0 trades"); return
    tt = t.R.mean() / t.R.std() * np.sqrt(len(t)) if len(t) > 2 else float('nan')
    print(f"  {lab}: n {len(t):4d}  mean {t.R.mean():+.3f} ATR  {t.pct.mean():+.3f}%  win {100 * (t.R > 0).mean():.0f}%  t {tt:+.2f}  sum {t.R.sum():+.1f} ATR  stops {int((t.why == 'stop').sum())}")
for lab, mk in (("5 runner indices", MK), ("7 study indices", MK + ["RUT", "N225"])):
    T = pd.DataFrame([x for k in mk for x in trades(k)]); T = T[T.sig >= "2000-01-01"]
    print(f"== G1 {lab}, next open in/out, stop 3 ATR, 2bp a side, no funding")
    rep(T, "2000-26"); rep(T[T.sig < "2013-01-01"], "2000-12"); rep(T[T.sig >= "2013-01-01"], "2013-26"); rep(T[T.sig >= "2022-01-01"], "2022-26")
    rep(T[T.sig.dt.year == 2025], "2025"); rep(T[T.sig.dt.year == 2026], "2026")
    if lab.startswith("5"):
        for k in mk: rep(T[T.k == k], k)
        print("  by year (sum ATR / n): " + " ".join(f"{y}:{v.R.sum():+.1f}/{len(v)}" for y, v in T.groupby(T.sig.dt.year)))
        yrs = T.groupby(T.sig.dt.year).R.sum(); print(f"  years up {int((yrs > 0).sum())} of {len(yrs)}")
        T5 = T
U = pd.DataFrame([x for k in MK for x in trades(k, gated=False)]); U = U[U.sig >= "2000-01-01"]; print("== ungated B1 (own 200-day only), 5 indices"); rep(U, "2000-26")
Ti = pd.DataFrame([x for k in MK for x in trades(k, immediate_reentry=True)]); Ti = Ti[Ti.sig >= "2000-01-01"]; print("== with the runner's same-open re-entry after a 10-day exit"); rep(Ti, "2000-26")
print(f"  exits: {T5.why.value_counts().to_dict()}")
# concurrency (study form: every market independently)
days = pd.date_range("2000-01-01", "2026-12-31", freq="B"); cnt = pd.Series(0, index=days)
for _, x in T5.iterrows(): cnt[(days >= x.ent) & (days < x.ext)] += 1
print(f"== BRF positions at once (all five independent): max {cnt.max()}, days with >=1 {int((cnt > 0).sum())}, >=3 {int((cnt >= 3).sum())}, =5 {int((cnt >= 5).sum())}")
# one-US-index rule as proposed (BRF v BRF only): US500 first, then NQ, then WALLST at the same open
us = ["SPX", "NDX", "DJI"]; tk = {k: pd.DataFrame(trades(k)) for k in us}; keep = []; busy_until = {}
allsig = pd.concat([tk[k] for k in us]).sort_values(["ent"], kind="stable")
# replay day by day: a market may enter only if no OTHER US market holds a BRF; a refused signal is retried while it stays true (runner re-checks every open)
def one_us():
    held = {}; out = []; cal = D["SPX"].index; cal = cal[cal >= "2000-01-01"]
    for t in cal[:-1]:
        for k in us:
            if k in held and held[k]["ext"] <= t: del held[k]
        for k in us:
            if k in held: continue
            d = D[k]
            if t not in d.index: continue
            i = d.index.get_loc(t) - 1
            if i < 200: continue
            if not (spdn.reindex(d.index).ffill().iloc[i] and d.close.iloc[i] < d.ma200.iloc[i] and d.r4.iloc[i] > 75): continue
            if any(o != k for o in held): continue
            # simulate this trade from signal bar i
            O, H, A, r = d.open.values, d.high.values, d.atr.values, d.r4.values; n = len(d); j0 = i + 1; e = O[j0]; st = e + 3 * A[i]; j = j0; px = None
            while j < n:
                if H[j] >= st: px = max(st, O[j]); xd = j; why = "stop"; break
                if (r[j] < 45 or (j - j0 + 1) >= 10) and j + 1 < n: px = O[j + 1]; xd = j + 1; why = "x"; break
                j += 1
            if px is None: continue
            x = dict(k=k, sig=d.index[i], ent=d.index[j0], ext=d.index[xd] + (pd.Timedelta(days=1) if why == "stop" else pd.Timedelta(0)), R=((e - px) - COST * 2 * e) / A[i], pct=100 * ((e - px) / e - 2 * COST), why=why)
            held[k] = x; out.append(x)
    return pd.DataFrame(out)
O1 = one_us(); print("== US indices under the one-US-index rule as proposed (US 500 first)"); rep(O1, "US three, one at a time"); print("  by market:", O1.k.value_counts().to_dict())
rep(T5[T5.k.isin(us)], "US three, independent (the study)")
# IBS US Tech 100 / US 500 signals that a non-exempt BRF short in another US index would refuse (as proposed)
def ibs_sig(k, th):
    d = D[k]; return ((d.close - d.low) / (d.high - d.low).replace(0, np.nan)) < th
blk = 0; tot = 0; blk22 = 0
nq = ibs_sig("NDX", 0.20); nq = nq[(nq.index >= "2000-01-01")]
for t in nq.index[nq.values]:
    tot += 1; b = any((x.k != "NDX") and (x.ent <= t) and (t < x.ext) for x in O1.itertuples())
    blk += b; blk22 += b and t.year == 2022
print(f"== IBS US Tech 100 signals (IBS < 0.20) 2000-26: {tot}; on a day a BRF short is open in the US 500 or Wall Street (as proposed -> refused by the one-US-index rule): {blk}; in 2022: {blk22}")
# other demo shorts: LBS (G3 form, established bear) and TPSS first-rung days, to count shorts at once
def held_days(k, ent, ext_fn, maxd):
    d = D[k]; n = len(d); h = np.zeros(n, bool); i = 0; E = ent.fillna(False).values
    while i < n - 2:
        if not E[i]: i += 1; continue
        j = i + 1
        while j < n - 1 and not ext_fn(j) and (j - i) < maxd: j += 1
        h[i + 1:j + 1] = True; i = j
    return pd.Series(h, index=d.index)
tot = pd.DataFrame(index=days)
for k in MK:
    d = D[k]; g = spdn.reindex(d.index).ffill().fillna(False)
    m200 = d.ma200; est = (m200 < m200.shift(60)) & (d.close <= 0.85 * d.close.rolling(252).max())
    lbs = est & (d.close < m200) & (d.close < d.low.rolling(20).min().shift(1)); hi10 = d.close.rolling(10).max().shift(1)
    r2x = d.close.diff(); u = r2x.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); dn = (-r2x.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); r2 = 100 - 100 / (1 + u / dn.replace(0, np.nan))
    tp = g & (d.close < m200) & (r2 > 75) & (r2.shift(1) > 75)
    tot["LBS_" + k] = held_days(k, lbs, lambda j, d=d, hi10=hi10: d.close.iloc[j] > hi10.iloc[j], 60).reindex(days).fillna(False)
    tot["TPSS_" + k] = held_days(k, tp, lambda j, r2=r2: r2.iloc[j] < 30, 30).reindex(days).fillna(False)
    b = pd.Series(False, index=days)
    for x in T5[T5.k == k].itertuples(): b[(days >= x.ent) & (days < x.ext)] = True
    tot["BRF_" + k] = b
tot = tot.astype(bool); nb = tot.filter(like="BRF_").sum(axis=1); nl = tot.filter(like="LBS_").sum(axis=1); nt = tot.filter(like="TPSS_").sum(axis=1)
print(f"== short markets at once, no slot rules (upper bound): BRF max {nb.max()}, LBS max {nl.max()}, TPSS ladders max {nt.max()}, all three together max {(nb + nl + nt).max()}")
print(f"   days BRF and TPSS both open in the same market: {int(sum((tot['BRF_' + k] & tot['TPSS_' + k]).sum() for k in MK))}; BRF and LBS same market: {int(sum((tot['BRF_' + k] & tot['LBS_' + k]).sum() for k in MK))}; BRF market-days {int(nb.sum())}")
sig_same = 0
for k in MK:
    d = D[k]
