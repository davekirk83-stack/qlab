"""Doc 330 - three fully specified TradingView strategies, coded exactly as their authors publish them (DK 4 Dec 11:30 "Consider using information from the best
Trading View strategies"). Sources: data_tv/strategies_2026-12-04.csv (311 public strategy scripts; editors' picks + most liked).
A. TASC 2026.03 "One Percent A Week" (PineCodersTASC, editors' pick, from the March 2026 Technical Analysis of Stocks & Commodities article "Trading Snapbacks In A
   Leveraged ETF"), written for TQQQ (3x Nasdaq-100): note the week's first open; resting buy 1% under it; once filled, from the start of the NEXT day a resting sell at
   +1% from the fill (an open above it fills at the open); if the position is ever 0.5% under water, a resting sell at the entry price (breakeven); otherwise sold at
   Friday's close. One trade a week, long only. TESTED on QQQ 1-minute (regular hours, 2016-Nov 2026) with every threshold divided by 3 (TQQQ moves 3x QQQ), which is
   how it would be traded on IG (US Tech 100 at 3x). Results in bp of QQQ; x3 = the TQQQ-equivalent. Cost 1.5 bp + 1.9 bp per night held (per unit of notional).
B. "ICT 10AM First FVG Daily Strategy" (mehmettopbas_, MNQ 1-minute): the first three-candle fair value gap whose middle candle starts at or after 10:00 New York;
   long: resting buy at the gap's upper edge (third candle's low), stop under the middle candle's low, target = the highest high since 10:00 before the entry bar;
   short mirrored; one setup a day; pending order cancelled at 16:00, open position closed 15:55. Dukascopy US Tech 100 1-minute 2020-Nov 2026. Cost 1.5 bp.
C. "Momentum Sequence Strategy [Herman]" (NQ 1-minute, defaults): a bearish candle, then 5 bullish candles each closing higher with lows above the first candle's low;
   buy at the next open; stop = that first candle's low; target = 1.5 x (signal close - stop) above the signal close; long only; one position at a time. Same data. Cost 1.5 bp.
Conservative fills: stop before target inside one bar; no target on the entry bar.
PASS (fixed now), each strategy separately: mean net per trade > 0 AND t of monthly sums >= 2.0 AND positive in >= 70% of calendar years AND worst year no worse than
minus one average year. Else FAIL."""
import glob, numpy as np, pandas as pd
def verdict(T, name, y0):
    T = pd.DataFrame(T, columns=["t", "bp"]); T["t"] = pd.to_datetime(T.t, utc=True); y = T.groupby(T.t.dt.year).bp.agg(["size", "sum", "mean"])
    m = T.groupby(T.t.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range(f"{y0}-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0); t = m.mean() / m.std() * np.sqrt(len(m))
    ok = (T.bp.mean() > 0) and (t >= 2.0) and ((y["sum"] > 0).mean() >= 0.70) and (y["sum"].min() >= -y["sum"].mean())
    print(f"\n=== {name}: trades {len(T)}  win {np.mean(T.bp > 0) * 100:.0f}%  mean {T.bp.mean():+.2f}bp  sum {T.bp.sum():+.0f}bp  monthly t {t:.2f}  years+ {(y['sum'] > 0).sum()}/{len(y)}")
    print("   by year (n, sum bp):", {int(k): (int(v['size']), round(v['sum'])) for k, v in y.iterrows()}); print("   PRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL"); return T
# ---------------------------------------------------------------- A: QQQ weekly
q = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in sorted(glob.glob("data_alpaca/flow/QQQ_20*.csv.gz"))]).drop_duplicates("ts").set_index("ts").sort_index()
q.index = pd.to_datetime(q.index, utc=True).tz_convert("America/New_York"); mm = q.index.hour * 60 + q.index.minute; q = q[(mm >= 570) & (mm < 960)]; q["day"] = q.index.date; q["wk"] = q.index.strftime("%G-%V")
TA = []
for wk, g in q.groupby("wk", sort=True):
    O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; D = g.day.values; n = len(g)
    if n < 390 * 3: continue
    lim = O[0] * (1 - 0.01 / 3); e = None; be = False; res = None
    for i in range(1, n):
        newday = D[i] != D[i - 1]
        if e is None:
            if L[i] <= lim: e = min(lim, O[i]) if newday else lim; d0 = D[i]; be = L[i] <= e * (1 - 0.005 / 3)
            continue
        tp = e * (1 + 0.01 / 3)
        if D[i] != d0 and newday and O[i] >= tp and not be: res = O[i]; break
        if be and H[i] >= e: res = max(e, O[i]) if newday and O[i] >= e else e; break
        if D[i] != d0 and H[i] >= tp: res = tp; break
        if L[i] <= e * (1 - 0.005 / 3): be = True
    if e is None: continue
    if res is None: res = C[-1]; i = n - 1
    nights = (pd.Timestamp(D[i]) - pd.Timestamp(d0)).days; TA.append((g.index[0], (res / e - 1) * 1e4 - 1.5 - 1.9 * nights))
A = verdict(TA, "A. TASC One Percent A Week (QQQ, thresholds/3; x3 for the TQQQ-equivalent)", 2016)
print(f"   weeks in the data {q.wk.nunique()}, weeks traded {len(A)}; TQQQ-equivalent mean per trade {A.bp.mean() * 3 / 100:+.3f}%, per year about {A.bp.sum() * 3 / 100 / 10.9:+.1f}% of the notional at 3x")
# ---------------------------------------------------------------- B and C: NQ 1-minute
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")))]).drop_duplicates("ts").set_index("ts").sort_index()
d.index = pd.to_datetime(d.index, utc=True); d = d[d.index >= "2020-01-01"]; ny = d.index.tz_convert("America/New_York"); d["mm"] = ny.hour * 60 + ny.minute; d["day"] = ny.date; d["wd"] = ny.dayofweek
TB = []
for day, g in d[(d.mm >= 599) & (d.mm < 960) & (d.wd < 5)].groupby("day", sort=True):
    if len(g) < 330: continue
    O, H, L, C, M = g.open.values, g.high.values, g.low.values, g.close.values, g.mm.values; n = len(g); setup = None
    for k in range(1, n - 1):
        if M[k] < 600 or M[k + 1] != M[k] + 1 or M[k - 1] != M[k] - 1: continue
        if H[k - 1] < L[k + 1]: setup = (1, L[k + 1], L[k], k + 1); break
        if L[k - 1] > H[k + 1]: setup = (-1, H[k + 1], H[k], k + 1); break
    if not setup: continue
    s, lim, stop, c3 = setup; i10 = int(np.argmax(M >= 600)); e = None; res = None
    for j in range(c3 + 1, n):
        if e is None:
            if (s == 1 and L[j] <= lim) or (s == -1 and H[j] >= lim):
                e = (min(lim, O[j]) if s == 1 else max(lim, O[j])); tp = H[i10:j].max() if s == 1 else L[i10:j].min()
                if (s == 1 and (tp <= e or stop >= e)) or (s == -1 and (tp >= e or stop <= e)): e = None; break          # no valid bracket
                if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop): res = stop; break
            continue
        if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop): res = min(stop, O[j]) if s == 1 else max(stop, O[j]); break
        if (s == 1 and H[j] >= tp) or (s == -1 and L[j] <= tp): res = tp; break
        if M[j] >= 955: res = C[j]; break
    if e is None: continue
    if res is None: res = C[-1]
    TB.append((g.index[0], s * (res / e - 1) * 1e4 - 1.5))
verdict(TB, "B. ICT 10AM First FVG (US Tech 100 1-minute)", 2020)
O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; ts = d.index.values.astype("datetime64[m]").astype(np.int64); N = len(d); TC = []; i = 6
bull = C > O; bear = C < O
while i < N - 2:
    k = i - 5                                                               # main candle k, followers k+1..i
    if bear[k] and ts[i] - ts[k] == 5 and bull[k + 1:i + 1].all() and (L[k + 1:i + 1] > L[k]).all() and (np.diff(C[k + 1:i + 1]) > 0).all() and ts[i + 1] - ts[i] <= 2:
        e = O[i + 1]; stop = L[k]; tp = C[i] + 1.5 * (C[i] - stop); res = None; j = i + 1
        if stop < e:
            while j < N:
                if L[j] <= stop: res = min(stop, O[j]) if j > i + 1 else stop; break
                if H[j] >= tp and j > i + 1: res = max(tp, O[j]) if O[j] >= tp else tp; break
                j += 1
            if res is not None: TC.append((d.index[i + 1], (res / e - 1) * 1e4 - 1.5)); i = j + 1; continue
    i += 1
verdict(TC, "C. Momentum Sequence [Herman] (US Tech 100 1-minute, long only, defaults)", 2020)
