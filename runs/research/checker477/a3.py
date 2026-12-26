import glob, os, numpy as np, pandas as pd
R = "/home/claude/qlab/"; O = R + "runs/research/checker477/"; X = pd.read_pickle(O + "X.pkl")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
# union calendar
C = X.pivot(index="t", columns="sym", values="c"); V = None
live = C.notna() & (C.notna().cumsum() > 0) ; started = C.notna().cumsum() > 0
P("union index days", len(C), "per year", round(len(C) / 22, 1), "; holes (share started, no price that day): %.2f%% of cells" % (100 * (started & C.isna()).values.sum() / started.values.sum()))
pos = C.notna().cumsum()
own = (pos.shift(-63) - pos)
P("own trading days inside 63 union rows: mean %.2f, min %d, 5th pct %d" % (np.nanmean(own.values[started.values]), np.nanmin(own.values[started.values]), np.nanpercentile(own.values[started.values], 5)))
fw = C.shift(-63) / C - 1
P("share-days with a price whose union-row forward is blank because row t+63 is a hole: %.2f%%" % (100 * (C.notna() & C.shift(-63).isna() & (pos.shift(-63).notna())).values[:-63].sum() / C.notna().values[:-63].sum()))
# first-of-month union day: how many shares have no price
first = pd.Series(C.index, index=C.index).groupby(C.index.to_period("M")).transform("min") == C.index
fm = C[first.values]; uk = fm.columns.str.endswith(".L")
P("first union day of month: months where under half of US shares have a price:", int(((fm.loc[:, ~uk].notna().mean(1)) < .5).sum()), "of", len(fm), "; same for UK shares:", int(((fm.loc[:, uk].notna().mean(1)) < .5).sum()))
# volx as the direction study computes it
Vd = {}
for f in sorted(glob.glob(R + "data_stocks/*.csv.gz"))[:120]:
    d = pd.read_csv(f, index_col=0, parse_dates=True); Vd[os.path.basename(f)[:-7]] = d.Volume if "Volume" in d else d.volume
Vw = pd.DataFrame(Vd).reindex(C.index); vx = Vw.rolling(20).mean() / Vw.rolling(250).mean()
P("(7) volx on the union calendar (first 120 shares): non-blank on %.2f%% of share-days; with min_periods (20->15, 250->200) it would be %.1f%%" % (100 * vx.notna().values.sum() / Vw.notna().values.sum(), 100 * (Vw.rolling(20, min_periods=15).mean() / Vw.rolling(250, min_periods=200).mean()).notna().values.sum() / Vw.notna().values.sum()))
# CRYPTO
K = {}
for f in sorted(glob.glob(R + "data_binance/*USDT_5m.csv.gz")):
    x = pd.read_csv(f); x.index = pd.to_datetime(x.t, unit="ms"); d = x.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna(); K[os.path.basename(f).split("_")[0]] = d
ev = []; bs = []
for k, d in K.items():
    c = d.c; ma = c.rolling(200).mean(); below = (c < ma).astype(float).rolling(126).sum().shift(1)
    u2 = (c > ma) & (c.shift(1) <= ma.shift(1)) & (below >= 120); f30 = c.shift(-30) / c - 1; mn = d.l[::-1].rolling(30, min_periods=1).min()[::-1].shift(-1) / c - 1
    ok = (np.arange(len(c)) >= 251) & f30.notna().values & (c.index >= "2021-01-01"); last = -99
    bs.append(pd.DataFrame({"f": f30[ok], "k": k}))
    for i in np.where(u2.values & ok)[0]:
        if i - last >= 10: ev.append((k, c.index[i], f30.iloc[i], mn.iloc[i])); last = i
E = pd.DataFrame(ev, columns=["sym", "t", "f", "mn"]); Bc = pd.concat(bs)
P("\n(8) CRYPTO U2 trend turn up: n", len(E), "rose 30%%+ %.1f%% fell 30%%+ %.1f%%; base %.1f%% / %.1f%% (n %d)" % (100 * (E.f >= .3).mean(), 100 * (E.f <= -.3).mean(), 100 * (Bc.f >= .3).mean(), 100 * (Bc.f <= -.3).mean(), len(Bc)))
E["m"] = E.t.dt.to_period("M"); P("  events by coin:", E.sym.value_counts().to_dict()); P("  distinct calendar months:", E.m.nunique(), "; the", int((E.f >= .3).sum()), "winners fall in months:", E[E.f >= .3].m.astype(str).value_counts().to_dict())
P("  by period: 2021-23 n %d up %.0f%%; 2024-26 n %d up %.0f%%" % ((E.t < "2024").sum(), 100 * (E[E.t < "2024"].f >= .3).mean(), (E.t >= "2024").sum(), 100 * (E[E.t >= "2024"].f >= .3).mean()))
# clusters: events within 15 days of each other across coins = one market episode
ts = np.sort(E.t.values); cl = 1 + int((np.diff(ts) > np.timedelta64(15, "D")).sum()); P("  market episodes (events more than 15 days apart):", cl)
E["cl"] = (E.sort_values("t").t.diff() > pd.Timedelta(days=15)).cumsum(); g = E.sort_values("t").assign(cl=lambda z: (z.t.diff() > pd.Timedelta(days=15)).cumsum()).groupby("cl").agg(start=("t", "min"), n=("f", "size"), win=("f", lambda z: int((z >= .3).sum())), med=("f", "median"))
P(g.to_string())
import math
n, k, p = len(E), int((E.f >= .3).sum()), (Bc.f >= .3).mean(); pv = sum(math.comb(n, j) * p**j * (1 - p)**(n - j) for j in range(k, n + 1)); P("  binomial p (treating 47 as independent, which they are not): %.3f; zero falls of 30%% when base is %.1f%%: chance %.2f" % (pv, 100 * (Bc.f <= -.3).mean(), (1 - (Bc.f <= -.3).mean())**n))
open(O + "a3_out.txt", "w").write("\n".join(out) + "\n")
