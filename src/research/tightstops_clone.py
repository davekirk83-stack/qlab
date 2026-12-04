"""Doc 327 - CLONE of eToro trader Tight-Stops on US Tech 100, from his 134 visible Nasdaq longs (Dec 2025-Nov 2026; doc 326, src/research/etoro_clone_features.py).
His fingerprint: long only, New York hours (10th-90th pct 09:30-15:06 NY), after a fall (median prior 1 h -41 bp, 24 h -120 bp; 92-94% of entries after a fall),
at the bottom of the 24 h range (median 5% of the range; 66% within 20 bp of the 24 h low), small profits taken by hand (median win +16 bp, median hold 2.3 h),
almost no stops (3%), losers held (worst open result p10 -275 bp, p5 -405 bp; two big losses -593 and -1,113 bp), new clips added lower while earlier ones are open.
RULE (fixed now, from those medians; no tuning on results):
  Data: Dukascopy US Tech 100 1-minute, 2020-Nov 2026, on a full minute grid (gaps forward-filled up to 30 min for signals; no entry on a filled bar).
  Entry: weekday, 09:30-15:30 New York; close <= prior-24h low * 1.0010 (at or within 10 bp of the 24 h low); close <= close 60 min ago * (1 - 0.0040);
         close <= close 24 h ago * (1 - 0.0100). Buy at the next minute's open. Up to 3 clips open: a further clip needs a price >= 50 bp under the last clip's
         entry and >= 30 min after it.
  Exit (each clip separately): sell at +25 bp (resting limit, filled when a minute's high trades there); otherwise at the close of the 5th trading day after entry;
         disaster stop at -600 bp (minute low; gap fills at that minute's open).
  Costs: 1.5 bp round trip + 1.9 bp for every calendar night held.
FINGERPRINT (Dec 2025-Nov 2026, the months his trades cover): clips, win %, mean, median hold, against his 134 / 85% / +25 bp / 2.3 h.
VERDICT on the years his trades do NOT cover, 2020-Nov 2025: PASS if the sum of net bp is > 0 AND the t-stat of the monthly sums >= 2.0 AND >= 4 of the 6 calendar
years are positive AND the worst calendar year is no worse than minus one average year. Else FAIL."""
import glob, numpy as np, pandas as pd
fs = sorted(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) + sorted(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz"))
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True)
d = d[d.index >= "2019-12-20"]; g = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="1min")); real = g.close.notna().values
c = g.close.ffill(limit=30); ref = g.close.ffill(); lo24 = g.low.rolling(1440, min_periods=600).min().shift(1)
ny = g.index.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute
sig = real & (ny.dayofweek < 5) & (mm >= 570) & (mm <= 930) & (c <= lo24 * 1.0010).values & (c <= ref.shift(60) * 0.9960).values & (c <= ref.shift(1440) * 0.9900).values
days = np.array(ny.date); wk = np.asarray(ny.dayofweek < 5); dnum = np.cumsum(np.r_[0, (days[1:] != days[:-1]) & wk[1:]])            # trading-day counter (weekday date changes)
O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; idx = g.index; N = len(g); days = np.array(ny.date); print("signal minutes", int(sig.sum()), flush=True)
open_clips = []; T = []                                                # open_clips: (entry_i, entry_px, exit_i)
for i in np.where(sig)[0]:
    if i + 1 >= N or not real[i + 1]: continue
    open_clips = [x for x in open_clips if x[2] > i]
    if len(open_clips) >= 3: continue
    e = O[i + 1]
    if open_clips and not (e <= open_clips[-1][1] * 0.9950 and (i + 1 - open_clips[-1][0]) >= 30): continue
    tp = e * 1.0025; st = e * 0.94; res = None
    for j in range(i + 1, min(i + 1 + 1440 * 10, N)):
        if not real[j]: continue
        if L[j] <= st: res = (min(st, O[j]), j, "stop"); break
        if H[j] >= tp and (j > i + 1 or C[j] >= tp): res = (tp, j, "tp"); break
        if dnum[j] - dnum[i + 1] >= 5 and mm[j] >= 955 and wk[j]: res = (C[j], j, "time"); break     # close of the 5th trading day after entry
    if res is None: continue
    nights = (idx[res[1]].normalize() - idx[i + 1].normalize()).days
    T.append((idx[i + 1], idx[res[1]], (res[0] / e - 1) * 1e4 - 1.5 - 1.9 * nights, (res[1] - i - 1) / 60, res[2])); open_clips.append((i + 1, e, res[1]))
T = pd.DataFrame(T, columns=["t0", "t1", "bp", "hold_h", "how"]); T.to_csv("runs/research/tightstops_clone_trades.csv", index=False)
fp = T[T.t0 >= "2025-12-01"]; oos = T[T.t0 < "2025-12-01"]
print(f"\nFINGERPRINT Dec 2025-Nov 2026: clips {len(fp)}  win {np.mean(fp.bp > 0) * 100:.0f}%  mean {fp.bp.mean():+.1f}bp  median hold {fp.hold_h.median():.1f}h  exits {fp.how.value_counts().to_dict()}   (his: 134 / 85% / +25bp / 2.3h)")
y = oos.groupby(oos.t0.dt.year).bp.agg(["size", "sum", "mean"]); m = oos.groupby(oos.t0.dt.to_period("M")).bp.sum(); allm = pd.period_range("2020-01", "2025-11", freq="M"); m = m.reindex(allm, fill_value=0.0)
t = m.mean() / m.std() * np.sqrt(len(m)); print(f"\nUNSEEN 2020-Nov 2025: clips {len(oos)}  win {np.mean(oos.bp > 0) * 100:.0f}%  mean {oos.bp.mean():+.1f}bp  sum {oos.bp.sum():+.0f}bp  monthly t {t:.2f}  exits {oos.how.value_counts().to_dict()}")
print(y.round(1).to_string()); print("worst clips:", oos.bp.nsmallest(5).round(0).tolist(), "| median hold", round(oos.hold_h.median(), 1), "h | time-exit mean", round(oos[oos.how == "time"].bp.mean(), 1))
ys = y["sum"].reindex(range(2020, 2026), fill_value=0.0); ok = (oos.bp.sum() > 0) and (t >= 2.0) and ((ys > 0).sum() >= 4) and (ys.min() >= -ys.mean())
print("\nPRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
