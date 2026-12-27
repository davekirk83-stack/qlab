"""Doc 485 parts 2 and 3. RULES FIXED BEFORE THE RUN. First look; independent check before any book.
PART 2 BOND MONTH END (doc 364's registered next step, never run). data_daily/TNOTE.csv (10-year T-note future), all months, cost 1.5bp a trade (doc 364).
 B1: long from the close 3 trading days before month end to the last close (last 3 sessions). Train 2000-12, test 2013-26, halves 2013-19 / 2020-26. Net t printed.
     Rank of the block among all 3-session blocks by end position. WARNING fixed now: the 3-day shape was FOUND by checker 364 on this same data, so the test
     period is not unseen for B1. A pass here only earns a forward paper ledger.
 B2 stock-bond reversal: S = S&P 500 month-to-date return minus T-note month-to-date return, measured at the close 6 trading days before month end.
     S > 0 (stocks ahead, funds must buy bonds) -> long T-note for the last 5 sessions; S < 0 -> short. Same periods.
 PASS: net > 0 in train, test and both test halves, test net t >= 2.
PART 3 BTC CALENDAR at Revolut X cost (0.18% round trip, taker both ways; 0.09% shown as the maker-one-way case). Binance BTCUSDT daily (UTC days), from Aug 2017.
 C1 day of week: each UTC day held open to close. C2 weekend: Friday close to Sunday close. C3 turn of month: last calendar day close to 3rd day close;
 C4 last 3 days of month. Direction fixed from TRAIN (Aug 2017 - 2021), judged on TEST 2022 - Dec 2026 and halves 2022-23 / 2024-26.
 PASS: train |t| >= 2, test net > 0 at 0.18% in train direction in both halves, test t >= 2. 10 looks, so one lucky pass is likely at t 2 - neighbours must agree."""
import pandas as pd, numpy as np
def st(x, c=0.0): x = x.dropna() - c; return f"n{len(x):4d} {x.mean() * 1e4:+7.1f}bp t {x.mean() / x.std() * len(x) ** .5:+.2f}" if len(x) > 8 else f"n{len(x)}"
t = pd.read_csv("data_daily/TNOTE.csv", index_col=0); t.index = pd.to_datetime(t.index, utc=True).tz_localize(None).normalize(); tn = t.close[~t.index.duplicated(keep="last")]
s = pd.read_csv("data_daily/SPX.csv", index_col=0); s.index = pd.to_datetime(s.index, utc=True).tz_localize(None).normalize(); sp = s.close[~s.index.duplicated(keep="last")].reindex(tn.index).ffill()
ym = tn.index.to_period("M"); pos = pd.Series(tn.groupby(ym).cumcount(ascending=False).values, index=tn.index)   # 0 = last session of month
lr = np.log(tn).diff(); full = ym.value_counts(); okm = full[full >= 15].index
print("PART 2 bond month end (net of 1.5bp)")
blk = {}
for k in range(0, 18):   # block ending at position k (k=0: last 3 sessions)
    e = tn[(pos == k) & ym.isin(okm)]; b = tn.shift(3)[e.index]; blk[k] = np.log(e / b)
B1 = blk[0]; C = 0.00015
for nm, a, b in (("TRAIN 2000-12", "2000", "2012"), ("TEST 2013-26", "2013", "2026-11"), ("  2013-19", "2013", "2019"), ("  2020-26", "2020", "2026-11"), ("  last 3y", "2024", "2026-11")):
    rk = sorted(blk, key=lambda k: -blk[k][a:b].mean()).index(0) + 1; print(f" B1 last 3 sessions {nm:14s} {st(B1[a:b], C)}  hit {(B1[a:b] > 0).mean():.0%}  rank {rk} of 18 blocks")
mstart = tn.groupby(ym).transform("first"); sstart = sp.groupby(ym).transform("first"); S = (np.log(sp / sstart) - np.log(tn / mstart))[(pos == 5) & ym.isin(okm)]
e = tn[(pos == 0) & ym.isin(okm)]; r5 = pd.Series(np.log(e.values / tn.shift(5)[e.index].values), index=e.index.to_period("M")); Sg = pd.Series(np.sign(S.values), index=S.index.to_period("M")); B2 = (Sg * r5).dropna(); B2.index = B2.index.to_timestamp()
for nm, a, b in (("TRAIN 2000-12", "2000", "2012"), ("TEST 2013-26", "2013", "2026-11"), ("  2013-19", "2013", "2019"), ("  2020-26", "2020", "2026-11")):
    x = B2[a:b]; print(f" B2 stock-bond reversal {nm:14s} {st(x, C)}  | long-only-last-5 for comparison {st(r5.to_timestamp()[a:b], C)}")
print("PART 3 BTC calendar (gross bp; then test net at 18bp and 9bp in the train direction)")
b = pd.read_csv("data_binance/daily/BTCUSDT_1d.csv.gz", parse_dates=["t"]).set_index("t"); oc = np.log(b.close / b.open); lc = np.log(b.close)
def judge(nm, x):
    tr, te, h1, h2 = x[:"2021"], x["2022":], x["2022":"2023"], x["2024":]; sg = np.sign(tr.mean()); tt = tr.mean() / tr.std() * len(tr) ** .5
    ok = abs(tt) >= 2 and all((sg * y).mean() > 0.0018 for y in (h1, h2)) and (sg * te - 0.0018).mean() / te.std() * len(te) ** .5 >= 2
    print(f" {nm:22s} train {st(tr)} | test {st(te)} | 22-23 {st(h1)} | 24-26 {st(h2)} | test net {'long' if sg > 0 else 'short'}: 18bp {((sg * te).mean() - 0.0018) * 1e4:+.1f}, 9bp {((sg * te).mean() - 0.0009) * 1e4:+.1f} {'PASS' if ok else ''}")
for d, nm in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]): judge("C1 " + nm, oc[oc.index.dayofweek == d])
fri = lc[lc.index.dayofweek == 4]; sun = lc[lc.index.dayofweek == 6]; judge("C2 Fri close-Sun close", pd.Series(sun.reindex(fri.index + pd.Timedelta(days=2)).values - fri.values, index=fri.index).dropna())
last = lc[lc.index.is_month_end]; d3 = lc.reindex(last.index + pd.Timedelta(days=3)); judge("C3 turn of month", pd.Series(d3.values - last.values, index=last.index).dropna())
judge("C4 last 3 days", pd.Series(last.values - lc.reindex(last.index - pd.Timedelta(days=3)).values, index=last.index).dropna())
print(" all days for scale:", st(oc[:"2021"]), "|", st(oc["2022":]))
