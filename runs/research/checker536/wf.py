"""Checker 536 rolling-refit engine. RULES FIXED BEFORE ANY OUT-OF-SAMPLE NUMBER WAS LOOKED AT (written 1 Jan 2027, before the first run):
 Refit every 10 sessions on the trailing WIN sessions (63 / 126 / 252), strictly sessions before the first traded one. Out-of-sample starts at session 252 for
 every window so all variants are judged on the same days. A cell needs at least max(8, 0.15*WIN) trades in the window to be eligible.
 TOT    cell with the highest total net profit (the proposer's WF-C); traded only if that total > 0
 PF     highest profit factor (>1)
 T      highest t-statistic of the per-trade mean (>0)
 PLAT   highest MEDIAN total over the neighbouring cells (same side; range/filter, target, stop each +-1 step): plateau not peak (>0)
 SHR    per-trade means shrunk to the all-grid mean by empirical Bayes (weight tau^2/(tau^2+se^2)); highest shrunk mean (>0)
 SWITCH the TOT cell, traded only if the PLAIN setup's trailing total is also > 0
 TOP10  equal-weight basket of the top 10% of cells by trailing total (positive ones only)
 GRIDSW the PLAIN setup itself, traded only while its trailing total > 0 (regime switch, no picking)
 per weekday (WIN 126 only): TOTw (proposer WF-A), PFw (proposer WF-D): one cell per weekday from that weekday's sessions, min 8 trades
 Benchmarks, not variants: PLAIN always; GRID = average of all cells.
 PLAIN: ORB 30m, first break, no target, stop 1 range. RET 30m, first, target 1, stop 0.5. ENG no filter, both, target 1, stop 1."""
import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = "/home/claude/qlab/runs/research/checker536/"
SHAPE = {"ORB": (3, 3, 7, 6), "RET": (3, 3, 7, 6), "ENG": (3, 3, 5, 4)}
PLAIN = {"ORB": (1, 2, 6, 3), "RET": (1, 2, 3, 1), "ENG": (0, 2, 1, 1)}
STEP, OOS0 = 10, 252
def load(mk, fam, cost):
    z = np.load(HERE + f"cells_{mk}.npz"); M = z[fam].astype(float) - 2 * cost; s = z["s" + fam]; sh = SHAPE[fam]
    S = np.broadcast_to(s[:, :, :, None, None], (len(M),) + sh).reshape(len(M), -1)
    return pd.DatetimeIndex(z["days"]), M, S, z["aux"]
def scores(X, fam, rule, minn):
    """X: window x cells (net, nan = no trade). returns (score vector with -inf for ineligible, threshold)"""
    cnt = np.sum(~np.isnan(X), 0); tot = np.nansum(X, 0); ok = cnt >= minn
    if rule in ("TOT", "SWITCH", "TOP10"): sc, th = tot, 0
    elif rule == "PF":
        g = np.nansum(np.where(X > 0, X, 0), 0); b = -np.nansum(np.where(X < 0, X, 0), 0); sc, th = g / np.maximum(b, 1e-12), 1
    elif rule in ("T", "SHR"):
        with np.errstate(all="ignore"):
            m = tot / np.maximum(cnt, 1); sd = np.nanstd(X, 0, ddof=1); se = sd / np.sqrt(np.maximum(cnt, 1))
        if rule == "T": sc, th = np.where(se > 0, m / se, -np.inf), 0
        else:
            v = ok & np.isfinite(se) & (se > 0)
            if v.sum() < 5: return np.full(X.shape[1], -np.inf), 0
            g = m[v].mean(); tau2 = max(m[v].var() - np.mean(se[v] ** 2), 0); w = tau2 / (tau2 + se ** 2); sc, th = g + w * (m - g), 0; ok = v
    elif rule == "PLAT":
        sh = SHAPE[fam]; T = np.where(ok, tot, np.nan).reshape(sh); P = np.pad(T, ((1, 1), (0, 0), (1, 1), (1, 1)), constant_values=np.nan); st = []
        for a in (0, 1, 2):
            for b in (0, 1, 2):
                for c in (0, 1, 2): st.append(P[a:a + sh[0], :, b:b + sh[2], c:c + sh[3]])
        with np.errstate(all="ignore"): import warnings; warnings.simplefilter("ignore"); sc = np.nanmedian(np.array(st), 0).ravel()
        sc = np.where(np.isnan(sc), -np.inf, sc); th = 0
    return np.where(ok, sc, -np.inf), th
def walk(days, M, S, fam, rule, win, weekday=False, detail=False, phase=0, minn=None, oos0=None):
    wd = days.weekday.values; n = len(days); rows = []; ins = []; pj = int(np.ravel_multi_index(PLAIN[fam], SHAPE[fam])); minn = max(8, int(.15 * win)) if minn is None else minn; oos0 = OOS0 if oos0 is None else oos0
    for t0 in range(oos0 + phase, n, STEP):
        tr = np.arange(t0 - win, t0); te = np.arange(t0, min(t0 + STEP, n))
        if rule == "PLAIN":
            for i in te:
                if not np.isnan(M[i, pj]): rows.append((days[i], M[i, pj], S[i, pj], pj))
            continue
        if rule == "GRID":
            for i in te:
                if (~np.isnan(M[i])).any(): rows.append((days[i], np.nansum(M[i]) / M.shape[1], 0, -1))   # fixed equal stake in every cell (a day-mean over the cells that happened to trade is not knowable in advance)
            continue
        if rule == "GRIDSW":
            if np.nansum(M[tr, pj]) > 0:
                for i in te:
                    if not np.isnan(M[i, pj]): rows.append((days[i], M[i, pj], S[i, pj], pj))
            continue
        for w in (range(5) if weekday else [None]):
            a = tr if w is None else tr[wd[tr] == w]; b = te if w is None else te[wd[te] == w]; X = M[a]
            sc, th = scores(X, fam, rule.rstrip("w"), 8 if weekday else minn)
            if rule == "TOP10":
                k = max(1, int(round(.1 * X.shape[1]))); order = np.argsort(-sc)[:k]; order = order[np.isfinite(sc[order]) & (sc[order] > 0)]
                if len(order):
                    for i in b:
                        v = M[i, order]
                        if (~np.isnan(v)).any(): rows.append((days[i], np.nansum(v) / len(order), int(np.sign(np.nansum(np.where(np.isnan(v), 0, S[i, order])))), -2))
                continue
            j = int(np.argmax(sc))
            if not (np.isfinite(sc[j]) and sc[j] > th): continue
            if rule == "SWITCH" and not np.nansum(X[:, pj]) > 0: continue
            if detail: ins.append(X[:, j][~np.isnan(X[:, j])])
            for i in b:
                if not np.isnan(M[i, j]): rows.append((days[i], M[i, j], S[i, j], j))
    T = pd.DataFrame(rows, columns=["day", "r", "side", "cell"]).sort_values("day").reset_index(drop=True)
    return (T, np.concatenate(ins) if ins else np.array([])) if detail else T
def pfac(x): x = np.asarray(x); return x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12)
def stat(T, days):
    """halves split at the middle out-of-sample SESSION"""
    if len(T) < 30: return dict(n=len(T))
    x = T.r.values * 1e4; mid = days[OOS0 + (len(days) - OOS0) // 2]; h = T.day.values < np.datetime64(mid); yrs = (days[-1] - days[OOS0]).days / 365.25
    yr = pd.Series(x).groupby(T.day.dt.year.values).mean(); ls = 0; cur = 0
    for v in x: cur = cur + 1 if v < 0 else 0; ls = max(ls, cur)
    cum = np.cumsum(x); dd = (np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum]).max()
    return dict(n=len(x), py=len(x) / yrs, bp=x.mean(), t=x.mean() / (x.std(ddof=1) / len(x) ** .5), h1=x[h].mean() if h.any() else np.nan, h2=x[~h].mean() if (~h).any() else np.nan, yup=int((yr > 0).sum()), ny=len(yr),
                win=(x > 0).mean(), pf=pfac(x), ls=ls, dd=dd, tot=x.sum(), yr=yr)
def fmt(s):
    if s["n"] < 30: return f"n {s['n']} too few"
    return f"n {s['n']:4d} ({s['py']:3.0f}/yr) | {s['bp']:+6.2f}bp t {s['t']:+5.2f} | halves {s['h1']:+6.2f} / {s['h2']:+6.2f} | yrs+ {s['yup']:2d}/{s['ny']} | won {s['win']:3.0%} pf {s['pf']:.2f} | loss run {s['ls']:2d} | dd {s['dd']:5.0f}bp"
