"""Doc 302 (DK 1 Dec 15:35 "Stop cutting corners"): the three AuclairsDad components we only hold as one-liners, built from STANDARD
definitions (DK has none of his posts describing them) and added one at a time, default-off, to the faithful stack of docs 227/256
(regime 16x15m regression + coil + Ignition breakout + raw conviction, his panel exits, governors, Tue/Wed off), on TRUE CME order flow
(Databento aggressor side, 8 Mar - 20 Nov 2026) laid on our IG US Tech 100 5-min bars, all hours (ex his skip hours).
  CUSUM  (his "holy grail: balance between a momentum signal and regime change - CUSUM path with cooloff"): Page's two-sided CUSUM on
         5-min returns standardised by their 100-bar sd, k=0.5, h=4; an alarm in direction D opens a CUSUM path entry in D only if the
         momentum signal agrees (HTF EMA20/50 = D); then both sums reset and the path cools off 12 bars.
  ABSORB (his "union-find absorption zones suppress entries"): an absorption bar = volume >= 70th pct of the prior day, range <= 40th pct,
         |delta share| >= 0.05 (his threshold) and price did NOT move with the delta (close-open opposite to delta or < 10% of range). Overlapping absorption
         bar ranges within the last day are merged by union-find into zones. A long is blocked if a zone built by absorbed BUYING (passive
         sellers) sits within 1 ATR above the entry; a short if a zone from absorbed SELLING sits within 1 ATR below.
  MR     (his "mean reversion buys where the other three take profit", "only when there is NO regime"): regime off, close >= 2 sd from the
         60-bar mean AND the delta share fading (|share| below its 6-bar average) -> fade to the 60-bar mean, stop 45.
Verdicts are NOT given on these until matched to his own descriptions (none available); this records what the standard versions do."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
fs = sorted(f for f in glob.glob("data_nq_cache/nq_true_delta_5m*.csv.gz") if "partial" not in f)
t = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); t = t[~t.index.duplicated()].sort_index()
t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); lo, hi = t.index[0], t.index[-1]; inwin = (d.index >= lo) & (d.index <= hi)
print(f"true flow {lo} -> {hi}; coverage of our bars {d.index[inwin].isin(t.index).mean():.0%}", flush=True)
dd = d.copy(); m = dd.index.isin(t.index) & inwin; dd.loc[m, "delta"] = t.delta.reindex(dd.index[m]).values; dd.loc[m, "vol"] = t.vol.reindex(dd.index[m]).values
F = P7.features(dd); a = F.atr.values; ds = F.dshare.values; htf = F.htf.values; C_, O_, H_, L_ = F.close.values, F.open.values, F.high.values, F.low.values
V = F.vol.values if "vol" in F else dd.vol.reindex(F.index).values; DL = F.delta.values; N = len(F); dow = lt.dayofweek.values
rng = H_ - L_; loc = np.where(rng > 0, (C_ - L_) / np.where(rng > 0, rng, 1), 0.5)
brk = F.sig.values * (RNG20 <= 4.0 * a)
conv = np.where((ds >= 0.087) & (loc >= 0.7) & (htf == 1), 1, np.where((ds <= -0.087) & (loc <= 0.3) & (htf == -1), -1, 0))
# --- CUSUM path
r = np.r_[0, np.diff(np.log(C_))]; sd = pd.Series(r).rolling(100).std().shift(1).values; z = np.where(sd > 0, r / sd, 0)
cus = np.zeros(N, int); sp = sn = 0.0; cool = 0
for i in range(N):
    if cool: cool -= 1; continue
    if not np.isfinite(z[i]): continue
    sp = max(0.0, sp + z[i] - 0.5); sn = max(0.0, sn - z[i] - 0.5)
    if sp > 4 or sn > 4:
        D = 1 if sp > 4 else -1; sp = sn = 0.0; cool = 12
        if htf[i] == D: cus[i] = D
# --- absorption zones (union-find over the last day's absorption bars)
day = 288; vq = pd.Series(V).rolling(day, min_periods=100).quantile(0.7).shift(1).values; rq = pd.Series(rng).rolling(day, min_periods=100).quantile(0.4).shift(1).values
moved_with = np.sign(C_ - O_) == np.sign(DL); prog = np.abs(C_ - O_) >= 0.1 * np.where(rng > 0, rng, 1)
absb = (V >= vq) & (rng <= rq) & (np.abs(ds) >= 0.05) & ~(moved_with & prog)
blockL = np.zeros(N, bool); blockS = np.zeros(N, bool)
ab_ix = np.where(absb)[0]; k0 = 0
for i in range(N):
    while k0 < len(ab_ix) and ab_ix[k0] < i - day: k0 += 1
    cand = ab_ix[k0:np.searchsorted(ab_ix, i)]          # absorption bars strictly before i within the last day
    if not len(cand) or not np.isfinite(a[i]): continue
    lo_, hi_, sg = L_[cand], H_[cand], np.sign(DL[cand])
    par = list(range(len(cand)))
    def fnd(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    order = np.argsort(lo_)
    for p_, q_ in zip(order[:-1], order[1:]):
        if lo_[q_] <= hi_[p_] and sg[p_] == sg[q_]: par[fnd(q_)] = fnd(p_)
    zones = {}
    for j in range(len(cand)):
        rt = fnd(j); zl, zh, zs = zones.get(rt, (lo_[j], hi_[j], sg[j])); zones[rt] = (min(zl, lo_[j]), max(zh, hi_[j]), zs)
    for zl, zh, zs in zones.values():
        if zs > 0 and 0 <= zl - C_[i] <= a[i]: blockL[i] = True     # absorbed buying above = passive sellers = wall over a long
        if zs < 0 and 0 <= C_[i] - zh <= a[i]: blockS[i] = True     # absorbed selling below = passive buyers = floor under a short
# --- mean reversion, no regime
mu = pd.Series(C_).rolling(60).mean().values; sdp = pd.Series(C_).rolling(60).std().values; zz = np.where(sdp > 0, (C_ - mu) / sdp, 0)
fade = np.abs(ds) < pd.Series(np.abs(ds)).rolling(6).mean().shift(1).values
mr = np.where((zz >= 2) & fade, -1, np.where((zz <= -2) & fade, 1, 0)) * (REG == 0)
def judge(name, s, stop, tgt, cap):
    okk = (s != 0) & np.isfinite(a) & EL & ~np.isin(dow, (1, 2)) & inwin; ix = np.where(okk)[0]
    if not len(ix): print(f"{name:52} n0", flush=True); return
    sf = lambda x, ix=ix: sigframe(F.index[ix], s[ix].astype(int), "market", np.nan, stop[ix], tgt[ix], cap, dist=True)
    key = f"ADMISS {name}"; G.judge(key, dd, sf, manage=ign_manage)
    tr = pd.read_csv(f"{G.OUT}/{key.replace(' ', '_').replace('/', '-')}_trades.csv", parse_dates=["t"]); tr = tr[(tr.t >= lo) & (tr.t <= hi)]
    mid = lo + (hi - lo) / 2; mo = tr.groupby(tr.t.dt.to_period("M")).pts.sum(); tt = tr.pts.mean() / tr.pts.std() * np.sqrt(len(tr)) if len(tr) > 2 else np.nan
    line = f"{name:52} n {len(tr):4} pts/trade {tr.pts.mean():+6.2f} t {tt:+.2f} win {100*(tr.pts>0).mean():.0f}% | early {tr[tr.t<mid].pts.mean():+.2f} / late {tr[tr.t>=mid].pts.mean():+.2f} | months+ {(mo>0).sum()}/{len(mo)}"
    print(line, flush=True); OUT.append(line)
OUT = []; ST = np.maximum(P7.STOP, P7.V11_STOP_ATR * a); TG = P7.TGT_ATR * a
base = np.where(np.where(REG == brk, brk, 0) != 0, np.where(REG == brk, brk, 0), np.where(REG == conv, conv, 0))
withc = np.where(base != 0, base, cus)
block = lambda s: np.where(((s > 0) & blockL) | ((s < 0) & blockS), 0, s)
print(f"bars {N}; absorption bars {absb[inwin].sum()}; CUSUM path signals {np.count_nonzero(cus[inwin])}; MR signals {np.count_nonzero(mr[inwin])}", flush=True)
judge("faithful stack (breakout + conviction)", base, ST, TG, P7.CAP)
judge("+ CUSUM path", withc, ST, TG, P7.CAP)
judge("CUSUM path alone", cus, ST, TG, P7.CAP)
judge("faithful stack + absorption block", block(base), ST, TG, P7.CAP)
judge("+ CUSUM + absorption block", block(withc), ST, TG, P7.CAP)
judge("mean reversion, no regime (alone)", mr.astype(int), np.full(N, P7.STOP), np.abs(C_ - mu), 36)
open("runs/research/ad_missing_parts.txt", "w").write("\n".join(OUT))
