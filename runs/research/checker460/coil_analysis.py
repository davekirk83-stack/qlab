"""Checker 460: Coil analysis (claim C, stress 2 and 6). My own splits, statistics and rule."""
import pickle, numpy as np, pandas as pd
D = pickle.load(open("/tmp/c460_coil.pkl", "rb")); TR = D["trades"]; print("coil data ends", D["data_end"])
def tstat(x): x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else float("nan")
for k, t in TR.items():
    n = t.t.dt.tz_convert("America/New_York"); t["day"] = n.dt.strftime("%Y-%m-%d"); t["fm"] = n.dt.hour * 60 + n.dt.minute; t["ym"] = t.t.dt.strftime("%Y-%m")
PER = {"train": ("2024", "2025-12-01"), "2024": ("2024", "2025"), "2025 Jan-Nov": ("2025", "2025-12-01"), "test": ("2025-12-01", "2027")}
seg = lambda t, p: t[(t.t >= PER[p][0]) & (t.t < PER[p][1])]
def line(k):
    t = TR[k]; I = seg(t, "train"); te = seg(t, "test")
    return dict(run=k, n=len(I), mean=round(I.net.mean(), 2), t=round(tstat(I.net), 2), total=round(I.net.sum()), h1=round(seg(t, "2024").net.mean(), 2), h2=round(seg(t, "2025 Jan-Nov").net.mean(), 2),
                worst_m=round(I.groupby("ym").net.sum().min(), 1), test_n=len(te), test=round(te.net.mean(), 2), test_t=round(tstat(te.net), 2), test_tot=round(te.net.sum()))
R = pd.DataFrame([line(k) for k in TR]).set_index("run"); pd.set_option("display.width", 250); print(R.to_string())
def rule(v, c): return [bool(x) for x in (v["mean"] > c["mean"], v["h1"] > c["h1"], v["h2"] > c["h2"], v["test"] > c["test"], v["worst_m"] >= c["worst_m"])]
def paired(kv, kc, p):
    v = seg(TR[kv], p).groupby("day").net.sum(); c = seg(TR[kc], p).groupby("day").net.sum(); ix = sorted(set(v.index) | set(c.index)); return v.reindex(ix).fillna(0) - c.reindex(ix).fillna(0)
print("\nregistered rule [mean,h1,h2,test,worst month] and PAIRED DAILY difference (variant minus control, days where either traded)")
for c, vs in (("K0 live", [k for k in TR if k.startswith("K") and k != "K0 live"] + ["D0 demo"]), ("D0 demo", [k for k in TR if k.startswith("D") and k != "D0 demo"])):
    for v in vs:
        ok = rule(R.loc[v], R.loc[c]); s = f"  {v:22s} v {c:8s} {'PASS' if all(ok) else 'fail'} {ok} d_mean {R.loc[v,'mean']-R.loc[c,'mean']:+.2f} d_total {R.loc[v,'total']-R.loc[c,'total']:+d}"
        for p in ("train", "2024", "2025 Jan-Nov", "test"):
            d = paired(v, c, p); nz = d[d != 0]; s += f" | {p}: sum {d.sum():+6.0f} t {tstat(d):+5.2f} (changed days {len(nz)}, t {tstat(nz):+5.2f})"
        print(s)
k0 = TR["K0 live"]
print("\nK0 live trades by fill time (New York), 15-minute buckets 07:00-10:14: n / mean after IG cost / total;  2024 | 2025 Jan-Nov | test")
for lo in range(420, 615, 15):
    x = k0[(k0.fm >= lo) & (k0.fm < lo + 15)]; f = lambda z: f"{len(z):3d} {z.net.mean():+6.2f} {z.net.sum():+6.0f}" if len(z) else "  0    nan     +0"
    print(f"  {lo//60:02d}:{lo%60:02d}  {f(seg(x,'2024'))} | {f(seg(x,'2025 Jan-Nov'))} | {f(seg(x,'test'))}")
rm = k0[(k0.fm >= 510) & (k0.fm < 570)]
print("\nREMOVED by K6 (K0 fills 08:30-09:29 NY):", " | ".join(f"{p}: n {len(seg(rm,p))} mean {seg(rm,p).net.mean():+.2f} t {tstat(seg(rm,p).net):+.2f} total {seg(rm,p).net.sum():+.0f}" for p in PER))
fu = k0.t.dt.hour; rd = k0[(fu >= 7) & (fu < 13)]
print("REMOVED by demo rule (K0 fills 07:00-12:59 UTC):", " | ".join(f"{p}: n {len(seg(rd,p))} mean {seg(rd,p).net.mean():+.2f} t {tstat(seg(rd,p).net):+.2f} total {seg(rd,p).net.sum():+.0f}" for p in PER))
for v in ("K6 08:30-09:29", "D0 demo"):
    d = paired(v, "K0 live", "train").sort_values(); print(f"{v} v live, train gain {d.sum():+.0f}: without 10 most helpful days {d[:-10].sum():+.0f}; without both tails {d[10:-10].sum():+.0f}")
    y = pd.concat([paired(v, "K0 live", "train"), paired(v, "K0 live", "test")]); print("   by year:", y.groupby(y.index.str[:4]).sum().round(0).to_dict(), "| test by quarter:", (lambda q: q.groupby(pd.PeriodIndex(q.index, freq="Q").astype(str)).sum().round(0).to_dict())(paired(v, "K0 live", "test")))
