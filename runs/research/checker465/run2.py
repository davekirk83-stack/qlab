"""Part 2: attacks 1-7 on the 0.25 ATR / 30 min pullback entry."""
from sim import *
B = Book("/tmp/c465_long.npz"); G = Book("/tmp/c465_ig.npz"); IG0 = np.datetime64("2026-11-18")
def igf(d): x = d[d.t >= IG0].copy(); x.attrs["nsig"] = int((d.t >= IG0).sum()); return x
def L3(d): st = stats(d, PER); return " ".join(f"{v[1]:+6.0f}" for v in st.values())
def row(lab, kw, e=None, eg=None):
    d = B.run(**kw); g = igf(G.run(**kw)); x = d[d.filled == 1]; I = x[x.t < np.datetime64("2026")]
    s = f"{lab:46s} {L3(d)} | wm {worst_month(d):+5.0f} | t {tstat(I.pts):+.2f} | fill {100*len(x)/d.attrs['nsig']:3.0f}% | IG {g[g.filled==1].pts.sum():+6.0f} (n {int(g.filled.sum())})"
    if e is not None:
        s += " | paired daily t v live: " + " ".join(f"{paired_t(d, e, np.datetime64(a), np.datetime64(b))[0]:+.2f}" for a, b in PER.values()) + f" all {paired_t(d, e, np.datetime64('2020'), np.datetime64('2027'))[0]:+.2f} IG {paired_t(g, eg, IG0, np.datetime64('2027'))[0]:+.2f}"
    print(s, flush=True); return d, g
print("columns: totals 2020-22 / 2023-25 / 2026 | worst month 2020-25 | trade t 2020-25 | share of signals filled | IG bars 18Nov-24Dec total")
E, EG = row("E0 live market", {}); P, PG = row("P1 0.25 ATR 30m (original fill rule)", dict(pull=.25), E, EG)
print("\n1. FILL REALISM")
row("touch counts as fill (low <= limit)", dict(pull=.25, rule="touch"), E, EG)
for b_ in (0.5, 1, 2, 3): row(f"must trade {b_} pt THROUGH the limit", dict(pull=.25, buf=b_), E, EG)
row("strict: long needs bid low < limit - spread", dict(pull=.25, rule="spread"), E, EG)
row("strict + short needs 1 pt through", dict(pull=.25, rule="spread", buf=1.0), E, EG)
for sl in (1, 2): row(f"original fill, {sl} pt adverse fill slippage", dict(pull=.25, slip=sl), E, EG)
for sl in (1, 2): row(f"strict(+1 short) AND {sl} pt slippage", dict(pull=.25, rule="spread", buf=1.0, slip=sl), E, EG)
print("\n2. FILL BAR")
row("fill bar ignored for breakeven/trail", dict(pull=.25, fb_ignore=True), E, EG)
print("   (the stop is always checked against the fill bar's full range in my simulator and in the original: for a long the stop is below the limit,")
print("    so a low at the stop must have come after the fill. 'Fill bar touches stop = stopped' is therefore already the base case.)")
print("\n3. PENDING ORDERS")
row("one order: same side replaces, opposite cancels+new", dict(pull=.25, pending="replace"), E, EG)
row("one order: same side replaces, opposite only cancels", dict(pull=.25, pending="cancel"), E, EG)
row("one order: first rests 30 min, others ignored", dict(pull=.25, pending="first"), E, EG)
row("replace + strict(+1 short) + 1 pt slip", dict(pull=.25, pending="replace", rule="spread", buf=1.0, slip=1), E, EG)
row("replace + strict(+1 short) + 2 pt slip", dict(pull=.25, pending="replace", rule="spread", buf=1.0, slip=2), E, EG)
row("first + strict(+1 short) + 1 pt slip", dict(pull=.25, pending="first", rule="spread", buf=1.0, slip=1), E, EG)

print("\n4. SELECTION: the SAME signals live trades, each given the pullback order on its own (no interaction between trades)")
for nm, bk, e in (("long history", B, E), ("IG bars", G, EG)):
    rows = []
    for i, sd, pe in zip(e.i.values, e.side.values, e.pts.values):
        f = bk.find_fill(i, sd, .25, i + 1, i + 6, "through", 0.0, 0.0)
        if f is None: rows.append((i, 0, pe, np.nan, np.nan)); continue
        px, jx = bk.manage(i, f[0], f[1], sd, True); rows.append((i, 1, pe, sd * (px - f[1]) - bk.cost[i + 1], sd * (bk.O[i + 1] - f[1])))
    q = pd.DataFrame(rows, columns=["i", "f", "live", "pb", "impr"]); q["t"] = bk.IDX[q.i.values]
    per = dict(PER, **{"all": ("2020", "2027")}) if nm == "long history" else {"18Nov-24Dec": ("2026-11-18", "2027")}
    for k, (a, b) in per.items():
        y = q[(q.t >= np.datetime64(a)) & (q.t < np.datetime64(b))]; fl = y[y.f == 1]; un = y[y.f == 0]
        print(f"   {nm} {k:11s}: live trades {len(y)}, filled {len(fl)} ({100*len(fl)/len(y):.0f}%). Filled: live {fl.live.sum():+6.0f} -> pullback {fl.pb.sum():+6.0f} = gain {fl.pb.sum()-fl.live.sum():+6.0f} "
              f"(price improvement alone {fl.impr.sum():+6.0f}, {fl.impr.mean():.1f}/trade). MISSED {len(un)}: live made {un.live.sum():+6.0f} on them ({un.live.mean():+.1f}/trade, won {100*(un.live>0).mean():.0f}%; filled ones live {fl.live.mean():+.1f}/trade). Net {fl.pb.sum()-y.live.sum():+6.0f}")
    if nm == "long history":
        tot = stats(P, dict(PER, **{"all": ("2020", "2027")})); print("   actual P1 run minus this like-for-like set (extra trades taken because a missed order leaves the book free): " + " ".join(f"{k} {tot[k][1]-(q[(q.t>=np.datetime64(a))&(q.t<np.datetime64(b))].pb.sum()):+.0f}" for k, (a, b) in dict(PER, **{'all': ('2020', '2027')}).items()))

print("\n5. ROBUSTNESS  surface: total 2020-22 / 2023-25 / 2026 | worst month | t | fill | IG  (original fill rule; then strict+1pt slip, one order replace)")
for w in (3, 6, 12):
    for p_ in (.1, .15, .25, .35, .5): row(f"pull {p_:.2f} ATR, {w*5} min", dict(pull=p_, win=w), E, EG)
print("   -- same surface under strict fill (+1 short) + 1 pt slip + one working order (replace)")
for w in (3, 6, 12):
    for p_ in (.1, .15, .25, .35, .5): row(f"STRICT pull {p_:.2f} ATR, {w*5} min", dict(pull=p_, win=w, pending="replace", rule="spread", buf=1.0, slip=1), E, EG)
S1 = B.run(pull=.25, pending="replace", rule="spread", buf=1.0, slip=1)
print("   year by year (live | P1 original | P1 strict+1pt slip+replace):")
for y in range(2020, 2027):
    f = lambda d: d[(d.filled == 1) & (d.t.dt.year == y)].pts.sum(); print(f"     {y}: {f(E):+6.0f} | {f(P):+6.0f} | {f(S1):+6.0f}")
for lab, d in (("live", E), ("P1 original", P), ("P1 strict", S1)):
    dd = daily(d).sort_values(); print(f"   {lab:12s} total {dd.sum():+6.0f}; without 10 best days {dd.iloc[:-10].sum():+6.0f}; without 10 worst {dd.iloc[10:].sum():+6.0f}; without both {dd.iloc[10:-10].sum():+6.0f}")
z = daily(P).sub(daily(E), fill_value=0).sort_values(); print(f"   daily difference P1-live: total {z.sum():+.0f}; without its 10 best days {z.iloc[:-10].sum():+.0f}; without 10 worst {z.iloc[10:].sum():+.0f}; days positive {100*(z>0).mean():.0f}% negative {100*(z<0).mean():.0f}%")
for lab, d in (("live", E), ("P1 original", P), ("P1 strict", S1)):
    x = d[d.filled == 1]; print(f"   {lab:12s} longs n {(x.side==1).sum()} {x[x.side==1].pts.sum():+6.0f} ({x[x.side==1].pts.mean():+.2f}) | shorts n {(x.side==-1).sum()} {x[x.side==-1].pts.sum():+6.0f} ({x[x.side==-1].pts.mean():+.2f})")

print("\n6. WITHOUT the 10:00-10:29 block (plain live signals)")
E2, EG2 = row("E0 live market, no block", dict(sig=B.sig_plain)) if False else (None, None)
e2 = B.run(sig=B.sig_plain); g2 = igf(G.run(sig=G.sig_plain)); p2 = B.run(sig=B.sig_plain, pull=.25); pg2 = igf(G.run(sig=G.sig_plain, pull=.25)); s2 = B.run(sig=B.sig_plain, pull=.25, pending="replace", rule="spread", buf=1.0, slip=1)
for lab, d, g in (("E0 no block", e2, g2), ("P1 no block", p2, pg2), ("P1 strict no block", s2, None)):
    print(f"   {lab:20s} {L3(d)} | wm {worst_month(d):+5.0f} | IG {g[g.filled==1].pts.sum() if g is not None else float('nan'):+6.0f}" + ("" if d is e2 else f" | paired t all {paired_t(d, e2, np.datetime64('2020'), np.datetime64('2027'))[0]:+.2f}"))

print("\n7. COST. spread (points) charged per trade, mean by year:", " ".join(f"{y}:{B.cost[E[E.t.dt.year==y].i.values+1].mean():.2f}" for y in range(2020, 2027)), "| IG file:", f"{G.cost[EG.i.values+1].mean():.2f}")
