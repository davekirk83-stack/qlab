"""How much of V0's edge comes from exits filled at a stop level the market had already passed when the stop was set?
Modes: 'book' = research fill (stop level); 'gap' = fill at the bar open if it opened through the stop;
'reject' = live engine: a stop update beyond the completed bar's close is rejected by IG (engine keeps the old stop) - stop only moves when on the right side of the close."""
import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from indep import *
def sim2(sig, be_pts, trail, arm_atr, mode):
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A[i]); a = A[i]
        stop = e - s * sd; want = stop; tgt = e + s * 9 * a; best = e; armed = False; beon = False; r = None; passed = False
        for j in range(i + 1, min(i + 37, N)):
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                thru = (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop)
                if mode == "gap" and thru: px = O[j]
                r = (px, j, "stop", thru); break
            if (s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt): r = (tgt, j, "tgt", False); break
            best = max(best, H[j]) if s == 1 else min(best, L[j])
            if be_pts is not None and not beon and s * (best - e) >= be_pts: beon = True; want = e + s * cst if s * (e + s * cst - want) > 0 else want
            if trail is not None:
                if be_pts is not None: armed = beon
                elif not armed and s * (best - e) >= arm_atr * a: armed = True
                if armed:
                    t = best - s * trail * a
                    if s * (t - want) > 0: want = t
            if mode == "reject":
                if s * (C[j] - want) > 0 and s * (want - stop) > 0: stop = want
            else: stop = want
        if r is None:
            j = min(i + 36, N - 1)
            if j <= i + 1: continue
            r = (C[j], j, "cap", False)
        busy = r[1]; out.append((IDX[i], s, s * (r[0] - e) - cst, sd, r[2], r[3]))
    return pd.DataFrame(out, columns=["t", "side", "pts", "sd", "how", "thru"])
rows = []
for mode in ("book", "gap", "reject"):
    for k in ("V0", "V1", "V2", "V3", "V4", "V5", "V6", "V7"):
        t = sim2(SIG_RES, *V[k], mode); oo = t[t.t < "2026"]; s_ = summ(t.assign(gap=False, mfe=0))
        rows.append(dict(mode=mode, var=k, **{x: s_[x] for x in ("n", "pts", "t", "h1", "h2", "hold_n", "hold", "worst")},
                         thru_n=int(oo.thru.sum()), thru_share=round(oo.thru.mean(), 3)))
        print(rows[-1], flush=True)
R = pd.DataFrame(rows); R.to_csv("/home/claude/qlab/runs/research/checker_1219/fillcheck.csv", index=False); print(R.to_string())
