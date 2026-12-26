"""Checker 460: is 'clean days only' fair? Look at the hold-out trades it throws away, and at 2026 as a whole (Jan-Jul was in neither sample)."""
import pickle, numpy as np, pandas as pd
D = pickle.load(open("/tmp/c460_score.pkl", "rb")); cnt = D["daycount"]; CLEAN = set(cnt[cnt >= 78].index)
b = pd.read_csv("/home/claude/longnq/data_nq_cache/nq_5m.csv", index_col=0); b.index = pd.to_datetime(b.index, utc=True); ny = b.index.tz_convert("America/New_York")
mm = np.asarray(ny.hour * 60 + ny.minute); dd = np.asarray(ny.strftime("%Y-%m-%d"))
def tstat(x): x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x))
def prep(k):
    t = D["trades"][k].copy(); n = t.t.dt.tz_convert("America/New_York"); t["day"] = n.dt.strftime("%Y-%m-%d"); t["fm"] = n.dt.hour * 60 + n.dt.minute + 5; t["clean"] = t.day.isin(CLEAN); return t
s0 = prep("S0"); s3 = prep("S3 10:00-10:29"); rm = s0[(s0.fm >= 600) & (s0.fm < 630)]
x = rm[(rm.t >= "2026-08-01") & ~rm.clean].copy(); x["cash_bars"] = x.day.map(cnt)
def firstmiss(d):
    have = set(mm[(dd == d) & (mm >= 570) & (mm < 960)]); miss = [q for q in range(570, 960, 5) if q not in have]
    return f"{miss[0]//60:02d}:{miss[0]%60:02d}" if miss else ""
x["first_missing_bar"] = x.day.map(firstmiss); x["miss_before_13"] = x.day.map(lambda d: sum(1 for q in range(570, 780, 5) if q not in set(mm[(dd == d) & (mm >= 570) & (mm < 780)])))
print("HOLD-OUT removed trades (fills 10:00-10:29) on UNCLEAN days:"); print(x[["t", "side", "pts", "how", "cash_bars", "first_missing_bar", "miss_before_13"]].round(1).to_string(index=False))
a = x[x.miss_before_13 == 0]; c = x[x.miss_before_13 > 0]
print(f"  day's bars complete 09:30-13:00 (only the afternoon is short): n {len(a)} mean {a.pts.mean():+.1f} total {a.pts.sum():+.0f} | bars missing before 13:00: n {len(c)} mean {c.pts.mean():+.1f} total {c.pts.sum():+.0f}")
print(f"  top 3 of these 24 trades sum {x.pts.nlargest(3).sum():+.0f} of {x.pts.sum():+.0f}")
# where in the day are the missing cash bars, hold-out unclean days
u = sorted(d for d in cnt.index if d >= "2026-08-01" and d not in CLEAN and pd.Timestamp(d).weekday() < 5)
fm = pd.Series([firstmiss(d) for d in u]); print("  hold-out unclean weekdays:", len(u), "| first missing cash bar by hour:", fm.str[:2].value_counts().sort_index().to_dict(), "| median cash bars", int(np.median([cnt[d] for d in u])))
# 2026 as a whole
print("\n2026 WHOLE YEAR (Jan-Jul was never looked at when the window was picked; Aug-Dec is the registered hold-out)")
for lab, flt in (("all days", None), ("clean days", True), ("unclean days", False)):
    A = s0[s0.t >= "2026"]; B = s3[s3.t >= "2026"]; Rm = rm[rm.t >= "2026"]
    if flt is not None: A = A[A.clean == flt]; B = B[B.clean == flt]; Rm = Rm[Rm.clean == flt]
    da = A.groupby("day").pts.sum(); db = B.groupby("day").pts.sum(); ix = sorted(set(da.index) | set(db.index)); d = db.reindex(ix).fillna(0) - da.reindex(ix).fillna(0)
    print(f"  {lab:12s} live n {len(A)} mean {A.pts.mean():+.2f} total {A.pts.sum():+.0f} | blocked n {len(B)} mean {B.pts.mean():+.2f} total {B.pts.sum():+.0f} | daily diff sum {d.sum():+.0f} t {tstat(d):+.2f} | removed trades n {len(Rm)} mean {Rm.pts.mean():+.2f} t {tstat(Rm.pts):+.2f}")
# selection: the window was the worst of 13 half-hours
I = s0[s0.t < "2026"].copy(); I["hh"] = (I.fm // 30) * 30; g = I.groupby("hh").pts.agg(["count", "mean"]); g["t"] = I.groupby("hh").pts.apply(tstat); g.index = [f"{h//60:02d}:{h%60:02d}" for h in g.index]
print("\nS0 2020-25 by half hour of fill:"); print(g.round(2).T.to_string())
rng = np.random.default_rng(460); p = I.pts.values; lab = I.hh.values; obs = g.t.min(); c = 0; K = 2000
for _ in range(K):
    q = rng.permutation(p); c += min(tstat(q[lab == h]) for h in np.unique(lab)) <= obs
print(f"  worst half-hour t {obs:.2f}; chance that the worst of 13 half-hours is at least that bad if time of day meant nothing (shuffle test, {K} runs): {c/K:.0%}")
