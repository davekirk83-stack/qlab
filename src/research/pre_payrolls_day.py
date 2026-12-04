"""Doc 332 part 2 - the DAY BEFORE PAYROLLS on an independent period. Found by looking on 2016-Nov 2026 (src/research/event_check_live_books.py): the dip sleeves' results on
the day before payrolls are worse than on their other active days (IBS US Tech 100 -24.9 bp against +17.3 bp, t -3.15; ONF, WVB, RSI4, RSI4L, TPS the same direction).
INDEPENDENT TEST (fixed now): the same measurement on 2000-2015, which was not looked at. IBS dip book version A (src/research/ladder_ibs.py) on US Tech 100 and S&P 500,
and the plain index's own close-to-close return for reference. 'Day before payrolls' = the trading day before the first Friday of the month (the checker found true
release dates change little). CONFIRMED (fixed now) if, on 2000-2015, the IBS book's mean result on day-before-payrolls active days is below its other active days on
BOTH indices and the pooled difference has t <= -1.65. Then the sit-out version (flat on that day: no new entry at the prior close... implemented as zero result that day)
is scored on Sharpe for both periods."""
import io, contextlib, numpy as np, pandas as pd
src = open("src/research/ladder_ibs.py").read(); ns = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("res = {}")], ns)
bd = pd.bdate_range("1999-12-01", "2027-01-31"); nfp = [x for x in bd if x.dayofweek == 4 and x.day <= 7]; pre = pd.DatetimeIndex([bd[bd.get_loc(x) - 1] for x in nfp]); nf = pd.DatetimeIndex(nfp)
sh = lambda x: x.mean() / x.std() * np.sqrt(252); pooled = {}
for nm in ("NDX", "SPX"):
    d = ns["load"](nm); s, _, _ = ns["run"](d, 0, 0); s.index = s.index.tz_localize(None).normalize(); idx = d.close.pct_change(); idx.index = idx.index.tz_localize(None).normalize(); print(f"\n== {nm}")
    for lab, m in (("2000-2015 (independent)", s.index < "2016-01-01"), ("2016-2026 (where it was found)", s.index >= "2016-01-01")):
        r = s[m] * 1e4; act = r != 0; e = r[act & r.index.isin(pre)]; o = r[act & ~r.index.isin(pre)]; t = (e.mean() - o.mean()) / np.sqrt(e.var() / len(e) + o.var() / len(o))
        p = r[act & r.index.isin(nf)]; ix = idx[m] * 1e4
        print(f"  {lab:30s} IBS book: day before payrolls n {len(e):3d} mean {e.mean():+6.1f}bp vs other active days {o.mean():+6.1f}bp (t {t:+.2f}) | payrolls day itself {p.mean():+6.1f}bp"
              f" | index itself: day before {ix[ix.index.isin(pre)].mean():+5.1f}bp, payrolls day {ix[ix.index.isin(nf)].mean():+5.1f}bp, other days {ix[~ix.index.isin(pre) & ~ix.index.isin(nf)].mean():+5.1f}bp"
              f" | Sharpe as traded {sh(s[m]):.2f}, flat the day before payrolls {sh(s[m].where(~s[m].index.isin(pre), 0.0)):.2f}")
        if lab.startswith("2000"): pooled[nm] = (e, o)
E = pd.concat([pooled[k][0] for k in pooled]); O_ = pd.concat([pooled[k][1] for k in pooled]); t = (E.mean() - O_.mean()) / np.sqrt(E.var() / len(E) + O_.var() / len(O_))
ok = all(pooled[k][0].mean() < pooled[k][1].mean() for k in pooled) and t <= -1.65
print(f"\n2000-2015 pooled: day before payrolls {E.mean():+.1f}bp (n {len(E)}) vs {O_.mean():+.1f}bp, t {t:+.2f}  ->  PRE-REGISTERED:", "CONFIRMED" if ok else "NOT CONFIRMED")
