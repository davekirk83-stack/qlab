"""Live-faithful re-run: live entry window (bar start 09:30..15:50 NY, weekdays); 3h cap in WALL-CLOCK time (engine: k=(ts-sig_ts)/300>=36);
stop updates beyond the completed bar's close are rejected (engine keeps the old stop); a bar opening through the stop fills at its open."""
import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from indep import *
T = IDX.asi8 // 10**6 if str(IDX.dtype).find("[us")>=0 else IDX.asi8 // 10**9   # seconds
def simf(sig, be_pts, trail, arm_atr, reject=True, gap=True, wall=True):
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A[i]); a = A[i]
        stop = e - s * sd; want = stop; tgt = e + s * 9 * a; best = e; armed = beon = False; r = None
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300 if wall else j - i
            if k > 36 and wall: r = (O[j], j, "cap-gap"); break          # bar after a data hole past the cap: out at its open
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if gap and ((s == 1 and O[j] < stop) or (s == -1 and O[j] > stop)): px = O[j]
                r = (px, j, "stop"); break
            if (s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt):
                px = tgt
                if gap and ((s == 1 and O[j] > tgt) or (s == -1 and O[j] < tgt)): px = O[j]
                r = (px, j, "tgt"); break
            if k >= 36: r = (C[j], j, "cap"); break
            best = max(best, H[j]) if s == 1 else min(best, L[j])
            if be_pts is not None and not beon and s * (best - e) >= be_pts:
                beon = True
                if s * (e + s * cst - want) > 0: want = e + s * cst
            if trail is not None:
                if be_pts is not None: armed = beon
                elif not armed and s * (best - e) >= arm_atr * a: armed = True
                if armed:
                    t = best - s * trail * a
                    if s * (t - want) > 0: want = t
            if (not reject or s * (C[j] - want) > 0) and s * (want - stop) > 0: stop = want
        if r is None: continue
        busy = r[1]; out.append((IDX[i], s, s * (r[0] - e) - cst, sd, r[2]))
    return pd.DataFrame(out, columns=["t", "side", "pts", "sd", "how"])
rows = []
for lab, kw in (("faithful", {}), ("faithful-no-reject", dict(reject=False)), ("wallcap-only", dict(reject=False, gap=False))):
    for k, v in V.items():
        t = simf(SIG_LIVE, *v, **kw); s_ = summ(t.assign(gap=False, mfe=0)); rows.append(dict(cfg=lab, var=k, **s_)); print(rows[-1], flush=True)
R = pd.DataFrame(rows).drop(columns=["gap_trades"]); R.to_csv("/home/claude/qlab/runs/research/checker_1219/faithful.csv", index=False); print(R.to_string())
for lab in R.cfg.unique():
    x = R[R.cfg == lab]; b = x.iloc[0]
    for _, r in x.iloc[1:].iterrows():
        ok = r.pts > b.pts and r.h1 > b.h1 and r.h2 > b.h2 and r.hold > b.hold and r.worst >= b.worst
        print(lab, r["var"], "ADOPT" if ok else "no", [r.pts > b.pts, r.h1 > b.h1, r.h2 > b.h2, r.hold > b.hold, r.worst >= b.worst])
