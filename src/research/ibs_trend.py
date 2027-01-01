"""Doc 550: the live IBS rule by trend state, weekday, depth; and 'skip the euphoria'. Rules: runs/research/ibs_trend/RULES.md."""
import pandas as pd, numpy as np
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0, parse_dates=True); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna()
S = load("SPX"); sma = S.close.rolling(200).mean(); spx_up = (S.close > sma)
def ts(x): return x.mean() / (x.std() / len(x) ** .5) if len(x) > 5 and x.std() > 0 else np.nan
def line(lab, t):
    if len(t) < 8: return f"  {lab:34s} n {len(t)}"
    a, b = t[t.d < "2013"], t[t.d >= "2013"]; return f"  {lab:34s} n {len(t):4d} avg {t.r.mean()*1e4:+6.1f}bp (t {ts(t.r):+4.1f}) won {(t.r>0).mean():.0%} worst {t.r.min()*100:+5.1f}% | 2000-12 {a.r.mean()*1e4:+6.1f} (n {len(a)}) | 2013-26 {b.r.mean()*1e4:+6.1f} (n {len(b)}, t {ts(b.r):+.1f})"
for name in ("NDX", "SPX"):
    d = load(name); ibs = (d.close - d.low) / (d.high - d.low).replace(0, np.nan); own_up = d.close > d.close.rolling(200).mean(); c, h = d.close.values, d.high.values; T = []; i = 200
    while i < len(d) - 1:
        if ibs.iloc[i] < 0.2:
            j = i + 1
            while j < len(d) - 1 and not (c[j] > h[j - 1]) and j - i < 5: j += 1
            T.append(dict(d=d.index[i], r=c[j] / c[i] - 1 - 0.0002 - 0.0002 * (d.index[j] - d.index[i]).days, ibs=ibs.iloc[i], dow=d.index[i].dayofweek, spx=bool(spx_up.reindex([d.index[i]], method="ffill").iloc[0]), own=bool(own_up.iloc[i]), hold=j - i)); i = j
        else: i += 1
    T = pd.DataFrame(T); print(f"\n== {name}: live IBS rule (IBS < 0.2, out on a close above yesterday's high, 5 days max)"); print(line("all", T))
    print(line("S&P above its 200-day", T[T.spx])); print(line("S&P below its 200-day", T[~T.spx])); print(line("own index above 200-day", T[T.own])); print(line("own index below 200-day", T[~T.own]))
    for k, nm in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")): print(line(f"entry close on {nm}", T[T.dow == k]))
    print(line("IBS < 0.1", T[T.ibs < .1])); print(line("IBS 0.1-0.2", T[T.ibs >= .1]))
    for u, ul in ((True, "S&P above"), (False, "S&P below")): print(line(f"{ul}, IBS < 0.1", T[(T.spx == u) & (T.ibs < .1)])); print(line(f"{ul}, IBS 0.1-0.2", T[(T.spx == u) & (T.ibs >= .1)]))
    T.to_csv(f"runs/research/ibs_trend/trades_{name}.csv", index=False)
    # D: skip the euphoria - next-day return after a close with IBS > 0.8 against other days
    nx = d.close.pct_change().shift(-1); g = pd.DataFrame(dict(d=d.index, r=nx.values, e=(ibs > 0.8).values, up=spx_up.reindex(d.index, method="ffill").values)).dropna()
    print("  next-day return:"); print(line("after IBS > 0.8", g[g.e])); print(line("after IBS <= 0.8", g[~g.e])); print(line("after IBS > 0.8, S&P above 200d", g[g.e & g.up.astype(bool)])); print(line("after IBS > 0.8, S&P below 200d", g[g.e & ~g.up.astype(bool)]))
    for lab, q in (("2000-12", g[g.d < "2013"]), ("2013-26", g[g.d >= "2013"])):
        al = (1 + q.r).prod() ** (252 / len(q)) - 1; sk = (1 + q.r.where(~q.e, 0)).prod() ** (252 / len(q)) - 1; print(f"  {lab}: always long {al:+.1%} a year; stepping out after IBS > 0.8 {sk:+.1%} a year (in the market {1-q.e.mean():.0%} of days)")
