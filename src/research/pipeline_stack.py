"""Doc 345 - what the account would make if the demo books that made money in testing were promoted: the doc 294 stack plus the dip books now on demo,
at IG MINIMUM STAKES on the present pot. Not a new test of any rule: it adds up daily results already produced (doc 294 stack; IBS and Turnaround Tuesday
from doc 306 rules; flush-bid whole-lot form from doc 341) to answer "how far does this get towards 50p-GBP 1 a day".
SIZING: pot GBP 379.87 (runs/ig_live/book_eq.json pot.acc, 4 Dec). One minimum lot on US Tech 100 = 0.01 a point = about GBP 276 at 27,600 = 0.73x the pot.
Every sleeve is counted at 0.73x; flush-bid at up to four lots (its results are in bp of the full four-lot size, so x2.9).
APPROXIMATIONS, all stated in the doc: sleeves are summed as if they never block each other (on the live account the one-US-index rule and the 5x cap
would stop some trades; days over 5x are counted below); flush-bid P&L is booked on the exit day (understates its drawdown); IBS is the plain version."""
import sys, numpy as np, pandas as pd
POT = 379.87; K = 0.01 * 27600 / POT   # US Tech 100 about 27,600 (live fills 1-3 Dec)
S = pd.read_csv("runs/research/stack_book_daily.csv", index_col=0, parse_dates=True)
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
d = pd.read_csv("data_daily/NDX.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d.astype(float).dropna(); d = d[d.high > d.low]; c = d.close; r = c.pct_change().fillna(0)
def series(name):
    e, xf = strategies(d)[name]; s = pd.Series(0.0, index=d.index); held = pd.Series(0.0, index=d.index)
    for _, row in trades(c, e.fillna(False), xf).iterrows():
        i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1); s.iloc[i + 1:j + 1] += r.iloc[i + 1:j + 1].values - FUND; s.iloc[j] -= SPREAD; held.iloc[i + 1:j + 1] = 1
    return s, held
ibs, h_ibs = series("IBS < 0.2"); tt, h_tt = series("Turnaround Tuesday")
F = pd.read_csv("runs/research/flush_bid_lots_USATECHIDXUSD.csv", parse_dates=["t0", "t1"]); fl = (F.groupby(F.t1.dt.tz_convert(None).dt.normalize()).bp.sum() / 1e4)
X = S.copy(); X["IBS US Tech 100"] = ibs.reindex(X.index).fillna(0); X["Turnaround Tuesday"] = tt.reindex(X.index).fillna(0); X = X * K; X["Flush-bid (4 lots)"] = fl.reindex(X.index).fillna(0) * 4 * K
X = X[X.index >= "2020-01-01"]   # flush-bid data starts 2020
def show(lab, cols):
    z = X[cols].sum(axis=1); eq = (1 + z).cumprod(); cg = eq.iloc[-1] ** (252 / len(z)) - 1; dd = (eq / eq.cummax() - 1).min(); y = z.groupby(z.index.year).apply(lambda v: (1 + v).prod() - 1)
    print(f"{lab}: {cg*100:+.1f}% a year = GBP {cg*POT:.0f} a year = {cg*POT/365*100:.0f}p a day | worst drawdown {dd*100:.1f}% (GBP {dd*POT:.0f}; floor is GBP 300 = {(300/POT-1)*100:.0f}%) | worst year {y.min()*100:+.1f}% | years up {(y > 0).sum()}/{len(y)} | by year {(y*100).round(0).astype(int).tolist()}")
    return z
base = list(S.columns)
print(f"pot GBP {POT}, one US Tech 100 lot = {K:.2f}x; period 2020-Nov 2026\nper sleeve, % of pot a year at minimum stake:", (X.mean() * 252 * 100).round(1).to_dict())
show("A. doc 294 stack (NM, WVB, S3, ONF, TOM, pre-holiday)", base)
show("B. A + IBS dip book", base + ["IBS US Tech 100"])
show("C. B + Turnaround Tuesday", base + ["IBS US Tech 100", "Turnaround Tuesday"])
z = show("D. C + flush-bid", list(X.columns))
show("E. only what is LIVE-eligible today (NM alone)", ["NM US Tech 100"])
z.to_csv("runs/research/pipeline_stack_daily.csv")
