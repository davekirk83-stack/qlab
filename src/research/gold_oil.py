"""Doc 432 - gold and oil: each, and together. DK 22 Dec 12:33: "We need to find a way to trade oil and gold. The trades are probably related anyway."
Rules fixed before the run, each taken from a published source (looked online first, standing rule):
DATA  returns from the funds GLD (2004-) and USO (2006-) adjusted closes: tradeable, roll cost included (the front-future files have roll jumps and a
 negative oil print, checker 430). Signals from futures closes GOLD and WTI (levels only), 10-year yield (DGS10), CFTC legacy positions. Daily, to 21 Dec 2026.
COST  5bp a round trip per leg; no financing (funds). PERIODS 2006-12 / 2013-19 / 2020-26. Entry at the close the signal is known.
T0 HOW RELATED  weekly return correlation gold v oil, whole and by period; does last week's move in one predict next week's in the other.
T1 RATIO (BitMEX 2026, "strongly mean-reverting"; sentimentrader)  z = log(gold/oil) against its own previous 3 years. z above +2: long oil, short gold,
   equal money, until z is under +0.5 or 250 days. z below -2: the mirror. Also the spread's next 60 days by z bucket.
T2 TREND (arXiv 2511.08571 simplified; Moskowitz time-series momentum)  A: long when close is above its close 50 days ago AND the 20-day EMA is rising,
   else flat. B: long if the 252-day return is positive, short if negative. Each on gold and on oil, against buy and hold.
T3 POSITIONING (freeCodeCamp crude rule, exactly)  speculators' net long / open interest: above its 80th percentile of the past 104 weeks AND fell this
   week AND price above its 26-week average -> buy at Friday's close, sell 4 weeks later. Crude 2006-26 (their sample began 2012; 2006-11 is out of
   sample) and gold (never fitted: out of sample).
T4 DRIVER  gold when the 10-year yield is lower than 20 trading days ago: long, else flat.
LEAD = net positive in all three periods AND t across years above 2. Reported with worst fall and against buy and hold. Leads go to the checker."""
import numpy as np, pandas as pd
def px(f, col="Adj Close"):
    d = pd.read_csv(f"data_commod/{f}.csv", index_col=0, parse_dates=True)[col].dropna(); d = d[d > 0]; return d[d.index < "2026-12-22"]
G, O, gf, of = px("ETF_GLD"), px("ETF_USO"), px("GOLD", "Close"), px("WTI", "Close"); per = lambda y: "2006-12" if y <= 2012 else "2013-19" if y <= 2019 else "2020-26"
def rep(lab, r, pos=None):
    r = r.dropna(); r = r[r.index >= "2006-05-01"]; ya = r.groupby(r.index.year).sum(); t = ya.mean() / (ya.std() / len(ya) ** .5); cum = r.cumsum(); dd = (cum - cum.cummax()).min()
    pp = " ".join(f"{k} {100*v:+.1f}%/yr" for k, v in r.groupby(r.index.year.map(per)).apply(lambda x: x.sum() / x.index.year.nunique()).items())
    print(f"  {lab:44s} {100*ya.mean():+6.1f}%/yr  t {t:+5.2f}  yrs+ {(ya>0).sum()}/{len(ya)}  worst fall {100*dd:+6.1f}%  in market {100*(pos.reindex(r.index).abs()>0).mean() if pos is not None else 100:3.0f}% | {pp}")
def run(p, sig, cost=0.0005):   # sig known at close t, held over t+1
    pos = sig.reindex(p.index).ffill().fillna(0); r = pos.shift(1) * p.pct_change() - pos.diff().abs().fillna(0).shift(1) * cost / 2; return r, pos.shift(1)
print("== T0 how related (weekly)"); wg, wo = G.resample("W-FRI").last().pct_change(), O.resample("W-FRI").last().pct_change(); W = pd.concat([wg, wo], axis=1, keys=["g", "o"]).dropna()
print(f"  same-week correlation {W.g.corr(W.o):+.2f} | " + " ".join(f"{k} {x.g.corr(x.o):+.2f}" for k, x in W.groupby(W.index.year.map(per))) + f" | gold last week -> oil this week {W.g.shift(1).corr(W.o):+.3f}; oil last week -> gold this week {W.o.shift(1).corr(W.g):+.3f}")
for a, b, nm in (("g", "o", "oil the week after gold rose / fell"), ("o", "g", "gold the week after oil rose / fell")):
    up = W[b][W[a].shift(1) > 0]; dn = W[b][W[a].shift(1) < 0]; print(f"  {nm}: {100*up.mean():+.2f}% / {100*dn.mean():+.2f}% (n {len(up)}/{len(dn)})")
print("== T1 ratio"); ratio = np.log(gf / of).dropna(); z = (ratio - ratio.rolling(756).mean().shift(1)) / ratio.rolling(756).std().shift(1); z = z.reindex(G.index.intersection(O.index)).dropna()
sp = (O.pct_change() - G.pct_change()).reindex(z.index); f60 = sp.rolling(60).sum().shift(-60)
print(f"  ratio now {np.exp(ratio.iloc[-1]):.1f} barrels an ounce, z {z.iloc[-1]:+.2f}; 2006-26 range {np.exp(ratio[ratio.index>='2006'].min()):.0f}-{np.exp(ratio[ratio.index>='2006'].max()):.0f}")
for lo, hi in ((-9, -2), (-2, -1), (-1, 1), (1, 2), (2, 9)):
    x = f60[(z > lo) & (z <= hi)].dropna(); ya = x.groupby(x.index.year).mean(); print(f"  z {lo:+d}..{hi:+d}: oil minus gold next 60 days {100*x.mean():+6.2f}%  days {len(x):4d}  years {len(ya)}  t {ya.mean()/(ya.std()/len(ya)**.5) if len(ya)>2 else float('nan'):+.2f}  yrs+ {(ya>0).sum()}/{len(ya)}")
pos = pd.Series(0.0, index=z.index); st = 0; k = 0; tr = []
for i, (d, v) in enumerate(z.items()):
    if st == 0 and abs(v) > 2: st = np.sign(v); k = 0; e = i
    elif st != 0:
        k += 1
        if st * v < 0.5 or k >= 250: tr.append((z.index[e].date(), d.date(), int(st), round(100 * st * sp.iloc[e + 1:i + 1].sum(), 1))); st = 0
    pos.iloc[i] = st
r = pos.shift(1) * sp - pos.diff().abs().fillna(0).shift(1) * 0.0005; rep("ratio spread (long oil short gold at z>2, mirror)", r, pos.shift(1)); print("  trades (entry, exit, side +1 = long oil/short gold, % on one leg's money):", tr)
print("== T2 trend")
for nm, p in (("gold", G), ("oil", O)):
    rep(f"{nm} buy and hold", p.pct_change()); a = ((p > p.shift(50)) & (p.ewm(span=20).mean().diff() > 0)).astype(float); ra, pa = run(p, a); rep(f"{nm} trend A (50-day up and 20-EMA rising)", ra, pa)
    b = np.sign(p / p.shift(252) - 1).fillna(0); rb, pb = run(p, b); rep(f"{nm} trend B (12-month, long or short)", rb, pb)
print("== T3 positioning"); C = pd.read_csv("data_cot/cot_legacy.csv", parse_dates=["report_date_as_yyyy_mm_dd"])
for nm, code, p in (("crude", "067651", O), ("gold", "088691", G)):
    c = C[C.cftc_contract_market_code.astype(str) == code].set_index("report_date_as_yyyy_mm_dd").sort_index(); net = ((c.noncomm_positions_long_all - c.noncomm_positions_short_all) / c.open_interest_all).dropna(); net = net[~net.index.duplicated()]
    wk = p.resample("W-FRI").last().dropna(); nt = net.copy(); nt.index = nt.index + pd.offsets.Week(weekday=4); nt = nt[~nt.index.duplicated()].reindex(wk.index, method="ffill", limit=1)
    rank = nt.rolling(104).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True); sig = (rank > 0.8) & (nt.diff() < 0) & (wk > wk.rolling(26).mean()); f4 = wk.shift(-4) / wk - 1 - 0.0005; T = []; nxt = None
    for d in sig.index[sig.fillna(False)]:
        if nxt is not None and d < nxt: continue
        if not np.isnan(f4[d]): T.append((d, f4[d])); nxt = d + pd.Timedelta(weeks=4)
    T = pd.Series(dict(T)); T = T[T.index >= "2006-05-01"]; allw = f4[f4.index >= "2008-06-01"].dropna()
    for lab, x in (("all", T), ("2006-11" if nm == "crude" else "2006-12", T[T.index.year <= (2011 if nm == "crude" else 2012)]), ("later", T[T.index.year > (2011 if nm == "crude" else 2012)])):
        print(f"  {nm} {lab:8s} trades {len(x):3d}  avg {100*x.mean() if len(x) else float('nan'):+5.2f}%  win {100*(x>0).mean() if len(x) else float('nan'):3.0f}%  (any 4 weeks {100*allw.mean():+.2f}%)")
print("== T4 driver"); y = pd.read_csv("data_macro/DGS10.csv", index_col=0, parse_dates=True).iloc[:, 0]; y = pd.to_numeric(y, errors="coerce").dropna().reindex(G.index, method="ffill")
s = (y < y.shift(20)).astype(float); r4, p4 = run(G, s); rep("gold when the 10-year yield is falling", r4, p4); r5, p5 = run(G, 1 - s); rep("gold when the 10-year yield is rising", r5, p5)
