# Check 5: what the skip does to the BOOK. Deleting rows v applying the skip inside the simulation (a skipped ladder frees the slot).
import sys; sys.path.insert(0, "runs/research/checker520")
from lib import *
T = pd.read_pickle(f"{CACHE}/camp.pkl"); UH = "range: upper half"; BG = pd.read_pickle(f"{CACHE}/grid_BTC.pkl").set_index("t").zone
V = {}; newc = []
for c in COINS:
    d = bars(c); U = d.index; base = T[T.coin == c][["t", "r", "n", "texit", "zone_fill", "zone_place"]].copy()
    V[("A base", c)] = base
    V[("B delete rows, fill tag (owner)", c)] = base[base.zone_fill != UH]
    V[("C delete rows, placement tag", c)] = base[base.zone_place != UH]
    for off in (0, 1, 2, 3):
        st = state(d, off) if off else pd.read_pickle(f"{CACHE}/state_{c}.pkl")
        m = simulate(d, skip=lambda j, lvl: tag(st, U[j], lvl)[0] == UH); m["texit"] = U[m.kx.values]; V[(f"D skip INSIDE sim at placement, grid +{off}h", c)] = m
        if off == 0:
            m2 = simulate(d, cancel_at_fill=lambda k, lvl: tag(st, U[k], lvl)[0] == UH); m2["texit"] = U[m2.kx.values]; V[("E cancel INSIDE sim at would-be fill (fill tag)", c)] = m2
            new = m[~m.t.isin(base.t)]; lost = base[(base.zone_place != UH) & ~base.t.isin(m.t)]; newc.append((c, int((base.zone_place == UH).sum()), len(new), new.r.sum(), len(lost), lost.r.sum()))
            bz = BG.reindex(U).values
            m3 = simulate(d, skip=lambda j, lvl: bz[j] == UH); m3["texit"] = U[m3.kx.values]; V[("F (information) skip when BTC is in the upper half of ITS range", c)] = m3
    print(c, "done", flush=True)
names = list(dict.fromkeys(k[0] for k in V))
def pool(nm, coins): x = pd.concat([V[(nm, c)].assign(coin=c) for c in coins]); return x.sort_values("texit")
def rep(x, hsplit): a = x[x.t < hsplit]; b = x[x.t >= hsplit]; return f"n {len(x):4d} total {x.r.sum():+7.1f} mean {x.r.mean():+.3f} worst fall {dd(x.r.values):+6.1f} | first half {a.r.sum():+7.1f} (fall {dd(a.r.values):+5.1f}) second half {b.r.sum():+7.1f} (fall {dd(b.r.values):+5.1f})"
for lab, coins in (("BTC + ETH (the paper book's main coins)", ("BTC", "ETH")), ("BTC only", ("BTC",)), ("ETH only", ("ETH",)), ("ALL TEN", COINS), ("NINE UNSEEN", ALTS)):
    hs = pool("A base", coins).t.median(); print(f"\n== {lab}; halves split at {hs:%d %b %Y}; curve ordered by exit time")
    for nm in names: print(f"  {nm:62s} {rep(pool(nm, coins), hs)}")
print("\n== per coin: total (worst fall)")
print("  " + " " * 62 + " ".join(f"{c:>14s}" for c in COINS))
for nm in names: print(f"  {nm:62s} " + " ".join(f"{V[(nm, c)].r.sum():+7.1f}({dd(V[(nm, c)].sort_values('texit').r.values):+5.1f})" for c in COINS))
print("\n== does the campaign list change when the skip is applied inside the simulation (placement tag, grid +0h)?")
print("   coin  skipped  NEW campaigns that take the freed slot (n, total)  kept campaigns displaced by those (n, total)")
for c, ns, nn, ts, nl, tl in newc: print(f"   {c:5s} {ns:5d}    {nn:3d} {ts:+6.1f}                                        {nl:3d} {tl:+6.1f}")
a = np.array([x[1:] for x in newc], float); print(f"   all ten: skipped {a[:, 0].sum():.0f}, new {a[:, 1].sum():.0f} totalling {a[:, 2].sum():+.1f} (mean {a[:, 2].sum() / a[:, 1].sum():+.3f}), displaced {a[:, 3].sum():.0f} totalling {a[:, 4].sum():+.1f}")
a = a[1:]; print(f"   nine unseen: skipped {a[:, 0].sum():.0f}, new {a[:, 1].sum():.0f} totalling {a[:, 2].sum():+.1f} (mean {a[:, 2].sum() / a[:, 1].sum():+.3f}), displaced {a[:, 3].sum():.0f} totalling {a[:, 4].sum():+.1f}")
# by year, BTC+ETH and all ten: base v in-sim skip
for lab, coins in (("BTC + ETH", ("BTC", "ETH")), ("ALL TEN", COINS)):
    x = pool("A base", coins); y = pool("D skip INSIDE sim at placement, grid +0h", coins); print(f"\n== by year, {lab}: base total -> with skip (inside sim)\n   " + " | ".join(f"{yr} {x.r[x.t.dt.year == yr].sum():+.1f} -> {y.r[y.t.dt.year == yr].sum():+.1f}" for yr in sorted(x.t.dt.year.unique())))
