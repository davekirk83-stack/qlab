import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker413")
from lib2 import *
P = load_panels(); c = P["commodities"]; e = P["etf"]
KS = ["DIP","DIP_DN","LOW50","RSI14_30","HIGH50","RUN"]
def run(title, sgc, fc, ks=KS, **kw):
    print(f"\n## {title}"); sg = signals(sgc); F = fwd(fc, 5, 1) if not isinstance(fc, tuple) else fc[0]
    for k in ks: print(f" {k:9s} {line(sg[k].reindex(index=F.index, columns=F.columns, fill_value=False), F, L=15, **kw)}")
print("# data forensics per market: bars, zero-return share, biggest |daily move| %, 99th pct |move| %, mean 5d move %")
r = c.pct_change(fill_method=None)*100
for k in c.columns:
    x = r[k].dropna(); print(f" {k:13s} n={len(x):5d} from {c[k].dropna().index[0].date()} zero={np.mean(x==0)*100:4.1f}% max|r|={x.abs().max():7.1f} p99={x.abs().quantile(.99):5.1f} mean5d={fwd(c[[k]],5,1)[k].mean():6.3f}")
run("A. futures, all 28, as claimed", c, c)
# drop the largest 1% absolute daily moves per market (set that day's return to zero, rebuild the price path)
rr = c.pct_change(fill_method=None); thr = rr.abs().quantile(.99); cl = rr.where(rr.abs().le(thr, axis=1), 0.0)
cclean = (1+cl.fillna(0)).cumprod().where(c.notna())
run("B. futures with the largest 1% |daily moves| per market removed from signals AND outcomes", cclean, cclean)
thr = rr.abs().quantile(.975); cl = rr.where(rr.abs().le(thr, axis=1), 0.0); cc2 = (1+cl.fillna(0)).cumprod().where(c.notna())
run("B2. same, largest 2.5% removed", cc2, cc2)
# median instead of mean? winsorised outcomes
F = fwd(c, 5, 1); Fw = F.clip(F.stack().quantile(.01), F.stack().quantile(.99)); sg = signals(c)
print("\n## B3. outcomes winsorised at 1%/99% (signals unchanged)")
for k in KS: print(f" {k:9s} {line(sg[k], Fw, L=15)}")
run("C. ETF proxies only (11 funds, no roll jumps: roll cost is inside the price)", e, e)
run("C2. ETF proxies, single-commodity funds only (no DBA/DBC/WOOD)", e.drop(columns=["DBA","DBC","WOOD"]), e.drop(columns=["DBA","DBC","WOOD"]))
MAP = {"WTI":"USO","NATGAS":"UNG","CORN":"CORN","COPPER":"CPER","SOYBEANS":"SOYB","WHEAT":"WEAT","PALLADIUM":"PALL","PLATINUM":"PPLT"}
sub = c[list(MAP)].copy(); et = e[list(MAP.values())].copy(); et.columns = list(MAP)
idx = sub.index.intersection(et.index); idx = idx[idx >= "2011-12-01"]
Ff = fwd(sub, 5, 1).loc[idx]; Fe = fwd(et, 5, 1).loc[idx]
both = Ff.notna() & Fe.notna(); Ff = Ff.where(both); Fe = Fe.where(both)
sgf = {k: v.loc[idx] for k, v in signals(sub).items()}
print("\n## D. the 8 futures that have a fund twin, 2011-12 on: SAME futures signal, outcome measured on the future v on the fund you can actually hold")
for k in KS:
    print(f" {k:9s} FUTURE  {line(sgf[k], Ff, L=15)}"); print(f" {'':9s} FUND    {line(sgf[k], Fe, L=15)}")
print(" mean 5d move, all days:  " + "  ".join(f"{k}: fut {Ff[k].mean():.2f} fund {Fe[k].mean():.2f}" for k in MAP))
# which markets carry it
print("\n## E. DIP_DN by market (futures): n, after, that market's own all-days mean, difference")
s = sg["DIP_DN"]
rows = []
for k in c.columns:
    a = F[k][s[k]].mean(); b = F[k].mean(); rows.append((k, int(s[k].sum()), a, b, a-b))
for k, n, a, b, d in sorted(rows, key=lambda x: -x[4]): print(f" {k:13s} n={n:4d} after={a:6.2f} own_all={b:6.2f} diff={d:6.2f}")
print(f" markets with positive difference: {sum(r[4]>0 for r in rows)}/{len(rows)}; median diff {np.median([r[4] for r in rows]):.3f}")
for drop in (["NATGAS"], ["NATGAS","WTI","BRENT","GASOLINE","HEATOIL"], ["LUMBER","MILK","ORANGEJUICE","OATS","ROUGHRICE"]):
    cc = c.drop(columns=drop); run(f"F. futures without {drop}", cc, cc, ks=["DIP_DN","LOW50","HIGH50"])
# de-meaned by each market's own average (removes 'contango markets look good' effect)
Fd = F - F.mean()
print("\n## G. outcomes with each market's own average 5d move removed (so persistent roll drift cannot count)")
for k in KS: print(f" {k:9s} {line(sg[k], Fd, L=15)}")
