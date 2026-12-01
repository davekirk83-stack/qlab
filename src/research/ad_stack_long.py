"""Doc 285 fixes, finally done (DK 1 Dec 23:40 "Ffs"): AuclairsDad's faithful stack (docs 227/256: 16x15m regression regime, coil +
Ignition breakout, raw conviction, his panel exits, governors, Tue/Wed off, all hours ex his skip hours) on the long NQ history 2020-26
with (1) the refilled US-session hours and (2) ONE cost model for every year: the median Dukascopy spread by New York hour measured since
Oct 2025 (when the quoted spread fell from ~3.4 to ~1.1 pts), +1 pt outside US cash hours as before - so 2020-24 are no longer charged
~2.3 pts more. The judge (src/gate.py) already fills gapped stops at the open. Output by year and 2020-23 vs 2024-26."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
nyh = lt.hour; recent = d.index >= "2025-10-01"
hmed = pd.Series(d.spread.values[recent]).groupby(nyh[recent]).median()
d["cost"] = pd.Series(nyh).map(hmed).fillna(hmed.median()).values + np.where(cash, 0.0, 1.0)
print("cost model pts by NY hour:", hmed.round(2).to_dict(), flush=True)
cov = d.index.year.value_counts().sort_index(); print("bars per year:", cov.to_dict(), flush=True)
F = P7.features(d); a = F.atr.values; ds = F.dshare.values; htf = F.htf.values; C_, O_, H_, L_ = F.close.values, F.open.values, F.high.values, F.low.values; N = len(F); dow = lt.dayofweek.values
rng = H_ - L_; loc = np.where(rng > 0, (C_ - L_) / np.where(rng > 0, rng, 1), 0.5)
brk = F.sig.values * (RNG20 <= 4.0 * a)
conv = np.where((ds >= 0.087) & (loc >= 0.7) & (htf == 1), 1, np.where((ds <= -0.087) & (loc <= 0.3) & (htf == -1), -1, 0))
for name, paths in (("breakout (doc 227 stack)", ["brk"]), ("breakout + conviction (live config)", ["brk", "conv"]), ("conviction alone", ["conv"])):
    s = np.zeros(N, int)
    for p in paths:
        v = {"brk": brk, "conv": conv}[p]; v = np.where(REG == v, v, 0); s = np.where(s == 0, v, s)
    ok = (s != 0) & np.isfinite(a) & EL & ~np.isin(dow, (1, 2)); ix = np.where(ok)[0]
    sf = lambda x, ix=ix, s=s: sigframe(F.index[ix], s[ix].astype(int), "market", np.nan, np.maximum(P7.STOP, P7.V11_STOP_ATR * a[ix]), P7.TGT_ATR * a[ix], P7.CAP, dist=True)
    key = f"ADLONG {name}"; G.judge(key, d, sf, manage=ign_manage)
    t = pd.read_csv(f"{G.OUT}/{key.replace(' ', '_').replace('/', '-').replace('(', '').replace(')', '')}_trades.csv" if False else f"{G.OUT}/{key.replace(' ', '_').replace('/', '-')}_trades.csv", parse_dates=["t"])
    y = t.groupby(t.t.dt.year).pts.agg(["count", "mean", "sum"]).round(2); a1, a2 = t[t.t < "2024-01-01"].pts, t[t.t >= "2024-01-01"].pts
    print(f"\n{name}: n {len(t)} pts/trade {t.pts.mean():+.2f} t {t.pts.mean()/t.pts.std()*np.sqrt(len(t)):+.2f} win {100*(t.pts>0).mean():.0f}% | 2020-23 {a1.mean():+.2f} (n {len(a1)}) | 2024-26 {a2.mean():+.2f} (n {len(a2)})", flush=True)
    print(y.to_string(), flush=True)
