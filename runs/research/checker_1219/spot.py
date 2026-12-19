import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from indep import *
print("index unit", IDX.dtype); dts = pd.Series(IDX).diff().dt.total_seconds().values
oc = O[1:] - C[:-1]; print("open-prevclose abs median", np.median(np.abs(oc)), "p99", np.percentile(np.abs(oc), 99), "share |gap|>5pts", (np.abs(oc) > 5).mean())
t0 = sim(SIG_RES, 25, 1.0, 0); t1 = sim(SIG_RES, None, None, 0)
for t in (t0, t1):
    sp = [(dts[t.i.values[k] + 2: t.i.values[k] + 1 + t.bars.values[k] + 1] > 300).any() for k in range(len(t))]; t["span_break"] = sp
oo = t0[t0.t < "2026"]; print("V0 trades spanning a data break:", oo.span_break.sum(), "pts on them", oo[oo.span_break].pts.mean())
oo1 = t1[t1.t < "2026"]; print("V1 trades spanning a data break:", oo1.span_break.sum(), "pts", oo1[oo1.span_break].pts.mean())
print("V0 2020-25 mean excl break trades", oo[~oo.span_break].pts.mean(), "V1", oo1[~oo1.span_break].pts.mean())
# where does the V0 'through' fill come from: stop level vs previous bar close
def show(t, k, lab):
    r = t.iloc[k]; i = int(r.i); s = int(r.side); e = O[i + 1]
    print(f"\n{lab} signal {IDX[i]} side {s} atr {A[i]:.1f} trigger {S.trigger.values[i]:.0f} entry(open next) {e:.2f} cost {cost[i+1]:.2f} stopd {r.sd:.1f} exit {r.how} after {r.bars} bars pts {r.pts:.2f}")
    for j in range(i + 1, i + 1 + int(r.bars)): print(f"  {IDX[j].tz_convert('America/New_York'):%m-%d %H:%M} O {O[j]:.1f} H {H[j]:.1f} L {L[j]:.1f} C {C[j]:.1f}")
rng = np.random.default_rng(7)
for k in rng.choice(len(t0), 3, replace=False): show(t0, k, "V0")
for k in rng.choice(len(t1), 2, replace=False): show(t1, k, "V1")
# a V0 trade whose stop exit level is beyond the exit bar's open (the optimistic fill)
thru = [k for k in range(len(t0)) if t0.how.values[k] == "stop" and t0.side.values[k] * (O[int(t0.i.values[k] + t0.bars.values[k])] - (t0.pts.values[k] + cost[int(t0.i.values[k]) + 1]) * t0.side.values[k] - O[int(t0.i.values[k]) + 1]) < 0]
print("\nV0 stop exits where the bar opened through the stop:", len(thru)); show(t0, thru[len(thru)//2], "V0-THRU"); show(t0, thru[len(thru)//3], "V0-THRU")
