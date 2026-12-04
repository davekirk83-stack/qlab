"""Doc 330 - TASC "One Percent A Week" re-run on CLEAN QQQ minute bars (data_alpaca/QQQ_1m.csv.gz), after the independent checker found that the highs and lows in
data_alpaca/flow/QQQ_*.csv.gz contain prints that never traded (145 of 535 entries and 86 breakeven exits in the first run filled at such prices).
Same rule and marks as src/research/tv_strategies.py part A. Half days cut at 13:00 New York. Writes runs/research/tv_one_percent_clean_trades.csv (t0, t1, bp) for
the standing event / month check (src/research/event_check_trades.py)."""
import numpy as np, pandas as pd
q = pd.read_csv("data_alpaca/QQQ_1m.csv.gz"); tc = [c for c in q.columns if c.lower() in ("ts", "timestamp", "time", "t")][0]
q[tc] = pd.to_datetime(q[tc], utc=True); q = q.drop_duplicates(tc).set_index(tc).sort_index(); q.index = q.index.tz_convert("America/New_York"); q = q[q.index >= "2016-01-01"]
mm = q.index.hour * 60 + q.index.minute; q = q[(mm >= 570) & (mm < 960)]; q["day"] = q.index.date
n_ = q.groupby("day").size(); half = set(n_[n_ < 300].index); mm = q.index.hour * 60 + q.index.minute; q = q[~(q.day.isin(half) & (mm >= 780))]; q["wk"] = q.index.strftime("%G-%V")
T = []
for wk, g in q.groupby("wk", sort=True):
    O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; D = g.day.values; n = len(g)
    if n < 390 * 3: continue
    lim = O[0] * (1 - 0.01 / 3); e = None; be = False; res = None
    for i in range(1, n):
        newday = D[i] != D[i - 1]
        if e is None:
            if L[i] <= lim: e = min(lim, O[i]) if newday else lim; d0 = D[i]; i0 = i; be = L[i] <= e * (1 - 0.005 / 3)
            continue
        tp = e * (1 + 0.01 / 3)
        if D[i] != d0 and newday and O[i] >= tp and not be: res = O[i]; break
        if be and H[i] >= e: res = max(e, O[i]) if newday and O[i] >= e else e; break
        if D[i] != d0 and H[i] >= tp: res = tp; break
        if L[i] <= e * (1 - 0.005 / 3): be = True
    if e is None: continue
    if res is None: res = C[-1]; i = n - 1
    nights = (pd.Timestamp(D[i]) - pd.Timestamp(d0)).days; T.append((g.index[i0], g.index[i], (res / e - 1) * 1e4 - 1.5 - 1.9 * nights))
T = pd.DataFrame(T, columns=["t0", "t1", "bp"]); T.to_csv("runs/research/tv_one_percent_clean_trades.csv", index=False)
y = T.groupby(T.t0.dt.year).bp.sum(); m = T.groupby(T.t0.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range("2016-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0); t = m.mean() / m.std() * np.sqrt(len(m))
ok = (T.bp.mean() > 0) and (t >= 2.0) and ((y > 0).mean() >= 0.70) and (y.min() >= -y.mean())
print(f"CLEAN: trades {len(T)} win {np.mean(T.bp > 0) * 100:.0f}% mean {T.bp.mean():+.2f}bp sum {T.bp.sum():+.0f} monthly t {t:.2f} years+ {(y > 0).sum()}/{len(y)} | by year {y.round(0).astype(int).to_dict()} | worst year {y.min():.0f} vs average year {y.mean():.0f} -> {'PASS' if ok else 'FAIL'}")
