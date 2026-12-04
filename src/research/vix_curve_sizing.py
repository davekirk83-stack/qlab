"""Doc 342 part 2 - sizing the IBS dip book by the VIX curve. Found in part 1 (Nasdaq 100 and S&P 500): dip trades entered the day after the curve was
inverted (VIX >= VIX3M) made 2.5 to 5 times as much per trade as the rest, in both periods. That was found by looking, so it needs data it was not found on.
UNSEEN MARKETS = the verdict on whether the effect is real: the same split on IBS < 0.2 dip trades in Wall Street (DJI), Germany 40 (DAX) and FTSE 100,
none of which were looked at. CONFIRMED only if inverted-curve trades beat the rest in BOTH periods (2008-15, 2016-Nov 2026) on at least two of the three.
SIZING VARIANTS (fixed before the run), Nasdaq 100 and S&P 500 IBS book: BASE 1x always | BOOST 2x when the curve was inverted the day before entry, else 1x |
INVERTED ONLY 1x. Costs 1 bp + 1.9 bp per night. Reported: return a year, worst drawdown, return per drawdown, per period.
PROPOSED for the demo IBS book only if the unseen markets confirm AND BOOST beats BASE on return per drawdown in both periods on both US markets."""
import sys, numpy as np, pandas as pd
src = open("src/research/vix_term_structure.py").read(); exec(src[:src.index("H = 20; rows = []")])
print("UNSEEN MARKETS, IBS dip trades, mean per trade: curve inverted the day before entry / normal")
conf = 0
for nm in ("DJI", "DAX", "FTSE"):
    d = load(nm); c = d.close; inv = (ratio.reindex(d.index).ffill() >= 1.0); e, xf = strategies(d)["IBS < 0.2"]; t = trades(c, e.fillna(False), xf); t["inv"] = inv.shift(1).reindex(t.t0).values; ok = True; out = []
    for p0, p1 in (("2008", "2015"), ("2016", "2026")):
        tt = t[(t.t0 >= p0) & (t.t0 <= p1 + "-12-31")]; a, b = tt.r[tt.inv == True], tt.r[tt.inv == False]; ok &= bool(a.mean() > b.mean()); out.append(f"{p0}-{p1}: n {len(a)} / {len(b)}, {a.mean()*100:+.2f}% / {b.mean()*100:+.2f}%")
    conf += ok; print(f"  {nm:5s} " + " | ".join(out) + ("  -> better in both" if ok else "  -> not in both"))
print("CONFIRMED on unseen markets:", "YES" if conf >= 2 else "NO", f"({conf} of 3)")
rows = []
for nm in ("NDX", "SPX"):
    d = load(nm); c = d.close; r = c.pct_change().fillna(0); inv = (ratio.reindex(d.index).ffill() >= 1.0).shift(1); e, xf = strategies(d)["IBS < 0.2"]; t = trades(c, e.fillna(False), xf)
    for v, (a, b) in {"BASE": (1, 1), "BOOST": (2, 1), "INVERTED ONLY": (1, 0)}.items():
        s = pd.Series(0.0, index=d.index)
        for _, row in t.iterrows():
            o = inv.get(row.t0)
            if pd.isna(o): continue
            sz = a if o else b
            if sz == 0: continue
            i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1); s.iloc[i + 1:j + 1] += sz * (r.iloc[i + 1:j + 1].values - FUND); s.iloc[j] -= sz * SPREAD
        for p0, p1 in (("2008", "2015"), ("2016", "2026")):
            z = s[p0:p1]; eq = (1 + z).cumprod(); cagr = eq.iloc[-1] ** (252 / len(z)) - 1; dd = (eq / eq.cummax() - 1).min()
            rows.append(dict(market=nm, variant=v, period=f"{p0}-{p1}", cagr=round(cagr * 100, 1), dd=round(dd * 100, 1), ret_per_dd=round(cagr / abs(dd), 2)))
O = pd.DataFrame(rows); print(O.pivot_table(index=["market", "variant"], columns="period", values=["cagr", "dd", "ret_per_dd"], sort=False).to_string()); O.to_csv("runs/research/vix_curve_sizing.csv", index=False)
B = O[O.variant == "BASE"].set_index(["market", "period"]); X = O[O.variant == "BOOST"].set_index(["market", "period"]); k = int((X.ret_per_dd > B.ret_per_dd).sum())
print(f"BOOST beats BASE on return per drawdown in {k} of 4 -> {'PROPOSED for the demo IBS book' if (k == 4 and conf >= 2) else 'not proposed'}")
