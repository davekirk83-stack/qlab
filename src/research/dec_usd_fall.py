"""Doc 380C — DECEMBER USD FALL INTO YEAR-END (POST-HOC LEAD from 380B, registered before this run). 380B's December-only subset (TEST 2014-26, n 12) showed the opposite of the prediction:
the USD basket FELL from close Q-5 to close Q in all 12 Decembers (SQUEEZE long-USD net -52.6bp, hit 0%). This is a post-hoc subset, so it is only a lead; it is confirmed on data it was found on? NO - it is confirmed
ONLY on data it was not found on: TRAIN Decembers 2004-2013 (10 years) and, per pair, the same direction.
RULE (fixed now): SHORT the 5-pair USD basket (same basket/costs/date code as qend_usd_squeeze.py: 1.5bp round trip + 1bp per calendar night per pair), close of the 5th observed day before the last observed day of December to that last day.
PASS (confirmation on TRAIN 2004-2013): net mean per trade > 0, at least 7 of 10 Decembers positive, at least 4 of 5 pairs individually net > 0. Also reported: the found sample (2014-26), the same window in Mar/Jun/Sep (control: if USD falls in
every quarter-end it is a generic quarter-end drift, not a December effect), and the Dec 31 -> Jan 3 turn (RELEASE leg).
Verdict: confirmation pass -> PAPER TRACKING for 31 Dec 2026 (and demo build); fail -> closed as a coincidence."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qend_usd_squeeze as q
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
cs = {p: q.load(p) for p in q.PAIRS}; idx = cs["USDJPY"].index
def run(months, lo, hi, label, e=-5, x=0, side=-1):
    Qs = [d for d in q.qdates(idx, months, 2004, 2026) if lo <= str(d.date()) <= hi]
    rows = []; per = {p: [] for p in q.PAIRS}
    for Q in Qs:
        rs = []; ds = []
        for p, s in q.PAIRS.items():
            r = q.pair_trade(cs[p], Q, s, e, x)
            if r is None: continue
            R, d, a, b = r; rs.append(s * R); ds.append(d); per[p].append(side * s * R - q.FIX - q.NIGHT * d)
        if rs: rows.append((Q, side * np.mean(rs) - q.FIX - q.NIGHT * np.mean(ds)))
    net = np.array([v for _, v in rows]); n = len(net)
    if n == 0: print(label, "n 0"); return
    t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    print(f"{label:34s} n {n:2d} net {net.mean()*1e4:+7.1f}bp  years positive {int((net>0).sum())}/{n}  t {t:+.2f}  worst {net.min()*1e4:+.1f} | pairs net>0: " + " ".join(f"{p}:{np.mean(v)*1e4:+.0f}" for p, v in per.items() if v))
    return net, per
print("--- CONFIRMATION (TRAIN Decembers, the rule) ---"); a = run((12,), "2004-01-01", "2013-12-31", "SHORT USD Dec Q-5..Q  TRAIN 2004-13")
print("--- found sample (for reference) ---"); run((12,), "2014-01-01", "2026-12-16", "SHORT USD Dec Q-5..Q  2014-26")
print("--- control: other quarter-ends ---")
for m, nm in ((3, "Mar"), (6, "Jun"), (9, "Sep")):
    run((m,), "2004-01-01", "2013-12-31", f"SHORT USD {nm} Q-5..Q TRAIN"); run((m,), "2014-01-01", "2026-12-16", f"SHORT USD {nm} Q-5..Q 2014-26")
print("--- Dec 31 turn: LONG USD Q..Q+3 ---"); run((12,), "2004-01-01", "2013-12-31", "LONG USD Dec Q..Q+3 TRAIN", e=0, x=3, side=+1); run((12,), "2014-01-01", "2026-12-16", "LONG USD Dec Q..Q+3 2014-26", e=0, x=3, side=+1)
print("--- per December, SHORT USD Q-5..Q, basket gross bp ---")
for y in range(2004, 2026):
    Q = [d for d in q.qdates(idx, (12,), y, y)]
    if not Q: continue
    rs = [s * r[0] for p, s in q.PAIRS.items() for r in [q.pair_trade(cs[p], Q[0], s, -5, 0)] if r]
    if rs: print(y, f"{-np.mean(rs)*1e4:+.0f}", end=" | ")
print()
