"""Check 2: how much do 33 live trades say?"""
import pandas as pd, numpy as np, math
from math import erf, sqrt
R = "/home/claude/qlab/runs/"; rng = np.random.default_rng(528)
L = pd.read_csv(R + "ig_live/score_trades.csv"); D = pd.read_csv(R + "ig_demo/score_trades.csv")
for x in (L, D): x["o"] = pd.to_datetime(x.opened, utc=True); x["sig"] = x.o.dt.floor("5min"); x["day"] = x.opened.str[:10]
Phi = lambda z: 0.5 * (1 + erf(z / sqrt(2)))
def stats(x, lab):
    p = x.pts.values; n = len(p); m = p.mean(); sd = p.std(ddof=1); t = m / sd * math.sqrt(n)
    bs = np.array([rng.choice(p, n).mean() for _ in range(20000)])
    days = [g.pts.values for _, g in x.groupby("day")]; nd = len(days)
    db = np.array([np.concatenate([days[i] for i in rng.integers(0, nd, nd)]).mean() for _ in range(20000)])
    dsum = np.array([d.sum() for d in days]); td = dsum.mean() / dsum.std(ddof=1) * math.sqrt(nd)
    ac = np.corrcoef(p[:-1], p[1:])[0, 1]; acd = np.corrcoef(dsum[:-1], dsum[1:])[0, 1]
    srt = np.sort(p)[::-1]
    print(f"{lab}: n {n} days {nd} mean {m:+.2f} sd {sd:.1f} t {t:.2f} | trade bootstrap 95% [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}] P(mean<=0) {np.mean(bs<=0):.3f}"
          f" | DAY-block bootstrap 95% [{np.percentile(db,2.5):+.1f}, {np.percentile(db,97.5):+.1f}] P(<=0) {np.mean(db<=0):.3f} | t on day sums {td:.2f} | lag-1 autocorr trades {ac:+.2f}, days {acd:+.2f}")
    print(f"   top 4 trades {srt[:4].sum():+.1f} of {p.sum():+.1f} total; without the best 2: mean {(p.sum()-srt[:2].sum())/(n-2):+.2f}; median trade {np.median(p):+.1f}; longs n {int((x.side==1).sum())} {x.pts[x.side==1].sum():+.1f}, shorts n {int((x.side==-1).sum())} {x.pts[x.side==-1].sum():+.1f}")
    for mu0 in (0.3, 0.0, 1.4, -1.0):
        z = (m - mu0) / (sd / math.sqrt(n)); print(f"   P(mean >= {m:+.1f} over {n} trades | true edge {mu0:+.1f}, sd {sd:.0f}) = {1-Phi(z):.3f} (z {z:.2f})", end="")
        # with day clustering: use the day-sum dispersion
        mu_d = mu0 * n / nd; zd = (dsum.mean() - mu_d) / (dsum.std(ddof=1) / math.sqrt(nd)); print(f" ; by day sums (10 days, t-dist approx normal) {1-Phi(zd):.3f}")
    return p
pl = stats(L, "LIVE"); stats(D, "DEMO all (7-29 Dec)"); stats(D[D.day >= "2026-12-15"], "DEMO from 15 Dec")
first4 = L[L.day <= "2026-12-18"]; rest = L[L.day > "2026-12-18"]
print(f"\nLIVE first 4 days (15-18 Dec): n {len(first4)} pts {first4.pts.sum():+.1f} ({first4.pts.mean():+.1f}/trade); last 6 days (21-29 Dec): n {len(rest)} pts {rest.pts.sum():+.1f} ({rest.pts.mean():+.1f}/trade)")
# market phase
import glob
COLS = ["ts", "open", "high", "low", "close", "vol", "delta", "spread"]
b = pd.concat([pd.read_csv(f, header=None, names=COLS) for f in sorted(glob.glob(R + "ig_live/bars_NQ_2026-12-*.csv"))]); b = b[b.ts != "ts"]; b.index = pd.to_datetime(b.ts, utc=True, format="ISO8601"); b = b[COLS[1:]].astype(float)
dc = b.close.resample("1D").last().dropna(); print("US Tech 100 daily closes (IG bars):", {k.strftime("%m-%d"): round(v) for k, v in dc["2026-12-11":].items()})
# same signals?
m = L.merge(D, on="sig", how="outer", suffixes=("_l", "_d"), indicator=True); m = m[m.sig >= "2026-12-15"]
both = m[m._merge == "both"]; lo = m[m._merge == "left_only"]; do = m[m._merge == "right_only"]
print(f"\nFrom 15 Dec: live trades {len(L)}, demo trades {int((D.day>='2026-12-15').sum())}; SAME 5-min entry bar and side: {int((both.side_l==both.side_d).sum())}; live only {len(lo)}; demo only {len(do)}")
print(f" matched pairs: live {both.pts_l.sum():+.1f} pts vs demo {both.pts_d.sum():+.1f}; corr of pts {np.corrcoef(both.pts_l, both.pts_d)[0,1]:.2f}; mean diff {(both.pts_l-both.pts_d).mean():+.1f} (entry diff side*(demo-live entry) {(both.side_l*(both.entry_d-both.entry_l)).mean():+.2f})")
print(f" live-only trades: {lo.pts_l.sum():+.1f} pts (n {len(lo)}); demo-only trades: {do.pts_d.sum():+.1f} pts (n {len(do)})")
pd.set_option("display.width", 250)
print(m[["sig", "side_l", "entry_l", "pts_l", "side_d", "entry_d", "pts_d", "_merge"]].to_string())
print("\nDEMO by period: 7-14 Dec", D[D.day < "2026-12-15"].pts.sum().round(1), "n", int((D.day < "2026-12-15").sum()), "| 15-29 Dec", D[D.day >= "2026-12-15"].pts.sum().round(1), "n", int((D.day >= "2026-12-15").sum()), "| demo first 33 trades", D.pts.iloc[:33].sum().round(1), D.gbp.iloc[:33].sum().round(2))
