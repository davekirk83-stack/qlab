"""Checker 416 job A: independent minute-level simulation of the AUD/CAD 4-hour Bollinger re-entry rule (D1, D1F)
with IG spread imposed on Dukascopy mid; stop resting v stop pulled 16:35-18:00 NY (faithful) v the claimed approximation."""
import glob, numpy as np, pandas as pd
P = "AUDCAD"
def rd(d): return pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{d}/{P}_20??_1m.csv.gz"))])
b = rd("data_dukas"); a = rd("data_dukas_ask")
m = b.merge(a, on="ts", suffixes=("_b", "_a")); m["ts"] = pd.to_datetime(m.ts, utc=True); m = m.drop_duplicates("ts").sort_values("ts").set_index("ts")
sc = 100.0 if m.close_b.median() > 10 else 1.0
print("rows", len(m), "median bid close raw", m.close_b.median(), "scale", sc, "median dukas spread pts", round(((m.close_a - m.close_b) / sc).median() * 1e4, 2))
mo, mh, ml, mc = [((m[f + "_a"].values + m[f + "_b"].values) / 2 / sc) for f in ("open", "high", "low", "close")]
ny = m.index.tz_convert("America/New_York"); mins = (ny.hour * 60 + ny.minute).values
sh = ny - pd.Timedelta(hours=18)
blk = (sh.floor("D") + pd.to_timedelta((sh.hour // 4) * 4, unit="h")).tz_localize(None)
off = ((sh.hour % 4) * 60 + sh.minute).values
nyday = sh.floor("D").tz_localize(None).values
df = pd.DataFrame({"blk": blk, "mo": mo, "mh": mh, "ml": ml, "mc": mc, "i": np.arange(len(m)), "off": off})
g = df.groupby("blk")
q = pd.DataFrame({"o": g.mo.first(), "h": g.mh.max(), "l": g.ml.min(), "c": g.mc.last(), "n": g.mo.size(), "i0": g.i.first(), "i1": g.i.last()})
q["e"] = df[df.off >= 15].groupby("blk").i.first()
q = q[(q.n >= 60)].dropna(); q["e"] = q.e.astype(int)
print("4h bars", len(q), q.index[0], q.index[-1])
c = q.c.values; h = q.h.values; l = q.l.values
ma = pd.Series(c).rolling(20).mean().values; sd = pd.Series(c).rolling(20).std(ddof=0).values; lo = ma - 2 * sd; hi = ma + 2 * sd
pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
W = lambda x: pd.Series(x).ewm(alpha=1 / 14, adjust=False).mean().values
atr = W(tr); pdi = 100 * W(pdm) / atr; ndi = 100 * W(ndm) / atr; s_ = pdi + ndi; adx = W(100 * abs(pdi - ndi) / np.where(s_ == 0, 1, s_))
# minute -> index of the valid bar it belongs to (or the last valid bar before it)
bar_of_min = np.searchsorted(q.i0.values, np.arange(len(m)), side="right") - 1
E_, I1 = q.e.values, q.i1.values
FIN = 0.01 / 365; PT = 1e-4
def spread(kind):
    sp = np.full(len(m), 1.5)
    if kind == "measured":
        sp[(mins >= 1000) & (mins < 1010)] = 4.0; sp[(mins >= 1010) & (mins < 1080)] = 18.5
    sp[(mins >= 1080) & (mins < 1125)] = 5.0
    return sp * PT / 2
INWIN = (mins >= 16 * 60 + 35) & (mins < 18 * 60)
def run(filt, kind, pull_stop=False, pull_limit=False, skip15=False):
    half = spread(kind); out = []; n = len(q); free_from = -1; i = 40
    for i in range(40, n - 1):
        if E_[i + 1] <= free_from: continue        # still in a position when this bar closed
        if not np.isfinite(sd[i - 1]) or (filt and not adx[i] < 25): continue
        sig = 1 if (c[i] > lo[i] and c[i - 1] < lo[i - 1]) else -1 if (c[i] < hi[i] and c[i - 1] > hi[i - 1]) else 0
        if not sig: continue
        s = E_[i + 1]; kend = min(i + 31, n - 1); e = I1[kend]; sl = slice(s, e + 1)
        ep = mo[s] + sig * half[s]; st = ep - sig * 3 * atr[i]
        hf = half[sl]; tgt = ma[bar_of_min[sl] - 1]
        if sig > 0: adv = ml[sl] - hf; fav = mh[sl] - hf; opn = mo[sl] - hf; cl = mc[sl] - hf
        else: adv = mh[sl] + hf; fav = ml[sl] + hf; opn = mo[sl] + hf; cl = mc[sl] + hf
        sact = np.ones(e + 1 - s, bool); tact = sact.copy()
        if pull_stop: sact &= ~INWIN[sl]
        if pull_limit: tact &= ~INWIN[sl]
        if skip15: sact &= off[sl] >= 15; tact &= off[sl] >= 15
        shit = sact & (sig * (adv - st) <= 0); thit = tact & (sig * (fav - tgt) >= 0)
        js = shit.argmax() if shit.any() else 10**9; jt = thit.argmax() if thit.any() else 10**9
        if js <= jt and js < 10**9: j = js; px = min(st, opn[j]) if sig > 0 else max(st, opn[j]); why = "stop"
        elif jt < 10**9: j = jt; px = max(tgt[j], opn[j]) if sig > 0 else min(tgt[j], opn[j]); why = "mid"
        else: j = e - s; px = cl[j]; why = "time"
        x = s + j; nights = int((nyday[x] - nyday[s]) / np.timedelta64(1, "D"))
        # if the exit is at the very last minute of a bar after bar i+1.., next signal bar must close at/after exit
        out.append((m.index[s], sig, sig * (px - ep) / ep - FIN * nights, why, m.index[x], int(mins[x]), nights, sig * (px - st) / ep))
        free_from = x
    return pd.DataFrame(out, columns=["t", "side", "r", "why", "tx", "xmin", "nights", "slip"])
def line(tag, x):
    xe = x.r.cumsum(); yr = x.groupby(x.t.dt.year).r.sum()
    return f"{tag:58s} n {len(x):4d} total {100*x.r.sum():+6.1f}% mean {1e4*x.r.mean():+5.1f}bp worst stretch {100*(xe-xe.cummax()).min():+5.1f}% yrs+ {int((yr>0).sum())}/{len(yr)} exits {x.why.value_counts().to_dict()}"
L = []; keep = {}
for name, f in (("D1F", True), ("D1", False)):
    for tag, kw in (("REPLICA resting, first 15m of each bar ignored (theirs)", dict(kind="measured", skip15=True)),
                    ("REPLICA approx pulled (normal spread), 15m ignored", dict(kind="normal", skip15=True)),
                    ("A resting, measured spread, every minute", dict(kind="measured")),
                    ("B claimed approx: window judged on normal spread", dict(kind="normal")),
                    ("C faithful: stop off 16:35-18:00, limit resting", dict(kind="measured", pull_stop=True)),
                    ("D faithful: stop AND limit off 16:35-18:00", dict(kind="measured", pull_stop=True, pull_limit=True)),
                    ("E no rollover widening at all (1.5 always) reference", None)):
        if kw is None:
            sv = spread; spread = lambda k: np.full(len(m), 1.5) * PT / 2; x = run(f, "x"); spread = sv
        else: x = run(f, **kw)
        keep[(name, tag[0] if not tag.startswith("REPLICA") else tag[:14])] = x; L.append(line(f"{name} {tag}", x))
    L.append("")
    A = keep[(name, "A")]; C = keep[(name, "C")]
    w = A[(A.why == "stop") & (A.xmin >= 16 * 60 + 35) & (A.xmin < 18 * 60)]
    L.append(f"{name}: stop-outs with stop resting = {int((A.why=='stop').sum())}; of these inside 16:35-18:00 NY = {len(w)} (16:35-16:40 {int((w.xmin<1000).sum())}, 16:40-16:50 {int(((w.xmin>=1000)&(w.xmin<1010)).sum())}, 16:50-18:00 {int((w.xmin>=1010).sum())}); in 18:00-18:45 = {int(((A.why=='stop')&(A.xmin>=1080)&(A.xmin<1125)).sum())}")
    j = w.merge(C, on="t", suffixes=("_A", "_C"))
    L.append(f"   matched in faithful run: {len(j)} of {len(w)}; resting avg {1e4*j.r_A.mean():+.1f}bp sum {100*j.r_A.sum():+.2f}%  ->  stop off avg {1e4*j.r_C.mean():+.1f}bp sum {100*j.r_C.sum():+.2f}%")
    j["fate"] = np.where(j.why_C == "mid", "recovered to target", np.where(j.why_C == "time", "time exit", np.where((j.tx_C - j.tx_A) <= pd.Timedelta(minutes=100), "stopped at 18:00 reinstatement/within 100m", "stopped later")))
    for k_, gq in j.groupby("fate"): L.append(f"      {k_:44s} {len(gq):3d} trades, avg {1e4*gq.r_C.mean():+7.1f}bp (was {1e4*gq.r_A.mean():+7.1f}bp resting), worst {1e4*gq.r_C.min():+.0f}bp")
    L.append(f"   wd of those: Sun-reopen/Fri {int((j.tx_A.dt.tz_convert('America/New_York').dt.dayofweek.isin([4,6])).sum())}")
    cs = C[C.why == "stop"]; L.append(f"   faithful run stops: {len(cs)}; exits worse than stop level by >1pt: {int((cs.slip < -1e-4).sum())}, avg slip on those {1e4*cs.slip[cs.slip < -1e-4].mean():+.1f}bp, worst {1e4*cs.slip.min():+.1f}bp")
    for v in "ABCD":
        x = keep[(name, v)]; L.append(f"   {v} by year: " + " ".join(f"{y}:{100*r:+.1f}" for y, r in x.groupby(x.t.dt.year).r.sum().items()))
    L.append("")
    j.to_csv(f"runs/research/checker416/jobA_window_stops_{name}.csv", index=False)
print("\n".join(L)); open("runs/research/checker416/jobA.txt", "w").write("\n".join(L))
