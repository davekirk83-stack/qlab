"""Doc 415 - commodities programme (doc 396 item 3): do calendar-month seasonals pay out of sample?  Rules fixed before the run.
LOOKED ONLINE FIRST: "Seasonal Trading in Commodity Futures" (arXiv 2609.12227, 15 futures, rolling 120-month windows, out of sample 2016-24, 8.6bp cost):
best version +29.7% v +14.3% for just holding, not statistically significant, short side loses - the authors call it inconclusive. Glasgow study
(natural gas long February / short June; crude short July / long December, 1995-2020): positive in total, fading for gas, not tested out of sample.
So the published expectation is weak. This is our own walk-forward on prices that have no futures-roll jumps in them.
DATA: exchange-traded commodity funds in data_commod/ETF_*.csv (WOOD left out), monthly returns from adjusted closes.
RULE (walk-forward, nothing fitted on the years it is scored on): at the start of each calendar month, look only at EARLIER years of that fund. Needs
at least 8 earlier years. If that calendar month's past returns average above zero with t above 1.5 -> hold the fund for the month; below zero with
t below -1.5 -> short it for the month; otherwise stand aside. Cost 10bp a round trip.
SCORE: average net return of the months traded (long and short separately), against the fund's average month; t across years; years positive;
by fund; plus the two published trades (natural gas long Feb / short Jun; crude short Jul / long Dec) on UNG and USO as a rebuild.
PASS: net per traded month positive with t across years above 2.5, positive in two-thirds of years, and positive in 2019-26 on its own.
A pass goes to the checker and then a paper ledger (monthly holds suit the share account, not IG's overnight financing)."""
import glob, numpy as np, pandas as pd
rows = []; M = {}
for f in sorted(glob.glob("data_commod/ETF_*.csv")):
    n = f.split("/")[-1][4:-4]
    if n == "WOOD": continue
    d = pd.read_csv(f, index_col=0, parse_dates=True); c = pd.to_numeric(d["Adj Close"] if "Adj Close" in d else d["Close"], errors="coerce").dropna()
    m = c.resample("ME").last().pct_change().dropna(); M[n] = m
    for t, r in m.items():
        past = m[(m.index.month == t.month) & (m.index.year < t.year)]
        if len(past) < 8: continue
        ts = past.mean() / (past.std() / len(past) ** .5)
        side = 1 if ts > 1.5 else -1 if ts < -1.5 else 0
        rows.append(dict(fund=n, t=t, r=r, side=side, net=side * r - 0.001 if side else np.nan))
T = pd.DataFrame(rows); out = [f"funds {sorted(M)} | months scored {len(T)}, traded {int((T.side != 0).sum())} (long {int((T.side == 1).sum())}, short {int((T.side == -1).sum())}), all-month average {100*T.r.mean():+.2f}%"]
def line(x, lab):
    if len(x) < 5: return f"{lab}: {len(x)} months - too few"
    yr = x.groupby(x.t.dt.year).net.mean(); tt = yr.mean() / (yr.std() / len(yr) ** .5) if len(yr) > 2 else np.nan; rec = x[x.t.dt.year >= 2019].net
    return f"{lab}: {len(x)} months, net {100*x.net.mean():+.2f}% a month, win {100*(x.net>0).mean():.0f}%, t(years) {tt:+.1f}, years positive {(yr>0).sum()}/{len(yr)}, 2019-26 {100*rec.mean():+.2f}% ({len(rec)})"
X = T[T.side != 0]
out += [line(X, "ALL seasonal trades"), line(X[X.side == 1], "long months"), line(X[X.side == -1], "short months")]
for n, g in X.groupby("fund"): out.append(line(g, f"  {n}"))
out.append("Signal months by fund (calendar month: side, count): " + "; ".join(f"{n} " + ",".join(f"{m}{'L' if s==1 else 'S'}x{k}" for (m, s), k in g.groupby([g.t.dt.month, g.side]).size().items()) for n, g in X.groupby("fund")))
def pub(n, lm, sm, lab):
    if n not in M: return f"{lab}: no data"
    m = M[n]; a = m[m.index.month == lm]; b = -m[m.index.month == sm]; z = pd.concat([a, b]) - 0.001; yr = z.groupby(z.index.year).sum()
    return f"{lab}: {len(z)} months, net {100*z.mean():+.2f}% a month, years positive {(yr>0).sum()}/{len(yr)}, 2019-26 {100*z[z.index.year>=2019].mean():+.2f}%"
out += [pub("UNG", 2, 6, "Published: natural gas long Feb / short Jun (UNG)"), pub("USO", 12, 7, "Published: crude long Dec / short Jul (USO)")]
print("\n".join(out)); open("runs/research/commod_seasonal.txt", "w").write("\n".join(out)); T.to_csv("runs/research/commod_seasonal.csv", index=False)
