"""Checker 460: Score analysis (claims A, B and stress tests 1-5). My own period splits, statistics and verdict logic. Usage: score_analysis.py PKL"""
import sys, pickle, numpy as np, pandas as pd
D = pickle.load(open(sys.argv[1], "rb")); TR = D["trades"]; cnt = D["daycount"]; TC = D["tradeclean"]
CLEAN = set(cnt[cnt >= 78].index)
def prep(k):
    t = TR[k].copy(); t["t"] = pd.to_datetime(t.t, utc=True); n = t.t.dt.tz_convert("America/New_York")
    t["day"] = n.dt.strftime("%Y-%m-%d"); t["fm"] = n.dt.hour * 60 + n.dt.minute + 5; t["clean"] = t.day.isin(CLEAN).values; t["tclean"] = TC[k]
    t["ym"] = t.t.dt.strftime("%Y-%m"); t["yr"] = t.t.dt.year; return t
T = {k: prep(k) for k in TR}
def tstat(x): x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else float("nan")
PER = {"2020-25": ("2020", "2026"), "2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026 Jan-Jul": ("2026", "2026-08-01"), "2026 Aug-Dec": ("2026-08-01", "2027")}
def seg(t, p): a, b = PER[p]; return t[(t.t >= a) & (t.t < b)]
def line(k, flt=None):
    t = T[k]; t = t if flt is None else t[t[flt]]
    I = seg(t, "2020-25"); ho = seg(t, "2026 Aug-Dec"); gap = seg(t, "2026 Jan-Jul")
    return dict(run=k, n=len(I), mean=round(I.pts.mean(), 2), t=round(tstat(I.pts), 2), total=round(I.pts.sum()), h1=round(seg(t, "2020-22").pts.mean(), 2), h2=round(seg(t, "2023-25").pts.mean(), 2),
                worst_m=round(I.groupby("ym").pts.sum().min(), 1), janjul_n=len(gap), janjul=round(gap.pts.mean(), 2), hold_n=len(ho), hold=round(ho.pts.mean(), 2), hold_t=round(tstat(ho.pts), 2), hold_tot=round(ho.pts.sum()))
def rule(v, c):   # registered rule, written out by me
    return [v["mean"] > c["mean"], v["h1"] > c["h1"], v["h2"] > c["h2"], v["hold"] > c["hold"], v["worst_m"] >= c["worst_m"]]
pd.set_option("display.width", 250)
print("unclean weekdays (fewer than 78 cash bars), share by period:")
wd = pd.Series(D["weekdays"]); wd = wd[wd.isin(cnt.index)]
for lab, a, b in (("2020-25", "2020", "2026"), ("2026 Jan-Jul", "2026-01", "2026-08"), ("Aug", "2026-08", "2026-09"), ("Sep", "2026-09", "2026-10"), ("Oct", "2026-10", "2026-11"), ("Nov", "2026-11", "2026-12"), ("Dec", "2026-12", "2027")):
    x = wd[(wd >= a) & (wd < b)]; print(f"  {lab:13s} days with any cash bar {len(x):5d}  unclean {(~x.isin(CLEAN)).mean():.0%}")
for flt, nm in ((None, "ALL DAYS"), ("clean", "CLEAN DAYS (78 cash bars)"), ("tclean", "CLEAN TRADES (no missing bar from signal to +3h / 15:55)")):
    print(f"\n=== {nm}")
    R = pd.DataFrame([line(k, flt) for k in T]); print(R.to_string(index=False))
    c = R.iloc[0]
    for _, r in R.iloc[1:].iterrows():
        ok = rule(r, c); print(f"  {r.run:16s} {'PASS' if all(ok) else 'fail'} [mean,h1,h2,hold,worst] {[bool(x) for x in ok]}  d_mean {r['mean']-c['mean']:+.2f} d_total {r.total-c.total:+d}  hold d_total {r.hold_tot-c.hold_tot:+d}")
# ---------- stress 1: hold-out, paired by day
def daily(k, flt=None):
    t = T[k]; t = t if flt is None else t[t[flt]]; return t.groupby("day").pts.sum()
def paired(kv, kc, a, b, flt=None, days=None):
    v, c = daily(kv, flt), daily(kc, flt); ix = sorted(set(v.index) | set(c.index)); d = (v.reindex(ix).fillna(0) - c.reindex(ix).fillna(0)); d = d[(d.index >= a) & (d.index < b)]
    if days is not None: d = d[d.index.isin(days)]
    return d
print("\n=== STRESS 1  S3 minus S0, DAILY points difference (days where either traded); t on all such days, and on days where the difference is not zero")
for lab, a, b in (("2020-22", "2020", "2023"), ("2023-25", "2023", "2026"), ("2026 Jan-Jul", "2026-01", "2026-08"), ("2026 Aug-Dec", "2026-08", "2027")):
    for flt in (None, "clean"):
        d = paired("S3 10:00-10:29", "S0", a, b); 
        if flt: d = d[d.index.isin(CLEAN)]
        nz = d[d != 0]
        print(f"  {lab:13s} {'clean days' if flt else 'all days  '}  days {len(d):5d}  sum {d.sum():+8.0f}  mean/day {d.mean():+6.2f}  t {tstat(d):+5.2f} | changed days {len(nz):4d}  mean {nz.mean():+6.2f}  t {tstat(nz):+5.2f}  share>0 {(nz>0).mean():.0%}")
print("\n  hold-out by month (signal month, UTC):   S0 n/mean/total | S3 n/mean/total | S3-S0 total      ... all days, then clean days")
for flt in (None, "clean"):
    for mth in ("2026-08", "2026-09", "2026-10", "2026-11", "2026-12"):
        a = T["S0"]; b = T["S3 10:00-10:29"]
        if flt: a = a[a[flt]]; b = b[b[flt]]
        a = a[a.ym == mth]; b = b[b.ym == mth]
        print(f"  {'clean' if flt else 'all  '} {mth}  S0 {len(a):3d} {a.pts.mean():+6.2f} {a.pts.sum():+7.0f} | S3 {len(b):3d} {b.pts.mean():+6.2f} {b.pts.sum():+7.0f} | d_total {b.pts.sum()-a.pts.sum():+7.0f}  mean better: {b.pts.mean() > a.pts.mean()}")
print("\n  REMOVED TRADES = S0 trades filled 10:00-10:29 NY (taken straight from the live run)")
s0 = T["S0"]; rm = s0[(s0.fm >= 600) & (s0.fm < 630)]; rest = s0[~((s0.fm >= 600) & (s0.fm < 630))]
for flt, nm in ((None, "all days"), ("clean", "clean days"), ("unclean", "UNCLEAN days")):
    for p in PER:
        x = seg(rm, p); y = seg(rest, p)
        if flt == "clean": x = x[x.clean]; y = y[y.clean]
        if flt == "unclean": x = x[~x.clean]; y = y[~y.clean]
        if len(x) == 0: continue
        print(f"  {nm:12s} {p:13s} removed n {len(x):4d} mean {x.pts.mean():+6.2f} t {tstat(x.pts):+5.2f} total {x.pts.sum():+7.0f} win {(x.pts>0).mean():.0%} | all other S0 trades n {len(y):4d} mean {y.pts.mean():+5.2f}")
h = seg(s0, "2026 Aug-Dec"); print("  hold-out S0 exits on unclean days:", h[~h.clean].how.value_counts().to_dict(), "| clean days:", h[h.clean].how.value_counts().to_dict())
print("  hold-out S0: all-days mean by clean flag:", h.groupby("clean").pts.agg(["count", "mean", "sum"]).round(2).to_dict("index"))
# ---------- stress 3: by year
print("\n=== STRESS 3  by year: removed trades (S0 fills 10:00-10:29) and S3 minus S0 total points")
for y in range(2020, 2027):
    x = rm[rm.yr == y]; a = s0[s0.yr == y]; b = T["S3 10:00-10:29"]; b = b[b.yr == y]
    print(f"  {y}  removed n {len(x):3d} mean {x.pts.mean():+6.2f} t {tstat(x.pts):+5.2f} total {x.pts.sum():+7.0f} | S0 n {len(a)} mean {a.pts.mean():+5.2f} | S3 n {len(b)} mean {b.pts.mean():+5.2f} | S3-S0 total {b.pts.sum()-a.pts.sum():+7.0f}")
# ---------- stress 2: neighbours summarised above; removed-trade means for each neighbour window
print("\n=== STRESS 2  S0 trades by fill time, 15-minute buckets 09:30-11:14 NY: n / mean, 2020-22 | 2023-25 | 2026 Aug-Dec all | Aug-Dec clean")
for lo in range(570, 675, 15):
    x = s0[(s0.fm >= lo) & (s0.fm < lo + 15)]; f = lambda z: f"{len(z):4d} {z.pts.mean():+6.2f}" if len(z) else "   0    nan"
    hh = seg(x, "2026 Aug-Dec"); print(f"  {lo//60:02d}:{lo%60:02d}  {f(seg(x,'2020-22'))} | {f(seg(x,'2023-25'))} | {f(hh)} | {f(hh[hh.clean])}")
# ---------- stress 4: drop 10 best and 10 worst days
print("\n=== STRESS 4  2020-25 gain of S3 over S0 without the extreme days")
d = paired("S3 10:00-10:29", "S0", "2020", "2026"); o = d.sort_values()
print(f"  all days: sum {d.sum():+.0f} over {len(d)} days ({(d!=0).sum()} changed)")
print(f"  10 most helpful days sum {o[-10:].sum():+.0f}; 10 most harmful days sum {o[:10].sum():+.0f}")
print(f"  without the 10 most helpful: {o[:-10].sum():+.0f};  without both tails: {o[10:-10].sum():+.0f} (t on changed days {tstat(o[10:-10][o[10:-10]!=0]):.2f});  without the 25 most helpful: {o[:-25].sum():+.0f}")
rd = seg(rm, "2020-25").groupby("day").pts.sum().sort_values()
print(f"  removed trades by day: total {rd.sum():+.0f} on {len(rd)} days; without their 10 worst days {rd[10:].sum():+.0f}; without 10 worst and 10 best {rd[10:-10].sum():+.0f}; median day {rd.median():+.1f}; share of days negative {(rd<0).mean():.0%}")
for half in ("2020-22", "2023-25"):
    a, b = PER[half]; dd = d[(d.index >= a) & (d.index < b)].sort_values(); print(f"  {half}: gain {dd.sum():+.0f}; without 10 most helpful days {dd[:-10].sum():+.0f}; without both tails {dd[10:-10].sum():+.0f}")
dh = paired("S3 10:00-10:29", "S0", "2026-08", "2027"); dh = dh[dh.index.isin(CLEAN)].sort_values(); print(f"  hold-out clean days: gain {dh.sum():+.0f} on {(dh!=0).sum()} changed days; best 3 days {dh[-3:].round(0).to_dict()}; worst 3 {dh[:3].round(0).to_dict()}; without best 3: {dh[:-3].sum():+.0f}")
# ---------- stress 5: mechanism
print("\n=== STRESS 5  removed trades by exact fill time (2020-25; then hold-out clean days)")
for fmn in range(600, 630, 5):
    x = seg(rm[rm.fm == fmn], "2020-25"); hh = seg(rm[rm.fm == fmn], "2026 Aug-Dec"); hh = hh[hh.clean]
    print(f"  fill {fmn//60:02d}:{fmn%60:02d}  n {len(x):3d} mean {x.pts.mean():+6.2f} t {tstat(x.pts):+5.2f} total {x.pts.sum():+7.0f} stopped {(x.how=='stop').mean():.0%} | 2020-22 {seg(x,'2020-22').pts.mean():+6.2f}  2023-25 {seg(x,'2023-25').pts.mean():+6.2f} | hold clean n {len(hh)} mean {hh.pts.mean():+6.2f}")
# crude release-day proxy: ISM manufacturing = 1st US business day of the month, ISM services = 3rd; JOLTS / confidence not dated here
bd = pd.Series(sorted(set(s0.day))); g = bd.groupby(bd.str[:7]).cumcount() + 1; rank = dict(zip(bd, g))
x = seg(rm, "2020-25").copy(); x["bdn"] = x.day.map(rank); ism = x[x.bdn.isin([1, 3])]; oth = x[~x.bdn.isin([1, 3])]
print(f"  ISM-day proxy (1st and 3rd trading day of month): n {len(ism)} mean {ism.pts.mean():+.2f} t {tstat(ism.pts):+.2f} | every other day: n {len(oth)} mean {oth.pts.mean():+.2f} t {tstat(oth.pts):+.2f}")
print("  blocking only the 10:00 fill (F1) or only 10:05-10:29 (F2): see table rows F1/F2 above")
