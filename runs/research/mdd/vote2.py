import sys, io, contextlib, numpy as np, pandas as pd
sys.argv = ["x"]
with contextlib.redirect_stdout(io.StringIO()):
    src = open("src/research/connors_stack.py").read(); exec(src[:src.index("res = {}")])
def inpos(d, e, x):
    c = d.close; t = trades(c, e.fillna(False), x); s = pd.Series(False, index=d.index)
    for _, w in t.iterrows(): s.iloc[c.index.get_loc(w.t0) + 1:c.index.get_loc(w.t1) + 1] = True
    return s
def mdd(d):
    c = d.close; e = ((c < c.shift(1)).astype(int).rolling(5).sum() >= 4) & (c < c.rolling(5).mean()); xv = (c > c.rolling(5).mean()).values
    return e, (lambda i, j: bool(xv[j]))
def sim(d, pos):
    """pos[t] True = held over the night into day t (decided at close t-1). Disaster stop 5 ATR under the entry close."""
    O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; tr = np.maximum(H - L, np.maximum(abs(H - np.roll(C, 1)), abs(L - np.roll(C, 1)))); atr = pd.Series(tr).rolling(14).mean().values
    P = pos.values; ret = np.zeros(len(C)); ent = np.zeros(len(C)); held = False; stop = np.nan; nst = 0
    for t in range(15, len(C)):
        if P[t]:
            if not held: held = True; stop = C[t - 1] - 5 * atr[t - 1]; ent[t] = 1
            if L[t] <= stop:
                x = min(stop, O[t]); ret[t] = x / C[t - 1] - 1 - 0.00019; nst += 1; held = False   # stopped; re-opens at this close if still on (next loop)
            else: ret[t] = C[t] / C[t - 1] - 1 - 0.00019
        else: held = False
    r = pd.Series(ret - 0.0001 * ent, index=d.index); return r, nst, ent
def st(r, ent, a, b):
    x = r[a:b]; e = (1 + x).cumprod(); y = x.groupby(x.index.year).sum()
    return f"annual {x.mean() * 252 * 100:+6.2f}% Sharpe {x.mean() / x.std() * np.sqrt(252):.2f} worst year {y.min() * 100:+5.1f}% max fall {(e / e.cummax() - 1).min() * 100:6.1f}% entries/yr {pd.Series(ent, index=r.index)[a:b].sum() / (len(x) / 252):.0f}"
for f in ("NDX", "SPX"):
    d = load(f); S = {k: v for k, v in strategies(d).items() if not k.startswith("IBS")}; u5 = pd.Series(False, index=d.index)
    for k, (e, x) in S.items(): u5 = u5 | inpos(d, e, x)
    m = inpos(d, *mdd(d)); r0, n0, e0 = sim(d, u5); r1, n1, e1 = sim(d, u5 | m)
    print(f"{f}: stops hit: five votes {n0}, with MDD vote {n1}; MDD-only days {int((m & ~u5).sum())}")
    for a, b in (("2000", "2012"), ("2013", "2026"), ("2000", "2008"), ("2009", "2026"), ("2019", "2026"), ("2000", "2026")):
        print(f"  {a}-{b}  five votes: {st(r0, e0, a, b)}\n  {a}-{b}  + MDD vote: {st(r1, e1, a, b)}")
    x = (r1 - r0); y = x.groupby(x.index.year).sum() * 100; print("  extra % by year:", y.round(1).to_dict())
