import sys, json; sys.dont_write_bytecode = True
sys.path.insert(0, "/home/claude/qlab/runs/research/checker516")
from lib import *
P = Panel(); IG = EM + MAJ; J = lambda z: z[z.index >= "2018-01"]
z, g, con, W = book(P, IG); on = switch(P, z); zs = z.where(on, 0.0)
print("=== EXTRAS ===")
tg = (P.g0["TR"] * 100).groupby(P.idx.year).mean(); print(" TRY lagged policy gap, yearly average (points):", ", ".join(f"{y}:{v:.0f}" for y, v in tg.loc[2018:].items()))
trc = (W["TR"] * P.g0["TR"] / 12).where(on, 0.0); trs = (W["TR"] * P.spot["TR"]).where(on, 0.0)
print(" TRY in the switched book by year, carry credited / spot:", ", ".join(f"{y}:{a*100:+.1f}/{b*100:+.1f}" for (y, a), b in zip(J(trc).groupby(J(trc).index.year).sum().items(), J(trs).groupby(J(trs).index.year).sum().values)))
# cap only in 2021-23 (the years the map flags) / TRY carry zero in 2021-23
for lab, cap in (("TRY carry set to US rate (gap 0) in 2021-23 only", 0.0), ("TRY carry halved every month", None)):
    ov = P.g0[["TR"]].copy()
    if cap is None: ov["TR"] = ov["TR"] / 2
    else: ov.loc[(ov.index >= "2021-01") & (ov.index <= "2023-12"), "TR"] = cap
    zz, _, _, _ = book(P, IG, carry_override=ov); oo = switch(P, zz); print(f" {lab}: always {ln(J(zz))} | switched {ln(J(zz.where(oo, 0.0)))}")
# majors' and US carry from 3-month interbank rates where the files have them (to Dec 2023)
MAP = dict(AU="AUS", CA="CAN", CH="CHE", XM="DEU", GB="GBR", JP="JPN", NO="NOR", NZ="NZL", SE="SWE", US="USA"); ib = {}
for k, c3 in MAP.items():
    d = json.load(open(R + f"data_fxmacro/DBN_IR3TIB_{c3}.json"))["series"]["docs"][0]; ib[k] = pd.Series(pd.to_numeric(pd.Series(d["value"]), errors="coerce").values, index=pd.PeriodIndex(d["period"], freq="M"))
ib = pd.DataFrame(ib); print(" 3m interbank files end:", {k: str(ib[k].dropna().index[-1]) for k in ib})
gi = (ib.drop(columns="US").sub(ib["US"], axis=0) / 100).shift(1).reindex(P.idx)   # monthly AVERAGE rate of the prior month: known at prior month-end
dif = (gi - P.g0[gi.columns]).loc["2018-01":"2023-12"] * 100; print(" majors: interbank gap minus policy gap, 2018-23 average (points):", ", ".join(f"{NAME[k]} {v:+.2f}" for k, v in dif.mean().items()))
zz, _, _, _ = book(P, IG, carry_override=gi); oo = switch(P, zz)
sub = lambda q: q[(q.index >= "2018-01") & (q.index <= "2023-12")]
print(f" 2018-23 only, majors' carry from interbank rates (rank still on policy): always {ln(sub(zz))} | switched {ln(sub(zz.where(oo, 0.0)))}\n   same window, policy rates: always {ln(sub(z))} | switched {ln(sub(zs))}")
# daily path inside the months held (spot only), judged period
d = -np.log(P.fxd[IG].ffill(limit=5)).diff(); d = d[d.index >= "2018-01-01"]; per = d.index.to_period("M")
Wd = W.reindex(per).set_axis(d.index); ond = on.reindex(per).set_axis(d.index)
for lab, m in (("switched", ond), ("always", pd.Series(True, index=d.index))):
    r = (Wd * d[Wd.columns]).sum(axis=1).where(m, 0.0); cu = r.cumsum(); dd = (cu - cu.cummax())
    intr = r.groupby(per).apply(lambda q: (q.cumsum() - q.cumsum().cummax().clip(lower=0)).min())
    print(f" daily path {lab} (spot only, fix to fix): worst day {r.min()*100:+.1f}% ({r.idxmin().date()}), worst 5-day {r.rolling(5).sum().min()*100:+.1f}%, worst fall on daily marks {dd.min()*100:+.1f}%, worst intra-month dip {intr.min()*100:+.1f}% ({intr.idxmin()})")
    wk = r[r.index.dayofweek == 0]; print(f"    Monday fixes (weekend gap included): worst {wk.min()*100:+.1f}% ({wk.idxmin().date()})")
# always-held since 2010
q = z[z.index >= "2010-01"]; print(f" always held 2010-26: {ln(q)} | switched 2010-26: {ln(zs[zs.index >= '2010-01'])}")
q = z[z.index < "2018-01"]; print(f" always held 2000-17 by year: " + ", ".join(f"{y}:{v*100:+.0f}" for y, v in q.groupby(q.index.year).sum().items()))
q = zs[zs.index < "2018-01"]; print(f" switched 2000-17 by year: " + ", ".join(f"{y}:{v*100:+.0f}" for y, v in q.groupby(q.index.year).sum().items()))
# state now
t = P.idx[-1]; print(" book for Dec 2026:", {NAME[k]: v for k, v in W.loc[t].items() if v}, "| switch", bool(on.iloc[-1]), "| VIX file ends", P.vd.index[-1].date(), "-> January 2027 switch state cannot be set from the repo yet")
gg = P.gap.iloc[-1][IG].sort_values() * 100; print(" gaps at latest data:", ", ".join(f"{NAME[k]} {v:+.1f}" for k, v in gg.items()))
# switch run lengths
o = J(on).astype(int); runs = (o.diff().fillna(0) != 0).cumsum(); rl = o.groupby(runs).agg(["first", "size"]); print(" ON spells in judged:", list(rl[rl["first"] == 1]["size"]), "| months:", ", ".join(str(x) for x in J(on)[J(on)].index[:0]))
print(" ON months:", " ".join(str(p) for p in J(on)[J(on)].index))
