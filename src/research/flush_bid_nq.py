"""Doc 329 - FLUSH-BID book on US Tech 100, built from how the Hyperliquid bid-builders start and run positions (docs 322, 325), translated into units of the
market's own normal daily range so nothing is fitted to Nasdaq results. Dukascopy 1-minute, 2020-Nov 2026 (the whole period is unseen for this rule).
Their medians: longs start after a 24 h fall of ~0.56 of that day's range or more (best after the biggest falls), in the bottom seventh of the 24 h range; position built
with resting bids within ~2 h down to ~0.2 range below the first fill; first exit ~+0.25 range, exits spread over ~0.35 range; held ~1-2 days; losers carried.
RULE (fixed now). R = median of the 24 h high-low range (%), sampled daily at 21:00 UTC, over the prior 20 samples (a normal day's range).
  Flush: 24 h change <= -1.0 R AND price in the bottom seventh of the 24 h range (close <= low24 + (high24 - low24)/7). Not between 21:00 and 23:59 UTC (reopen hours).
  Build (long): 25% at the next minute's open; resting bids of 25% each at 0.10 R, 0.20 R, 0.30 R below that first fill, valid 2 hours (a gap through a bid fills at the open).
  Exit: resting sells of one third of the built position each at +0.25 R, +0.45 R, +0.65 R above the average entry (no sells in a minute in which a bid filled);
        everything left is sold at 15:55 New York on the 2nd trading day after entry; disaster stop: minute low <= average entry - 1.5 R -> all out there.
  One position at a time. Costs: 2 bp round trip on what is traded + 1.9 bp per night on what is held.
Results in bp of FULL size (four clips = 1.0). PASS (fixed now): mean per position > 0 AND t of monthly sums >= 2.0 AND >= 5 of the 7 calendar years positive AND
the worst year no worse than minus one average year. Else FAIL. Shown for comparison: the same entries all-in at the first fill and all-out at the time exit."""
import glob, numpy as np, pandas as pd
fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")))
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True)
d = d[d.index >= "2019-11-15"]; g = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="1min")); real = g.close.notna().values
ref = g.close.ffill(); hi24 = g.high.rolling(1440, min_periods=600).max().shift(1); lo24 = g.low.rolling(1440, min_periods=600).min().shift(1); rng = (hi24 / lo24 - 1)
samp = rng[(g.index.hour == 21) & (g.index.minute == 0)].dropna(); R = samp.rolling(20, min_periods=15).median().shift(1).reindex(g.index, method="ffill").values
ny = g.index.tz_convert("America/New_York"); mm = np.asarray(ny.hour * 60 + ny.minute); days = np.array(ny.date); wk = np.asarray(ny.dayofweek < 5); dnum = np.cumsum(np.r_[0, (days[1:] != days[:-1]) & wk[1:]])
c = g.close.values; chg24 = c / ref.shift(1440).values - 1
sig = real & np.isfinite(R) & (chg24 <= -R) & (c <= (lo24 + (hi24 - lo24) / 7).values) & ~np.isin(g.index.hour, (21, 22, 23)) & wk
O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; idx = g.index; N = len(g); print("flush minutes", int(sig.sum()), flush=True)
T = []; busy = -1
for i in np.where(sig)[0]:
    if i <= busy or i + 1 >= N or not real[i + 1]: continue
    r = R[i]; e0 = O[i + 1]; q = 0.25; cost = q * e0; bids = [e0 * (1 - k * r) for k in (0.10, 0.20, 0.30)]; sold = 0.0; proceeds = 0.0; fees = 0.0; exl = [0.25, 0.45, 0.65]; built = q; nights_notional = 0.0; res = None; base_exit = None
    for j in range(i + 1, min(i + 1 + 1440 * 6, N)):
        if not real[j]: continue
        filled = False
        if j - (i + 1) <= 120:
            for b in list(bids):
                if L[j] <= b and j > i + 1: f = min(b, O[j]); q += 0.25; cost += 0.25 * f; built = q + sold; bids.remove(b); filled = True
        avg = cost / (q + sold) if (q + sold) > 0 else e0; total = q + sold
        if L[j] <= avg * (1 - 1.5 * r): f = min(avg * (1 - 1.5 * r), O[j]); proceeds += q * f; sold += q; q = 0.0; res = "stop"
        elif not filled:
            for x in list(exl):
                lvl = avg * (1 + x * r)
                if H[j] >= lvl and q > 1e-9 and j > i + 1: s_ = min(total / 3, q); proceeds += s_ * max(lvl, O[j]); sold += s_; q -= s_; exl.remove(x)
        if days[j] != days[j - 1] and q > 0: nights_notional += q
        if q <= 1e-9: res = res or "targets"; break
        if dnum[j] - dnum[i + 1] >= 2 and mm[j] >= 955 and wk[j]: proceeds += q * C[j]; sold += q; q = 0.0; res = "time"; break
    if res is None or q > 1e-9: continue
    if True:                                                                # comparison: all-in at the first fill, all-out at the same time exit
        jj = j if res == "time" else next((k for k in range(j, min(j + 1440 * 6, N)) if real[k] and dnum[k] - dnum[i + 1] >= 2 and mm[k] >= 955 and wk[k]), j); base = (C[jj] / e0 - 1) * 1e4 - 2 - 1.9 * (idx[jj].normalize() - idx[i + 1].normalize()).days
    tot = sold; pnl = (proceeds - cost) / e0 * 1e4 - 2 * tot - 1.9 * nights_notional
    T.append((idx[i + 1], idx[j], pnl, tot, (j - i - 1) / 60, res, r * 1e4, chg24[i] * 1e4, base)); busy = j
T = pd.DataFrame(T, columns=["t0", "t1", "bp", "size", "hold_h", "how", "R_bp", "fall_bp", "allin_bp"]); T.to_csv("runs/research/flush_bid_nq_trades.csv", index=False)
print(f"\npositions {len(T)}  win {np.mean(T.bp > 0) * 100:.0f}%  mean {T.bp.mean():+.1f}bp of full size  (per unit built {(T.bp / T['size']).mean():+.1f}bp)  avg size built {T['size'].mean():.2f}  median hold {T.hold_h.median():.1f}h  exits {T.how.value_counts().to_dict()}")
print(f"normal day's range R median {T.R_bp.median():.0f}bp | fall at entry median {T.fall_bp.median():.0f}bp | all-in/all-out comparison mean {T.allin_bp.mean():+.1f}bp win {np.mean(T.allin_bp > 0) * 100:.0f}%")
y = T.groupby(T.t0.dt.year).agg(n=("bp", "size"), sum=("bp", "sum"), mean=("bp", "mean"), win=("bp", lambda x: (x > 0).mean() * 100), allin=("allin_bp", "sum")); print(y.round(1).to_string())
m = T.groupby(T.t0.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range("2020-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0); t = m.mean() / m.std() * np.sqrt(len(m))
print(f"sum {T.bp.sum():+.0f}bp  monthly t {t:.2f}  worst positions {T.bp.nsmallest(5).round(0).tolist()}  best {T.bp.nlargest(3).round(0).tolist()}")
ys = y["sum"].reindex(range(2020, 2027), fill_value=0.0); ok = (T.bp.mean() > 0) and (t >= 2.0) and ((ys > 0).sum() >= 5) and (ys.min() >= -ys.mean())
print("\nPRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
