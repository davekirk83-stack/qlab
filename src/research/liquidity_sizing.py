"""Doc 339 Next - does sizing the IBS dip book by the Fed net-liquidity regime improve it? (regime exactly as src/research/liquidity_regime.py: ON = net
liquidity above its level 4 weeks earlier, Wednesday value used from the following Monday.)
VARIANTS (fixed before the run), IBS < 0.2 book (doc 306 rule) on Nasdaq 100 and S&P 500, position size set at entry by the regime that day:
  BASE 1x always | TILT 1x in ON, 0.5x in OFF | FILTER ON only | (control) OFF only | TILT-UP 1.25x in ON, 0.5x in OFF (about the same average size as BASE).
Costs as doc 306 (1 bp spread, 1.9 bp per night). Periods 2003-15 and 2016-Nov 2026.
ADOPTION CONDITION (fixed now): a variant is proposed for the demo IBS book only if it beats BASE on return per unit of worst drawdown in BOTH periods on
BOTH markets, and TILT-UP must also not have a worse drawdown than BASE in either period. REPORT money first: return a year, worst drawdown, per period."""
import sys, numpy as np, pandas as pd
src = open("src/research/liquidity_regime.py").read(); exec(src[:src.index("for k in (4, 13):")])
V = {"BASE": (1, 1), "TILT": (1, .5), "FILTER": (1, 0), "OFF only": (0, 1), "TILT-UP": (1.25, .5)}; rows = []
for nm in ("NDX", "SPX"):
    d = load(nm); c = d.close; r = c.pct_change().fillna(0); on = regime(d.index, 4); e, xf = strategies(d)["IBS < 0.2"]; t = trades(c, e.fillna(False), xf)
    for v, (a, b) in V.items():
        s = pd.Series(0.0, index=d.index)
        for _, row in t.iterrows():
            o = on.get(row.t0)
            if pd.isna(o): continue
            sz = a if o == 1 else b
            if sz == 0: continue
            i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1); s.iloc[i + 1:j + 1] += sz * (r.iloc[i + 1:j + 1].values - FUND); s.iloc[j] -= sz * SPREAD
        for p0, p1 in (("2003", "2015"), ("2016", "2026")):
            z = s[p0:p1]; eq = (1 + z).cumprod(); cagr = eq.iloc[-1] ** (252 / len(z)) - 1; dd = (eq / eq.cummax() - 1).min()
            rows.append(dict(market=nm, variant=v, period=f"{p0}-{p1}", cagr=round(cagr * 100, 1), dd=round(dd * 100, 1), ret_per_dd=round(cagr / abs(dd), 2), sharpe=round(z.mean() / z.std() * np.sqrt(252), 2)))
O = pd.DataFrame(rows); print(O.pivot_table(index=["market", "variant"], columns="period", values=["cagr", "dd", "ret_per_dd"], sort=False).to_string()); O.to_csv("runs/research/liquidity_sizing.csv", index=False)
B = O[O.variant == "BASE"].set_index(["market", "period"])
for v in ("TILT", "FILTER", "TILT-UP"):
    X = O[O.variant == v].set_index(["market", "period"]); ok = bool((X.ret_per_dd > B.ret_per_dd).all()) and (v != "TILT-UP" or bool((X.dd >= B.dd).all()))
    print(f"{v}: beats BASE on return per drawdown in {int((X.ret_per_dd > B.ret_per_dd).sum())} of 4 market-periods -> {'PROPOSED for demo' if ok else 'not proposed'}")
