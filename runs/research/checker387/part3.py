import warnings; warnings.filterwarnings("ignore")
from chk import *
kw = dict(coolmode="left", flat5=True)
CB = run("B", **kw); OB = run("B", maxd=1, **kw); x = OB[~OB.bar.isin(CB.bar)]; print("B 1/day trades not in control:", len(x)); print(x[["t", "tx", "pts", "how", "day"]].to_string())
sp = CB[CB.tx.dt.tz_convert(TZ).dt.hour.between(18, 23) & (CB.t.dt.tz_convert(TZ).dt.hour < 16)]; print("control B trades held through the 15:55-18:05 window:", len(sp))
OA = run("A", maxd=1, **kw); al = pd.concat([OB, OA]).ig; print(f"1/day pooled 2020-26: n {len(al)} total {al.sum():+.0f} avg {al.mean():+.2f} t {al.mean()/al.std()*np.sqrt(len(al)):.2f}; without top 1% trades {al.sort_values()[:-int(len(al)*.01)].sum():+.0f}")
m = al.groupby(pd.concat([OB, OA]).t.dt.strftime("%Y-%m")).sum(); print(f"   months positive {int((m > 0).sum())}/{len(m)}")
for per in "AB":
    C = run(per, **kw); Fv = run(per, fav_first=True, **kw); j = C.merge(Fv, on="bar", suffixes=("", "_f")); d = j[(j.exit != j.exit_f)]
    print(per, "control trades common", len(j), "with different exit under favourable-first:", len(d), f"sum diff {(d.pts_f - d.pts).sum():+.0f}, avg {(d.pts_f - d.pts).mean():+.1f}")
    L = run(per, L=100, **kw); eq = L.ig.cumsum(); 
    for lab, T in (("control", C), ("L100", L), ("1/day", run(per, maxd=1, **kw))):
        dly = T.groupby("day").ig.sum(); print(f"   {lab}: worst day {dly.min():+.0f}, days <= -150: {(dly <= -150).sum()}, t-stat trades {T.ig.mean()/T.ig.std()*np.sqrt(len(T)):.2f}")
