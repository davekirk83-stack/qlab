"""Doc 478 - the dip-in-an-uptrend rules on commodities.  FIXED BEFORE THE RUN.
DK 20 Dec: "we hardly worked on these, and never looked at any of the many many others". Gold carries a third of the daily books' profit at real dealing times.
RULES: RSI4L (above the 200-day, RSI(4) below 35 -> buy next open; out at the open after RSI(4) above 55 or 10 days; stop 3 ATR) and RSI4 (the same, below 25).
DATA: data_commod/*.csv (Yahoo front-month futures, not the ETFs), from 2001. Front-month series jump at contract rolls: noise in both directions, not removed.
COST: 0.10% spread a round trip (IG commodity spreads are wider than index spreads) + 0.025% a calendar night.
Periods: 2001-2009, 2010-2018, 2019-2026.
PASS (candidate for the DEMO book): net positive in all three periods, at least 30 trades in each, t of at least 2.0 overall.
About 50 cells are tried, so two or three passes by luck would be normal: passes are a short list to look at, judged against how many pass and the pooled figure."""
import glob, os, numpy as np, pandas as pd
src = open("src/research/russell_improve.py").read(); exec(src[src.index("import glob"):src.index("D = {m: prep")])
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def rawc(p):
    d = pd.read_csv(p, index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d.columns = [c.lower() for c in d.columns]; d = d[~d.index.duplicated()][["open", "high", "low", "close"]].dropna(); return d[(d.close > 0) & (d.low > 0)]
PER = (("2001-09", "2001-01-01", "2010-01-01"), ("2010-18", "2010-01-01", "2019-01-01"), ("2019-26", "2019-01-01", "2027-01-01")); passed = []; POOL = {"RSI4L": [], "RSI4": []}
P("market        book   n    net    t   | 2001-09 n net | 2010-18 n net | 2019-26 n net | verdict")
for p in sorted(glob.glob("data_commod/*.csv")):
    m = os.path.basename(p)[:-4]
    if m.startswith("ETF_"): continue
    try: d = prep(rawc(p))
    except Exception as e: P(m, "unreadable", str(e)[:60]); continue
    if len(d) < 1500: continue
    for bk, v in (("RSI4L", "R0"), ("RSI4", "R1")):
        T = run(d, "RSI4L", v); T = T[(T.leg == 0) & (T.t >= "2001-01-01")].copy(); T["net"] = T.net - 0.06      # 0.10% spread instead of 0.04%
        if len(T) < 20: continue
        t = T.net.mean() / T.net.std() * np.sqrt(len(T)); cells = [T[(T.t >= a) & (T.t < z)] for _, a, z in PER]
        ok = all(len(c) >= 30 and c.net.mean() > 0 for c in cells) and t >= 2.0; POOL[bk].append(T.assign(m=m))
        P(f"{m:13s} {bk:6s} {len(T):4d} {T.net.mean():+.3f} {t:+5.1f} | " + " | ".join(f"{len(c):3d} {c.net.mean():+.3f}" if len(c) else "  0       " for c in cells) + f" | {'PASS' if ok else '-'}")
        if ok: passed.append(f"{m} {bk}")
for bk, L in POOL.items():
    X = pd.concat(L); P(f"POOLED {bk}: n {len(X)} net {X.net.mean():+.3f}% | " + " | ".join(f"{nm} {X[(X.t >= a) & (X.t < z)].net.mean():+.3f}" for nm, a, z in PER) + f" | markets with a positive total: {int((X.groupby('m').net.sum() > 0).sum())} of {X.m.nunique()}")
P("PASSED: " + (", ".join(passed) or "none"))
open("runs/research/widen_commod.txt", "w").write("\n".join(out) + "\n")
