"""389B-2 REFINEMENT: trade the peer's OWN earnings reaction using the leader's reaction (surprise correlation). RULES AND PASS MARKS FIXED BEFORE THE RUN (19 Dec 2026).
Why: 389B (drift after the leader's day, 5 and 20 days) found gross ~0 (+0.04% signed over 5 days; net -0.16% after 20bp). The mechanism that is left is the
peer's own report: if neighbours' news is correlated, the peer's coming earnings move should lean the leader's way, and report dates are announced days ahead
so a calendar-known entry is possible.
RULES: same universe, leaders (|R|>=4%, vol>=3x), 5 peers by prior-year correlation, same peer filters as peer_earnings_389.py (peer had no event in previous 40
days, volume ratio on leader day < 2). The peer's own report day = first day in d+1..d+20 with volume >= 3x its 60-day median (volume ONLY: no condition on the size or
direction of the move, so the selection cannot see the outcome). Entry = close of the day before that spike day (right for before-open and after-close reporters),
exit = close of the spike day. Return = sign(leader R) x (peer return - equal-weight universe return) - 0.20% round trip. Control: far group (ranks 100-104). Report-date
knowledge: the calendar is public in advance; the volume spike stands in for it (caveat: if a report lands after close the volume spike is the NEXT day, the same
entry rule holds).
TRAIN 2006-2015, TEST 2016-2026 (TESTa 2016-20, TESTb 2021-26). Pass marks as 389B: M1 money in TRAIN, TEST, TESTa, TESTb; M2 peers minus far > 0 in TRAIN and TEST and peer positive in >= 60% of years; M3 date-clustered t.
"""
import sys; sys.argv = [sys.argv[0]]
exec(open("src/research/peer_earnings_389.py").read().split("rows = []; Hs = (5, 20)")[0])
rows = []
spike = vr >= 3
for t in ev.columns:
    for d in ev.index[ev[t]]:
        i = dates.get_loc(d)
        if d < pd.Timestamp("2006-01-01") or i + 25 >= len(dates): continue
        if (d.year, t) not in peers or t not in members(d): continue
        s = np.sign(R.at[d, t]); mset = members(d)
        for grp, lst in zip(("peer", "far"), peers[(d.year, t)]):
            for p in lst:
                if p not in mset or anyrecent.at[d, p] or not (vr.at[d, p] < 2): continue
                w = spike[p].iloc[i + 2:i + 21]  # spike day j in d+2..d+20, entry j-1 >= d+1
                if not w.any(): continue
                j = dates.get_loc(w.index[w.values.argmax()])
                a, b = C.at[dates[j - 1], p], C.at[dates[j], p]
                if np.isnan(a) or np.isnan(b): continue
                rows.append((d, t, p, grp, 1, s, R.at[d, t], s * ((b / a - 1) - mkt.iloc[j]) - 0.002))
D = pd.DataFrame(rows, columns=["d", "leader", "peer", "grp", "H", "sign", "R", "net"]); D.to_csv("runs/research/peer389b_events.csv", index=False)
print("rows", len(D))
P = {"TRAIN": ("2006-01-01", "2016-01-01"), "TEST": ("2016-01-01", "2027-01-01"), "TESTa": ("2016-01-01", "2021-01-01"), "TESTb": ("2021-01-01", "2027-01-01")}
def tst(x):
    g = x.groupby("d").net.mean(); return g.mean() * 100, (g.mean() / g.std() * np.sqrt(len(g))) if len(g) > 2 else np.nan, len(g)
res = {}
for grp in ("peer", "far"):
    for lab, (a, b) in P.items():
        x = D[(D.grp == grp) & (D.d >= a) & (D.d < b)]; m, t, n = tst(x); res[(grp, lab)] = m
        print(f"{grp:4s} {lab:6s} rows {len(x):6d} dates {n:4d} | signed net {m:+6.2f}% (gross {m+0.2:+.2f}%) | t {t:5.2f}")
x = D[D.grp == "peer"]; yy = x.groupby(x.d.dt.year).net.mean() * 100; print("peer by year", yy.round(2).to_dict(), "years positive", int((yy > 0).sum()), "of", len(yy))
for sg, nm in ((1, "leader UP"), (-1, "leader DOWN")):
    for lab in ("TRAIN", "TEST"):
        a, b = P[lab]; z = D[(D.grp == "peer") & (D.sign == sg) & (D.d >= a) & (D.d < b)]; m, t, n = tst(z); print(f"{nm:12s} {lab} signed net {m:+.2f}% t {t:.2f} dates {n}")
m1 = all(res[("peer", k)] > 0 for k in P); m2 = res[("peer", "TRAIN")] > res[("far", "TRAIN")] and res[("peer", "TEST")] > res[("far", "TEST")] and (yy > 0).mean() >= 0.6
print(f"M1 money {'PASS' if m1 else 'FAIL'} | M2 specific {'PASS' if m2 else 'FAIL'}")
