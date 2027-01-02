"""Checker 2 Jan 2027: independent exit loop for S10 (written from ig_score_engine.manage(), not from score_s10_trail.py).
Signals/costs from checker_1219/indep.py (signal code not under audit). Run with cwd = long-data scratch dir."""
import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from indep import *
TS = IDX.asi8 // 10**9 if "[ns" in str(IDX.dtype) else IDX.asi8 // 10**6
fillmin = np.r_[m[1:], -1]                      # actual NY minute of the fill bar (i+1), not m[i]+5
def one(i, be, tr):
    s = SIG_LIVE[i]; px = O[i+1]; a = A[i]; spr = cost[i+1]; stop = px - s*max(45.0, 1.5*a); tgt = px + s*9*a; best = px; beflag = False
    for j in range(i+1, N):
        k = int(round((TS[j] - TS[i]) / 300))
        if k > 36: return O[j], j                                   # data hole past the cap: out at next open
        lo, hi = L[j], H[j]
        if (s == 1 and lo <= stop) or (s == -1 and hi >= stop): return (min(O[j], stop) if s == 1 else max(O[j], stop)), j
        if (s == 1 and hi >= tgt) or (s == -1 and lo <= tgt): return (max(O[j], tgt) if s == 1 else min(O[j], tgt)), j
        if k >= 36: return C[j], j
        best = max(best, hi) if s == 1 else min(best, lo)
        new = stop
        if be is not None and not beflag and s*(best - px) >= be: beflag = True; new = px + s*spr
        if tr is not None and beflag:
            t = best - s*tr*a
            if s*(t - new) > 0: new = t
        if s*(new - stop) > 0 and s*(C[j] - new) > 0: stop = new        # IG refuses a stop beyond the market (bar close)
    return None
def run(win=None, alt=(25.0, 1.0), fm="plus5"):
    out = []; free = -1
    for i in np.flatnonzero(SIG_LIVE):
        if i <= free or i+1 >= N or not np.isfinite(A[i]): continue
        f = m[i] + 5 if fm == "plus5" else fillmin[i]
        inw = win is not None and win[0] <= f < win[1]
        be, tr = alt if inw else (25.0, 1.0)
        r = one(i, be, tr)
        if r is None: continue
        free = r[1]; out.append((IDX[i], SIG_LIVE[i]*(r[0]-O[i+1]) - cost[i+1], inw))
    return pd.DataFrame(out, columns=["t", "pts", "inw"])
P = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
def st(t):
    d = {p: (len(x), round(x.pts.mean(), 2), round(x.pts.sum())) for p, (a, b) in P.items() for x in [t[(t.t >= a) & (t.t < b)]]}
    I = t[t.t < "2026"]; mo = I.groupby(I.t.dt.strftime("%Y-%m")).pts; d["worst"] = round(mo.sum().min()); d["wm"] = mo.sum().idxmin()
    d["worst_pertr"] = round(mo.mean().min(), 1); d["t"] = round(I.pts.mean()/I.pts.std()*len(I)**.5, 2)
    d["med_mo"] = round(mo.sum().median()); d["neg_mo"] = int((mo.sum() < 0).sum()); d["nmo"] = mo.ngroups
    return d
def verdict(d, b):
    f = [p for p in P if not (d[p][1] > b[p][1] and d[p][2] > b[p][2])] + ([] if d["worst"] >= b["worst"] else ["worst"])
    return "PASS" if not f else "fails " + ",".join(f)
if __name__ == "__main__":
    # data check 2026
    x = pd.Series(1, index=IDX[(IDX >= "2026-01-01")]); dd = x.groupby(x.index.tz_convert("America/New_York").date).size()
    bd = pd.bdate_range("2026-01-01", IDX[-1].date()); miss = [d for d in bd.date if d not in dd.index]
    print("data", IDX[0], IDX[-1], "| 2026 weekdays missing:", len(miss), miss[:40])
    cb = pd.Series(cashbar, index=IDX); cbd = cb[cb].groupby(IDX[cb].tz_convert("America/New_York").date).size()
    print("cash-session days with <78 bars, by year:", pd.Series([d.year for d, v in cbd.items() if v < 78]).value_counts().sort_index().to_dict())
    b = st(run()); print("BASE", b)
    W = {"W1 10:00-15:59": (600, 960), "W2 10:00-10:59": (600, 660), "W3 15:00-15:59 (register reading)": (900, 960), "W0 all trades": (0, 2000)}
    X = {"X1": (25.0, 2.0), "X2": (25.0, 3.0), "X3": (50.0, 1.0), "X4": (None, None)}
    for wn, w in W.items():
        for xn, xv in X.items():
            if wn.startswith("W0") and xn != "X4": continue
            t = run(w, xv); d = st(t); print(wn, xn, "inwin", int(t.inw.sum()), d, "->", verdict(d, b), flush=True)
    for xn in ("X3", "X4"):
        d = st(run((600, 960), X[xn], fm="actual")); print("W1", xn, "fill minute = actual bar i+1", d, "->", verdict(d, b))
