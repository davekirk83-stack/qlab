import sys; sys.dont_write_bytecode = True
sys.path.insert(0, "/home/claude/qlab/runs/research/checker516")
from lib import *
P = Panel(); IG = EM + MAJ; rng = np.random.default_rng(516)
F = lambda z: z[z.index < "2018-01"]; J = lambda z: z[z.index >= "2018-01"]
PER = {"2000-09": lambda z: z[z.index < "2010-01"], "2010-17": lambda z: z[(z.index >= "2010-01") & (z.index < "2018-01")], "2018-26": J, "all": lambda z: z}
z, g, con, W = book(P, IG); on = switch(P, z); zs = z.where(on, 0.0)

print("=== CHECK 3: the risk switch ===")
print(" (a) by period: always v switched (case A)")
for nm, f in PER.items():
    a, b = st(f(z)), st(f(zs)); act = f(z)[f(on)]
    print(f"  {nm}: always {a['yr']:+5.1f}%/yr t {a['t']:+.1f} fall {a['dd']:+.0f}% ret/fall {a['rdd']:.2f} | switched {b['yr']:+5.1f}%/yr t {b['t']:+.1f} fall {b['dd']:+.0f}% ret/fall {b['rdd']:.2f} | on {f(on).mean():.0%} | "
          f"ON months avg {act.mean()*1200:+5.1f}%/yr-rate (t {act.mean()/act.std()*len(act)**.5:+.1f}) v OFF months {f(z)[~f(on)].mean()*1200:+5.1f}%/yr-rate | diff t {(act.mean()-f(z)[~f(on)].mean())/np.sqrt(act.var()/len(act)+f(z)[~f(on)].var()/(~f(on)).sum()):+.1f}")
print(" (b) grid, judged 2018-26: %/yr (t) [worst fall] share-on;   and the same cell on 2000-17")
for kv in (6, 9, 12, 18):
    row = []
    for ko in (6, 8, 10, 12, 15):
        o = switch(P, z, kv, ko); q = z.where(o, 0.0); a = st(J(q)); b = st(F(q)); row.append(f"{a['yr']:+4.1f}({a['t']:+.1f})[{a['dd']:+.0f}]{J(o).mean():.0%} / {b['yr']:+4.1f}({b['t']:+.1f})[{b['dd']:+.0f}]")
    print(f"  VIX {kv:>2}m | own 6/8/10/12/15: " + " | ".join(row))
for nm, kw in (("VIX-only 12m", dict(use_o=False)), ("own-only 10m", dict(use_v=False))):
    o = switch(P, z, **kw); q = z.where(o, 0.0)
    print(f"  {nm}: judged {ln(J(q))} on {J(o).mean():.0%} | 2000-09 {ln(PER['2000-09'](q))} | 2010-17 {ln(PER['2010-17'](q))}")
for kv in (6, 9, 18):
    o = switch(P, z, kv, use_o=False); print(f"  VIX-only {kv}m: judged {ln(J(z.where(o, 0.0)))} on {J(o).mean():.0%}")
for ko in (6, 8, 12, 15):
    o = switch(P, z, ko=ko, use_v=False); print(f"  own-only {ko}m: judged {ln(J(z.where(o, 0.0)))} on {J(o).mean():.0%}")
print(" (c) random switches ON the same number of months, 1,000 draws each")
def rand_test(zz, oo, label):
    n = len(zz); k = int(oo.sum()); real = st(zz.where(oo, 0.0)); out = {"iid": [], "shift": []}
    for i in range(1000):
        m = np.zeros(n, bool); m[rng.choice(n, k, replace=False)] = True; out["iid"].append(st(zz.where(m, 0.0)))
        m2 = np.roll(oo.values, rng.integers(1, n)); out["shift"].append(st(zz.where(m2, 0.0)))
    for kind, L in out.items():
        d = pd.DataFrame(L)
        print(f"  {label} [{kind}] real: {real['yr']:+.1f}%/yr t {real['t']:+.1f} fall {real['dd']:+.1f} ret/fall {real['rdd']:.2f} | random median {d.yr.median():+.1f}%/yr, t {d.t.median():+.1f}, fall {d.dd.median():+.1f}, ret/fall {d.rdd.median():.2f}"
              f" | share of random >= real: return {(d.yr >= real['yr']).mean():.1%}, t {(d.t >= real['t']).mean():.1%}, fall no deeper {(d.dd >= real['dd']).mean():.1%}, ret/fall {(d.rdd >= real['rdd']).mean():.1%}")
for nm, f in PER.items(): rand_test(f(z), f(on), nm)

print("\n=== CHECK 4: Turkey ===")
def rep(label, zz, WW=None, base_on=None):
    o = switch(P, zz); q = zz.where(o, 0.0); print(f"  {label}: always {ln(J(zz))} | switched {ln(J(q))} | on {J(o).mean():.0%}"); return q, o
rep("frozen (with TR)", z)
znt, _, cnt, Wnt = book(P, IG, drop=("TR",)); qnt, ont = rep("without Turkey", znt)
zb, _, _, _ = book(P, IG, drop=("TR",), case="B"); ob = switch(P, zb); print(f"   without Turkey case B: switched {ln(J(zb.where(ob, 0.0)))}")
cs = J(cnt.where(ont, 0.0)).sum().sort_values(); bk = cs.idxmax(); zq, _, _, _ = book(P, IG, drop=("TR", bk)); oq = switch(P, zq)
print(f"   without Turkey AND without its best currency ({NAME[bk]} {cs[bk]*100:+.1f}): switched {ln(J(zq.where(oq, 0.0)))}")
print("   without Turkey, by year switched:", ", ".join(f"{y}:{v*100:+.0f}" for y, v in J(qnt).groupby(J(qnt).index.year).sum().items()))
for cap in (0.15, 0.10, 0.05, 0.0):
    zc, _, _, _ = book(P, IG, capgap={"TR": cap}); qc, oc = rep(f"TR carry capped at {cap*100:.0f} pts (rank unchanged)", zc)
    zcb, _, _, _ = book(P, IG, capgap={"TR": cap}, case="B"); ocb = switch(P, zcb); print(f"     case B switched {ln(J(zcb.where(ocb, 0.0)))}")
for h in (0.03, 0.05, 0.10, 0.15, 0.20):
    zh, _, _, _ = book(P, IG, extra_fin={"TR": h}); rep(f"extra TRY financing haircut {h*100:.0f}%/yr (on top of 1.3)", zh)
cj = J(con.where(on, 0.0)); print("  switched: contribution by currency 2018-26 (% of capital):", ", ".join(f"{NAME[k]} {v*100:+.1f}" for k, v in cj.sum().sort_values().items() if abs(v) > 1e-4), "| total", round(cj.sum().sum() * 100, 1))
print("  switched: by year:", ", ".join(f"{y}:{v*100:+.1f}" for y, v in J(zs).groupby(J(zs).index.year).sum().items()))
print("  switched: months on by year:", ", ".join(f"{y}:{int(v)}" for y, v in J(on).groupby(J(on).index.year).sum().items()))
cy = cj.groupby(cj.index.year).sum() * 100; print("  switched contribution by year x currency:\n" + cy.loc[:, (cy.abs() > 0.05).any()].rename(columns=NAME).round(1).to_string())
# spot v carry split
Wj = J(W); spot_part = (Wj * J(P.spot)[Wj.columns]).sum(axis=1); carry_part = (Wj * J(P.g0)[Wj.columns] / 12).sum(axis=1)
print(f"  split of the gross judged return: always spot {spot_part.sum()*100:+.0f} carry {carry_part.sum()*100:+.0f} | switched spot {spot_part[J(on)].sum()*100:+.0f} carry {carry_part[J(on)].sum()*100:+.0f} (% of capital over the period)")
tr = (Wj["TR"] * J(P.g0)["TR"] / 12); print(f"  of which TRY policy-rate carry credited: always {tr.sum()*100:+.0f}, switched {tr[J(on)].sum()*100:+.0f}; TRY spot: always {(Wj['TR']*J(P.spot)['TR']).sum()*100:+.0f}, switched {(Wj['TR']*J(P.spot)['TR'])[J(on)].sum()*100:+.0f}")
for lab, WW in (("always", Wj), ("switched", Wj[J(on)])):
    L = (WW > 0).sum(); S = (WW < 0).sum()
    print(f"  {lab}: long months " + ", ".join(f"{NAME[k]} {v}" for k, v in L[L > 0].sort_values(ascending=False).items()) + " | short months " + ", ".join(f"{NAME[k]} {v}" for k, v in S[S > 0].sort_values(ascending=False).items()))
    print(f"     distinct ever long: {(L > 0).sum()}, ever short: {(S > 0).sum()}; months with <2 longs: {int(((WW > 0).sum(axis=1) < 2).sum())}, flat (no long qualifies): {int(((WW != 0).sum(axis=1) == 0).sum())}")

print("\n=== CHECK 5: costs and realism ===")
for lab, f in (("2000-17", F), ("2018-26", J)):
    to = f(W).diff().abs().sum(axis=1); to_s = W.mul(on.astype(float), axis=0).diff().abs().sum(axis=1).loc[f(z).index]
    print(f"  {lab}: turnover (sum of |weight change|, gross book = 2) always {to.mean()*12:.1f}/yr; switched as actually dealt {to_s.mean()*12:.1f}/yr")
for case in "AB":
    zc, gc, _, _ = book(P, IG, case=case); oc = switch(P, zc)
    print(f"  case {case}: cost drag always {(J(gc)-J(zc)).mean()*1200:.2f}%/yr; switched {((J(gc)-J(zc))[J(oc)]).sum()/len(J(zc))*1200:.2f}%/yr of calendar time ({(J(gc)-J(zc))[J(oc)].mean()*1200:.2f}%/yr while on) | gross always {J(gc).mean()*1200:+.1f}, gross switched(own on) {J(gc.where(oc,0)).mean()*1200:+.1f}")
print("  uniform financing haircut h on EVERY leg (EM and majors alike), judged switched %/yr; switch recomputed on that net book:")
for h in (0.0, 0.013, 0.025, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10):
    zh, _, _, _ = book(P, IG, fin=(h, h)); oh = switch(P, zh); print(f"    h={h*100:4.1f}%: always {J(zh).mean()*1200:+5.1f} | switched {J(zh.where(oh,0)).mean()*1200:+5.1f} (t {st(J(zh.where(oh,0)))['t']:+.1f}) | switched on FROZEN case-A dates {J(zh.where(on,0)).mean()*1200:+5.1f}")
print("  multiples of case A haircuts (1.3/0.8):")
for mlt in (1, 2, 3, 4, 5, 6, 8):
    zh, _, _, _ = book(P, IG, fin=(0.013 * mlt, 0.008 * mlt)); oh = switch(P, zh); print(f"    x{mlt}: always {J(zh).mean()*1200:+5.1f} | switched {J(zh.where(oh,0)).mean()*1200:+5.1f} | on frozen dates {J(zh.where(on,0)).mean()*1200:+5.1f}")
for sm in (1, 2, 5, 10, 20):
    zh, _, _, Wh = book(P, IG, spread_mult=sm); oh = switch(P, zh); fc = flip_cost(Wh, oh, sm); un = flip_cost(Wh, pd.Series(True, index=oh.index), sm)
    print(f"  spreads x{sm}: always {J(zh).mean()*1200:+5.2f} | switched (owner's way) {J(zh.where(oh,0)).mean()*1200:+5.2f} | switched charged on what is dealt {J((zh+un).where(oh,0)-fc).mean()*1200:+5.2f}")
for lab, q in (("switched", zs), ("always", z)):
    r3 = q.rolling(3).sum(); r12 = q.rolling(12).sum()
    print(f"  whole history {lab}: worst month {q.min()*100:+.1f}% ({q.idxmin()}), worst 3-month run {r3.min()*100:+.1f}% (ending {r3.idxmin()}), worst 12-month {r12.min()*100:+.1f}% (ending {r12.idxmin()}); 5 worst months: " + ", ".join(f"{t}:{v*100:+.1f}" for t, v in q.nsmallest(5).items()))
print("  worst months of the switched book, with holdings:")
for t in zs.nsmallest(4).index: print(f"    {t} {zs[t]*100:+.1f}% | " + " ".join(f"{NAME[k]} {v*100:+.1f}" for k, v in con.loc[t].dropna().items()))

print("\n=== CHECK 6: statistical weight (judged 2018-26, case A) ===")
def boots(q, label):
    v = q.values; n = len(v); B = 10000
    m = np.array([v[rng.integers(0, n, n)].mean() * 1200 for _ in range(B)])
    yrs = [x.values for _, x in q.groupby(q.index.year)]; ny = len(yrs)
    my = np.array([np.concatenate([yrs[i] for i in rng.integers(0, ny, ny)]).mean() * 1200 for _ in range(B)])
    # 6-month circular blocks
    bl = 6; nb = int(np.ceil(n / bl)); mb = np.array([np.concatenate([np.take(v, np.arange(s, s + bl), mode="wrap") for s in rng.integers(0, n, nb)])[:n].mean() * 1200 for _ in range(B)])
    for nm, d in (("by month", m), ("by calendar-year block", my), ("6-month blocks", mb)):
        print(f"  {label} [{nm}]: mean {d.mean():+.1f}%/yr, 90% interval {np.percentile(d,5):+.1f} to {np.percentile(d,95):+.1f}, 95% {np.percentile(d,2.5):+.1f} to {np.percentile(d,97.5):+.1f}, P(<=0) {(d<=0).mean():.1%}, P(<3%) {(d<3).mean():.1%}")
boots(J(zs), "switched"); boots(J(z), "always held")
a = J(z)[J(on)]; print(f"  active months only: n {len(a)}, mean {a.mean()*100:+.2f}%/month, sd {a.std()*100:.2f}, t {a.mean()/a.std()*len(a)**.5:+.2f}, up {(a>0).mean():.0%} | with zeros: t {st(J(zs))['t']:+.2f} (zeros do not inflate t: they cut the mean and the sd together)")
yy = J(zs).groupby(J(zs).index.year).sum(); print(f"  by-year t (9 annual sums): mean {yy.mean()*100:+.1f}, sd {yy.std()*100:.1f}, t {yy.mean()/yy.std()*3:+.2f}; years up {int((yy>0).sum())}/9; share of total from 2023-26: {yy.loc[2023:].sum()/yy.sum():.0%}")
print(f"  2018-22 switched: {ln(J(zs)[:60])} | 2023-26: {ln(J(zs)[60:])}")
ac = J(zs).autocorr(); print(f"  autocorrelation lag 1 of switched monthly: {ac:+.2f}")
print(f"  selection allowance: the switch was seen on these years (doc 510); 12 base versions x with/without switch were on the table")

print("\n=== CHECK 7: universe ===")
def u(label, uni, N, mg, **kw):
    zz, _, cc, WW = book(P, uni, N, mg, **kw); oo = switch(P, zz); q = zz.where(oo, 0.0)
    print(f"  {label}:\n     2000-17 always {ln(F(zz))} | switched {ln(F(q))}\n     2018-26 always {ln(J(zz))} | switched {ln(J(q))} | on {J(oo).mean():.0%}")
u("IG 20, top2 v bottom2, gap>3 (frozen)", IG, 2, 0.03)
u("IG 20, top3 v bottom3, gap>3", IG, 3, 0.03)
u("IG 20, top3 v bottom3, gap>0", IG, 3, 0.0)
u("9 majors, top2 v bottom2, gap>3 (as frozen)", MAJ, 2, 0.03)
u("9 majors, top2 v bottom2, gap>0", MAJ, 2, 0.0)
u("9 majors, top2 v bottom2, no gap floor", MAJ, 2, -9)
u("wide 24 (adds BRL INR COP CLP), top3 v bottom3, no floor (doc 510 style)", IG + EXTRA, 3, -9)
u("wide 24, top3 v bottom3, gap>3", IG + EXTRA, 3, 0.03)
u("wide 24, top2 v bottom2, gap>3", IG + EXTRA, 2, 0.03)
u("11 EM only, top2 v bottom2, gap>3", EM, 2, 0.03)
u("IG 20 without TR and without JPY", IG, 2, 0.03, drop=("TR", "JP"))
print("  leave-one-currency-out, judged switched %/yr (t):", ", ".join(f"-{NAME[k]} {st(J((lambda zz: zz.where(switch(P, zz), 0.0))(book(P, IG, drop=(k,))[0])))['yr']:+.1f}" for k in IG))
