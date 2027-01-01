"""CHECKER 545: compare two replay545 outputs (demo). usage: python3 -B analyse545.py <orig.json> <patched.json>"""
import json, sys, io, collections
import pandas as pd
o = json.load(open(sys.argv[1])); p = json.load(open(sys.argv[2]))
US = ("US500", "NQ", "WALLST")
def onf(r):
    c = [x for x in r["calls"] if x["book"] == "ONF"]
    return c, [x for x in c if x["ok"]], collections.Counter(("one-US-index" if "one US index" in x["why"] else "index risk cap" if "equity-index risk" in x["why"] else "exposure cap" if "exposure cap" in x["why"] else x["why"][:40]) for x in c if not x["ok"])
for tag, r in (("A", o), ("B", p)):
    c, ok, ref = onf(r); print(f"{tag} {r['runner'].split('/')[-1]}: ONF signals reaching open_pos {len(c)}, opened {len(ok)}, refused {dict(ref)}; end book {r['end_eq']:.2f}; orders {r['n_orders']}")
    skipw = sum("SKIP ONF" in l and "not tomorrow" in l for l in open(sys.argv[1 if tag == "A" else 2].replace(".json", ".log")))
    if skipw: print(f"   weekend/holiday skips logged: {skipw}")
    L = pd.read_csv(io.StringIO(r["ledger"])); t = L[L.book == "ONF"].copy()
    if len(t):
        t["pts"] = t.exit - t.entry; t["nights"] = (pd.to_datetime(t.closed) - pd.to_datetime(t.entered)).dt.days; t["bp"] = 1e4 * t.pts / t.entry
        t["gbp_placed"] = t.pts * t["size"]
        def row(x, nm): print(f"   {nm:26s} n {len(x):3d}  mean {x.pts.mean():+7.1f} pts ({x.bp.mean():+5.1f} bp)  total {x.pts.sum():+8.0f} pts  won {100 * (x.pts > 0).mean():3.0f}%  t {x.bp.mean() / x.bp.std() * len(x) ** .5 if len(x) > 2 else float('nan'):+.2f}  counted £{x.pnl_gbp.sum():+.2f}  at placed stake £{x.gbp_placed.sum():+.2f}")
        row(t, "ONF all trades"); row(t[t.nights == 1], "  one night"); row(t[t.nights > 1], "  weekend/holiday (2+ nights)") if (t.nights > 1).any() else None
        for y, g in t.groupby(pd.to_datetime(t.entered).dt.year): row(g, f"  {y}")
        w = t.sort_values("pts").iloc[0]; wg = t.sort_values("pnl_gbp").iloc[0]; wp = t.sort_values("gbp_placed").iloc[0]
        print(f"   worst in points: {w.entered}->{w.closed} {w.pts:+.0f} pts ({w.bp:+.0f} bp) {w.why} | worst counted £: {wg.entered} £{wg.pnl_gbp:+.2f} | worst at the placed stake: {wp.entered} {wp['size']}/pt £{wp.gbp_placed:+.2f}")
        print(f"   stake placed: {sorted(t['size'].unique())[:4]}..{t['size'].max()}; stop exits: {int(t.why.str.contains('stop').sum())}; nights held: {dict(t.nights.value_counts())}")
        eqd = {d[0]: d[1] for d in r["daylog"]}
        t["pct_book"] = [100 * g / eqd.get(str(e), float('nan')) for g, e in zip(t.pnl_gbp, t.entered)]; print(f"   worst ONF trade as % of the demo book (counted): {t.pct_book.min():+.2f}%; at the placed stake: {min(100 * g / eqd[str(e)] for g, e in zip(t.gbp_placed, t.entered)):+.2f}%")
        # ONF opened beside another US-index position
        ok = [x for x in r["calls"] if x["book"] == "ONF" and x["ok"]]
        bes = [x for x in ok if any(m in US and m != "NQ" and b != "ONF" for b, m in x["held_before"])]
        print(f"   ONF opened beside another US index (US 500 / Wall Street) position: {len(bes)} of {len(ok)}; beside any other US Tech 100 position: {sum(any(m == 'NQ' for b, m in x['held_before']) for x in ok)}")
        mx = max(ok, key=lambda x: x["ntl_after"] / x["eq"]); mr = max(ok, key=lambda x: x["idxrisk_after"] / x["eq"])
        print(f"   right after an ONF entry: highest demo exposure {mx['ntl_after'] / mx['eq']:.2f}x ({mx['d']}); highest index risk {100 * mr['idxrisk_after'] / mr['eq']:.2f}% of book ({mr['d']})")
    mxd = max(r["daylog"], key=lambda d: d[2] / d[1]); mxp = max(r["daylog"], key=lambda d: d[3] / d[1]); mri = max(r["daylog"], key=lambda d: d[4] / d[1])
    print(f"   whole run, end of day: highest exposure as the demo counts it {mxd[2] / mxd[1]:.2f}x ({mxd[0]}); at stakes actually placed {mxp[3] / mxp[1]:.2f}x ({mxp[0]}); highest index risk {100 * mri[4] / mri[1]:.2f}% ({mri[0]})")
    on = [d for d in r["daylog"] if any(b == "ONF" for b, m in d[5])]
    if on:
        a = max(on, key=lambda d: d[2] / d[1]); b2 = max(on, key=lambda d: d[3] / d[1]); print(f"   nights ONF is held: {len(on)}; highest exposure those nights {a[2] / a[1]:.2f}x counted ({a[0]}), {b2[3] / b2[1]:.2f}x at placed stakes ({b2[0]})")
# other books: entries that differ
key = lambda x: (x["d"], x["job"], x["book"], x["mkt"])
A = {key(x): x for x in o["calls"] if x["book"] != "ONF"}; B = {key(x): x for x in p["calls"] if x["book"] != "ONF"}
ch = []
for k in sorted(set(A) | set(B)):
    a, b = A.get(k), B.get(k)
    sa = "-" if a is None else ("OPEN" if a["ok"] else "refused: " + a["why"][:70]); sb = "-" if b is None else ("OPEN" if b["ok"] else "refused: " + b["why"][:70])
    if (a is None) != (b is None) or (a and b and a["ok"] != b["ok"]): ch.append((k, sa, sb, b["held_before"] if b else a["held_before"]))
print(f"\nOTHER BOOKS: open_pos decisions that differ (opened v refused v no call): {len(ch)}; same decision but different size: {sum(1 for k in set(A) & set(B) if A[k]['ok'] and B[k]['ok'] and abs(A[k]['size'] - B[k]['size']) > 1e-9)}")
cnt = collections.Counter((k[2], ("opened in B only" if sb == "OPEN" and sa != "OPEN" else "opened in A only" if sa == "OPEN" and sb != "OPEN" else "other")) for k, sa, sb, h in ch); print("  by book:", dict(cnt))
direct = [(k, sa, sb, h) for k, sa, sb, h in ch if any(b_ == "ONF" for b_, m_ in h)]
print(f"  of which with an ONF position open at that moment (direct effect): {len(direct)}")
for k, sa, sb, h in ch[:int(sys.argv[3]) if len(sys.argv) > 3 else 40]: print("  ", *k, "| A:", sa, "| B:", sb, "| ONF held" if any(b_ == "ONF" for b_, m_ in h) else "")
LA = pd.read_csv(io.StringIO(o["ledger"])); LB = pd.read_csv(io.StringIO(p["ledger"]))
g = pd.concat([LA.groupby("book").pnl_gbp.agg(["count", "sum"]), LB.groupby("book").pnl_gbp.agg(["count", "sum"])], axis=1, keys=["A", "B"]).fillna(0).round(2); g["d_sum"] = (g[("B", "sum")] - g[("A", "sum")]).round(2); print(g.to_string())
