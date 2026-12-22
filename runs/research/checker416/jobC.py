"""Checker 416 job C: own rebuild of two dip_delay lines (LOW50, IBS; delay 0 v 1), 16 indices, close fills, 3bp + 7%/yr per calendar night."""
import numpy as np, pandas as pd
IDX = ["SPX", "NDX", "DJI", "RUT", "FTSE", "DAX", "CAC", "AEX", "IBEX", "SMI", "STOXX50", "N225", "HSI", "KOSPI", "ASX", "TSX"]
def load(m):
    d = pd.read_csv(f"data_daily/{m}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize()
    d = d[~d.index.duplicated()].apply(pd.to_numeric, errors="coerce").dropna(); return d[(d.close > 0) & (d.index >= "2000-01-01")]
def per(t): return "2000-09" if t.year <= 2009 else "2010-17" if t.year <= 2017 else "2018-26"
rows = []; daily = {}
for m in IDX:
    d = load(m); c = d.close.values; n = len(c); ma = d.close.rolling(200).mean(); ok = ma.notna().values
    low50 = ok & (d.close <= d.close.rolling(50).min()).values
    rng = (d.high - d.low).values; ibs = np.where(rng > 0, (c - d.low.values) / np.where(rng > 0, rng, 1), np.nan); ibsE = ok & (ibs < 0.2)
    ibsX = np.r_[False, c[1:] > d.high.values[:-1]]
    days = d.index.values
    for book, en, ex, mx in (("LOW50", low50, np.zeros(n, bool), 5), ("IBS", ibsE, ibsX, 5)):
        for dl in (0, 1):
            e = np.r_[np.zeros(dl, bool), en[:n - dl]] if dl else en
            pnl = np.zeros(n); i = 0
            while i < n - 1:
                if e[i]:
                    j = i + 1
                    while j < n - 1 and not ex[j] and j - i < mx: j += 1
                    nights = int((days[j] - days[i]) / np.timedelta64(1, "D")); r = c[j] / c[i] - 1 - 0.0003 - 0.07 * nights / 365
                    rows.append((book, dl, m, d.index[i], d.index[j], r, nights))
                    for k in range(i + 1, j + 1): pnl[k] += c[k] / c[k - 1] - 1 - 0.07 * int((days[k] - days[k - 1]) / np.timedelta64(1, "D")) / 365
                    pnl[j] -= 0.0003; i = j + 1  # no re-entry on the exit close (as theirs)
                else: i += 1
            daily[(book, dl, m)] = pd.Series(pnl, index=d.index)
T = pd.DataFrame(rows, columns=["book", "dl", "mkt", "t", "tx", "r", "nights"]); T["per"] = T.t.map(per); L = []
def dd(s, comp):
    eq = (1 + s).cumprod() if comp else 1 + s.cumsum(); x = eq / eq.cummax() - 1 if comp else eq - eq.cummax(); return x.min(), x.idxmin(), eq[:x.idxmin()].idxmax()
for book in ("LOW50", "IBS"):
    for dl in (0, 1):
        for lab, ms in (("all 16", IDX), ("S&P+Nasdaq", ["SPX", "NDX"])):
            x = T[(T.book == book) & (T.dl == dl) & T.mkt.isin(ms)]; nm = len(ms)
            eqm = x.groupby(x.t.dt.to_period("M")).r.sum() / nm; cm = eqm.cumsum(); theirs = (cm - cm.cummax()).min()
            pool = pd.concat([daily[(book, dl, m)] for m in ms], axis=1, sort=True).fillna(0).mean(axis=1); a, at, a0 = dd(pool, False); b, bt, b0 = dd(pool, True)
            pp = " | ".join(f"{p} {1e4*g.r.mean():+.0f}bp {100*g.r.sum()/nm/9:+.1f}%/yr" for p, g in x.groupby("per"))
            L.append(f"{book} delay {dl} {lab:10s} {len(x):5d} trades avg {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():.0f}% | {100*x.r.sum()/nm/26.9:+.2f}%/yr | {pp}")
            L.append(f"      worst fall: their measure (monthly sums of trades by entry month, avg per market) {100*theirs:+.1f}% | daily marked, added {100*a:+.1f}% ({a0.date()} to {at.date()}) | daily marked, compounded {100*b:+.1f}%")
            if lab != "all 16":
                for m in ms:
                    s = daily[(book, dl, m)]; a, at, a0 = dd(s, False); b, bt, b0 = dd(s, True); xm = x[x.mkt == m]
                    L.append(f"      {m}: {len(xm)} trades, sum {100*xm.r.sum():+.0f}%, worst fall daily added {100*a:+.1f}% ({a0.date()} to {at.date()}), compounded {100*b:+.1f}% ({b0.date()} to {bt.date()}); time in market {100*(s!=0).mean():.0f}%")
    L.append("")
# does the delay-1 advantage of LOW50 hold up? per-year difference and the first day's move
for book in ("LOW50", "IBS"):
    for lab, ms in (("all 16", IDX), ("S&P+Nasdaq", ["SPX", "NDX"])):
        x = T[(T.book == book) & T.mkt.isin(ms)]; y = x.groupby([x.t.dt.year, "dl"]).r.sum().unstack().fillna(0) / len(ms); df = y[1] - y[0]
        L.append(f"{book} {lab}: delay1 minus delay0 per year: mean {100*df.mean():+.2f}%/yr, t {df.mean()/(df.std()/len(df)**.5):+.2f}, delay1 better in {int((df>0).sum())}/{len(df)} years; by period " + " ".join(f"{p}:{100*g.mean():+.2f}" for p, g in df.groupby(df.index.map(lambda v: per(pd.Timestamp(v, 1, 1))))))
print("\n".join(L)); open("runs/research/checker416/jobC.txt", "w").write("\n".join(L))
