"""Checker 568 part 4: independent rebuild of runs/research/mdd/out_vote2.txt. Own code throughout (no import of the research scripts)."""
import sys, math, numpy as np, pandas as pd
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); return d[d.high > d.low]
def wilder_rsi(c, n):
    out = [math.nan] * len(c); u = v = None
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]; g = max(ch, 0.0); l_ = max(-ch, 0.0)
        if u is None: u, v = g, l_       # ewm(adjust=False) starts from the first observation
        else: u = u + (g - u) / n; v = v + (l_ - v) / n
        out[i] = 100.0 if v == 0 and u > 0 else (math.nan if v == 0 else 100 - 100 / (1 + u / v))
    return np.array(out)
def walk(E, X):
    """in-trade after each close: enter at a signal close, out at the first later close meeting the exit, no entry on an exit day."""
    out = np.zeros(len(E), bool); inn = False
    for i in range(len(E)):
        if inn:
            if X[i]: inn = False
        elif E[i]: inn = True
        out[i] = inn
    return out
def votes(d):
    c, h, l = d.close.values, d.high.values, d.low.values; n = len(c); r2 = wilder_rsi(c, 2); dow = d.index.dayofweek.values
    def mean(k, i): return c[i - k + 1:i + 1].mean() if i >= k - 1 else math.nan
    E = {k: np.zeros(n, bool) for k in ("D7", "CR", "3D", "R3", "TT", "MDD")}; X = {k: np.zeros(n, bool) for k in E}
    for i in range(n):
        m200, m5 = mean(200, i), mean(5, i); up = i >= 199 and c[i] > m200
        if i >= 6:
            E["D7"][i] = up and c[i] == c[i - 6:i + 1].min(); X["D7"][i] = c[i] >= c[i - 6:i + 1].max()
        if i >= 2:
            E["CR"][i] = up and (r2[i] + r2[i - 1] < 35)
        X["CR"][i] = r2[i] > 65; X["R3"][i] = r2[i] > 70
        if i >= 4:
            X["3D"][i] = c[i] > m5; X["MDD"][i] = c[i] > m5
            E["3D"][i] = up and c[i] < m5 and all(h[i - k] < h[i - k - 1] and l[i - k] < l[i - k - 1] for k in range(3))
        if i >= 3:
            E["R3"][i] = up and r2[i] < r2[i - 1] < r2[i - 2] and r2[i - 2] < 60 and r2[i] < 10
        if i >= 1: E["TT"][i] = dow[i] == 0 and c[i] < c[i - 1]
        X["TT"][i] = True
        if i >= 5: E["MDD"][i] = sum(c[j] < c[j - 1] for j in range(i - 4, i + 1)) >= 4 and c[i] < m5
    return {k: walk(E[k], X[k]) for k in E}
def sim(d, on, natr=14, mult=5.0, fund=0.00019, ent_cost=0.0001, stop=True):
    """on[i] = a vote is in a trade after close i -> position held from close i to close i+1."""
    O, H, L, C = (d[k].values for k in ("open", "high", "low", "close")); n = len(C)
    tr = np.array([H[i] - L[i] if i == 0 else max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(n)])
    atr = np.array([tr[i - natr + 1:i + 1].mean() if i >= natr - 1 else math.nan for i in range(n)])
    r = np.zeros(n); ent = np.zeros(n); held = False; lvl = math.nan; nst = 0
    for t in range(max(15, natr + 1), n):
        if not on[t - 1]: held = False; continue
        if not held: held = True; lvl = C[t - 1] - mult * atr[t - 1]; ent[t] = 1; r[t] -= ent_cost
        if stop and L[t] <= lvl: r[t] += min(lvl, O[t]) / C[t - 1] - 1 - fund; held = False; nst += 1
        else: r[t] += C[t] / C[t - 1] - 1 - fund
    return pd.Series(r, index=d.index), pd.Series(ent, index=d.index), nst
def st(r, a, b):
    x = r[a:b]; e = (1 + x).cumprod(); return x.mean() * 252 * 100, (e / e.cummax() - 1).min() * 100, x.mean() / x.std() * math.sqrt(252), (x.groupby(x.index.year).sum() * 100)
PER = (("2000", "2012"), ("2013", "2026"), ("2009", "2026"), ("2000", "2008"), ("2000", "2026"))
for f in ("NDX", "SPX"):
    d = load(f); v = votes(d); five = v["D7"] | v["CR"] | v["3D"] | v["R3"] | v["TT"]; six = five | v["MDD"]
    print(f"\n==== {f}: {len(d)} bars {d.index[0].date()}..{d.index[-1].date()}; MDD-only days (held over) {int((v['MDD'] & ~five)[:-1].sum())}")
    for lab, kw in (("BASE 5 x ATR14 stop", {}), ("5 x ATR20 stop (runner's)", {"natr": 20}), ("no stop", {"stop": False}), ("double costs", {"fund": 0.00038, "ent_cost": 0.0002})):
        r0, e0, n0 = sim(d, five, **kw); r1, e1, n1 = sim(d, six, **kw); print(f"-- {lab}: stops hit five {n0}, with MDD {n1}")
        for a, b in PER:
            A, B = st(r0, a, b), st(r1, a, b)
            print(f"  {a}-{b}  five votes: annual {A[0]:+6.2f}% max fall {A[1]:6.1f}% Sharpe {A[2]:.2f} worst yr {A[3].min():+5.1f}% | + MDD vote: annual {B[0]:+6.2f}% max fall {B[1]:6.1f}% Sharpe {B[2]:.2f} worst yr {B[3].min():+5.1f}%")
        A, B = st(r0, "2000", "2012"), st(r1, "2000", "2012"); A2, B2 = st(r0, "2013", "2026"), st(r1, "2013", "2026")
        print(f"  PASS MARK: 2000-12 higher {B[0] > A[0]}, 2013-26 higher {B2[0] > A2[0]}, 2013-26 fall deeper by {A2[1] - B2[1]:.1f} pts (<= 2: {A2[1] - B2[1] <= 2}) -> {'MET' if B[0] > A[0] and B2[0] > A2[0] and A2[1] - B2[1] <= 2 else 'NOT MET'}")
        if lab.startswith("BASE") or "ATR20" in lab:
            x = r1 - r0; y = x.groupby(x.index.year).sum() * 100; print("  extra % by year:", y.round(1).to_dict())
            tot = y.sum(); e02 = y[(y.index <= 2002)].sum(); print(f"  extra total 2000-26 {tot:+.1f} pts; from 2000-02 {e02:+.1f} ({e02 / tot:.0%}); from 2003-26 {tot - e02:+.1f} ({(tot - e02) / 24:+.2f} a year)")
            y2 = y[y.index >= 2013]; by = y2.idxmax(); print(f"  2013-26: extra {y2.sum():+.1f} pts over 14 years ({y2.sum() / 14:+.2f}/yr); best year {by} {y2.max():+.1f}; without it {y2.sum() - y2.max():+.1f} ({(y2.sum() - y2.max()) / 13:+.2f}/yr); years up {int((y2 > 0.05).sum())}, down {int((y2 < -0.05).sum())}, flat {int((y2.abs() <= 0.05).sum())}")
            for a, b in (("2000", "2012"), ("2013", "2026")):
                m0 = r0[a:b]; m1 = r1[a:b]; k = m1.index.year != (2022 if a == "2013" else 2000)
                print(f"    {a}-{b} without {'2022' if a == '2013' else '2000'}: five {m0[k].mean() * 252 * 100:+.2f}%  + MDD {m1[k].mean() * 252 * 100:+.2f}%")
            # the days the new vote alone holds the position
            only = pd.Series(np.r_[False, (v["MDD"] & ~five)[:-1]], index=d.index); z = r1[only]
            for a, b in (("2000", "2002"), ("2003", "2012"), ("2013", "2026"), ("2000", "2026")):
                q = z[a:b]; print(f"    MDD-only days {a}-{b}: n {len(q)}, mean {q.mean() * 1e4:+.1f}bp a day, t {q.mean() / q.std() * math.sqrt(len(q)):+.2f}, sum {q.sum() * 100:+.1f}%")
