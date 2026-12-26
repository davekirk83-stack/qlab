"""Doc 471: what a bigger pot unlocks. Reads runs/research/pot_size/out_{today|fulltps}_{pot}.json (checker 470's corrected replay of the live daily runner,
2019-01-02..2026-12-24: pot compounds, stops, 5x exposure cap, day stop and floor applied; fills at daily prices, no spread or financing)."""
import json, io, os, re, collections, pandas as pd
out = []
for p in (400, 1000, 2000, 5000):
    for kind, nm in (("today", "T0 today's rules (TPS on gold, 2 rungs)"), ("fulltps", "full TPS at minimum stake (4 rungs)"), ("F1", "F1 fit 1.0x, sized at a 5% fall"), ("F2", "F2 fit 1.0x, sized at a 10% fall"), ("F3", "F3 fit 0.5x, sized at a 5% fall")):
        f = f"runs/research/pot_size/out_{kind}_{p}.json"
        if not os.path.exists(f): continue
        d = json.load(open(f)); T = pd.read_csv(io.StringIO(d["ledger"]), parse_dates=["closed", "entered"]).sort_values("closed"); eq = p + T.pnl_gbp.cumsum(); dd = (eq / eq.cummax() - 1).min(); y = T.groupby(T.closed.dt.year).pnl_gbp.sum()
        yrs = (T.closed.max() - T.closed.min()).days / 365.25; cagr = (eq.iloc[-1] / p) ** (1 / yrs) - 1; tp = T[T.book == "TPS"]
        lg = f"runs/research/pot_size/log_{kind}_{p}.txt"; c = collections.Counter()
        if os.path.exists(lg):
            for l in open(lg, errors="ignore"):
                if "SKIP" in l or "skip" in l:
                    c["minimum stake too big" if "minimum" in l.lower() else "index risk cap" if "index risk" in l else "exposure cap" if "exposure cap" in l else "one US index" if "already holding" in l else "other"] += 1
        out.append(f"£{p:5d} {nm:38s} end £{eq.iloc[-1]:7.0f} profit £{T.pnl_gbp.sum():6.0f} = {100*cagr:4.1f}%/yr compounded | worst year £{y.min():5.0f} | worst fall {100*dd:5.1f}% | trades {len(T)} | TPS £{tp.pnl_gbp.sum():5.0f} on {tp.market.nunique()} markets | by book {T.groupby('book').pnl_gbp.sum().round(0).to_dict()} | refused: {dict(c)}")
print("\n".join(out)); open("runs/research/pot_size/result.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
