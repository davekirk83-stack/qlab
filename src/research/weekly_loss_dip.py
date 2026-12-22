"""Doc 425 - "weekly support lost" as a dip entry on stock indices. Rules fixed before the run.
WHY  checker 424: after an index closes the week below its weekly swing support it bounces (21 of 27 years) - the opposite of "sell the breakdown".
DATA/COST as doc 414: 16 indices daily 2000-Dec 2026; 3bp round trip + 7%/yr financing per night; fills at the close (livermore_market_rule helpers).
SIGNAL  LOSS week exactly as level_method_weekly.events (weekly close below the nearest weekly swing low of the last 104 weeks, swing confirmed 3 weeks).
BOOKS (exit as live RSI4: RSI(4) > 55 or 10 trading days; no stop):
 WSL0   buy at the close of the last trading day of the LOSS week (the weekly close itself).
 WSL1   buy at the close of the next trading day (one day late).
 RSI4   live rule (close above 200-day, RSI(4) < 25), split: entry within 5 trading days after a LOSS week close v the rest.
 RSI4_ANY same without the 200-day, same split.
MEASURES trades, net per trade, win %, by period (2000-09 / 2010-17 / 2018-26), S&P 500 + Nasdaq 100 alone, t across years of the yearly mean trade,
 years positive, worst single trade, worst fall of the pooled monthly curve; how many WSL1 trades start on days RSI4_ANY is not already holding (new trades).
A LEAD = WSL1 net per trade positive in all three periods pooled AND on S&P+Nasdaq, t across years above 2. SIZE-UP LEAD = RSI4 trades after a LOSS week
 beat the rest with t above 2 across years. A lead goes to the checker, then (if it stands) the demo daily books. Live book and config are DK's decision."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L, level_method_weekly as W
f = lambda s: s.fillna(False).values; rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); ok = ma.notna()
    X = W.events(d[["open", "high", "low", "close"]], "W-FRI"); wk = X.index[X.LOSS.values]
    idx = c.index; pos0 = np.unique([idx.searchsorted(t, side="right") - 1 for t in wk]); pos0 = pos0[(pos0 >= 0) & (pos0 < len(idx) - 1)]
    s0 = np.zeros(len(idx), bool); s0[pos0] = True; s1 = np.zeros(len(idx), bool); s1[pos0 + 1] = True
    recent = pd.Series(s0, index=idx).rolling(5).max().fillna(0).astype(bool).values  # LOSS week closed today or in the previous 4 trading days
    any_pos = L.hold(f(ok & (r4 < 25)), f(r4 > 55), 10)
    P = {"WSL0": L.hold(s0 & f(ok), f(r4 > 55), 10), "WSL1": L.hold(s1 & f(ok), f(r4 > 55), 10), "RSI4": L.hold(f(ok & (c > ma) & (r4 < 25)), f(r4 > 55), 10), "RSI4_ANY": any_pos}
    held_prev = np.r_[False, np.asarray(any_pos, bool)[:-1]]
    for b, p in P.items():
        for t in L.trades(d, p, [recent, held_prev, (c < ma).values]): rows.append(dict(book=b, mkt=m, t=t[0], r=t[1], nights=t[2], after_loss=bool(t[3]), any_held=bool(t[4]), below=bool(t[5])))
T = pd.DataFrame(rows); T["per"] = T.t.map(L.per); T["yr"] = T.t.dt.year
def line(x, lab):
    if len(x) < 5: return print(f"{lab:34s} n {len(x)}")
    ya = x.groupby("yr").r.mean(); t = ya.mean() / (ya.std() / len(ya) ** .5); nm = max(x.mkt.nunique(), 1); eq = x.groupby(x.t.dt.to_period("M")).r.sum() / nm; cum = eq.cumsum()
    pp = " ".join(f"{k[:7]} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items())
    print(f"{lab:34s} n {len(x):5d} net/trade {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}% t(yrs) {t:+5.2f} yrs+ {(ya>0).sum()}/{len(ya)} nights {x.nights.mean():.1f} worst trade {100*x.r.min():+.1f}% worst fall {100*(cum-cum.cummax()).min():+.1f}% | {pp}")
US = ["SPX", "NDX"]
for b in ("WSL0", "WSL1"):
    x = T[T.book == b]; line(x, b + " all 16"); line(x[x.mkt.isin(US)], b + " S&P+Nasdaq"); line(x[x.below], b + " below 200-day"); line(x[~x.below], b + " above 200-day"); line(x[~x.any_held], b + " new (RSI4_ANY not holding)")
for b in ("RSI4", "RSI4_ANY"):
    x = T[T.book == b]; line(x[x.after_loss], b + " after LOSS week"); line(x[~x.after_loss], b + " rest"); line(x[x.after_loss & x.mkt.isin(US)], b + " after LOSS S&P+Nq"); line(x[~x.after_loss & x.mkt.isin(US)], b + " rest S&P+Nq")
    a = x[x.after_loss].groupby("yr").r.mean(); o = x[~x.after_loss].groupby("yr").r.mean(); dlt = (a - o).dropna(); print(f"   {b} after-LOSS minus rest, by year: {1e4*dlt.mean():+.1f}bp t {dlt.mean()/(dlt.std()/len(dlt)**.5):+.2f} yrs+ {(dlt>0).sum()}/{len(dlt)}")
T.to_csv("runs/research/weekly_loss_dip_trades.csv.gz", index=False)
