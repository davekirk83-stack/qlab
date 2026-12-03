"""Doc 309 - TRANSFER TEST of the AuclairsDad SCORE method to a different instrument and different data (DK 3 Dec 16:51: "Does this apply to other books?").
QQQ 1-min with TRUE buy/sell volume (data_alpaca/flow, regular hours, 2016-Nov 2026) -> 5-min bars, delta = buy - sell. Same score code as
src/research/ad_scores.py (setup/trigger percentiles over the past 2,000 bars, agreement of delta sign, candle and EMA20/50), NO tuning:
  config fixed in advance = set0 trg60, panel exit scaled to price: stop = max(0.25% of price, 1.5 ATR) [45 NQ pts ~ 0.25% of 18,000],
  break-even at +0.14% [25 NQ pts], trail 1 ATR, target 9 ATR, 36-bar cap, FLAT AT 15:55 (QQQ has no overnight in this data).
Costs per trade (round trip, % of price): base 1.3bp [NQ: ~1.1 pt spread + 1.3 pt live slippage on ~18,000 = ~1.3bp], stress 2.5bp.
PASS (fixed now): at the STRESS cost, 2016-Nov 2026 pooled t >= 2.0 AND positive in >= 7 of 11 calendar years AND at the base cost
positive in both halves (2016-21, 2022-26). Anything less is a fail. Two things differ from the NQ test and are stated: 5-min bars start only at
09:30 (no pre-open bars, the first bars use the previous day's close for true range), and exits are forced flat by the close."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
W = 2000; CAP = 36
fs = sorted(glob.glob("data_alpaca/flow/QQQ_20*.csv.gz")); print(len(fs), "monthly files", flush=True)
m = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in fs]); m = m.drop_duplicates("ts").set_index("ts").sort_index()
m.index = pd.to_datetime(m.index, utc=True)
b = m.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum", "buy": "sum", "sell": "sum"}).dropna(subset=["open"])
ny = b.index.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute; b = b[(mm >= 570) & (mm < 960)]; ny = b.index.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute
b["delta"] = b.buy - b.sell; print("5-min bars", len(b), b.index[0], b.index[-1], flush=True)
c, h, l, o, v, dl = b.close, b.high, b.low, b.open, b.vol.astype(float), b.delta.astype(float)
tr = np.maximum(h - l, np.maximum((h - c.shift()).abs(), (l - c.shift()).abs())); a = tr.rolling(20).mean().shift(1)
htf = np.sign(c.ewm(span=20, adjust=False).mean() - c.ewm(span=50, adjust=False).mean()).shift(1)
rk = lambda x: x.rolling(W, min_periods=500).rank(pct=True) * 100
p = lambda x: x.shift(1)
setup_parts = [100 - rk(p((h.rolling(20).max() - l.rolling(20).min()) / a)), 100 - rk(p(c.rolling(20).std() / a)),
               100 - rk(p(v.rolling(5).mean() / v.rolling(20).mean())), 100 - rk(p(dl.rolling(10).sum().abs() / v.rolling(10).sum().replace(0, np.nan)))]
rng_ = h - l; loc = ((c - l) / rng_.replace(0, np.nan)).fillna(0.5); side = np.sign(c - o)
trig_parts = [rk(v / p(v.rolling(20).mean())), rk((dl / v.replace(0, np.nan)).abs()), rk(rng_ / p(rng_.rolling(20).mean())), rk(np.where(side > 0, loc, 1 - loc) * 1.0 + 0 * c)]
SET = pd.concat(setup_parts, axis=1).mean(axis=1, skipna=False).values; TRG = pd.concat(trig_parts, axis=1).mean(axis=1, skipna=False).values
agree = (np.sign(dl.values) == side.values) & (htf.values == side.values) & (side.values != 0)
O_, H_, L_, C_, A_ = o.values, h.values, l.values, c.values, a.values; N = len(b); IDX = b.index; MM = mm; DAY = np.array(IDX.tz_convert("America/New_York").date)
sig = np.where(agree & (TRG >= 60) & np.isfinite(TRG) & np.isfinite(SET) & (MM < 955), side.values, 0)   # no entry on the last bar


def run(cost_bp):
    out = []; busy = -1
    for i in np.where(sig != 0)[0]:
        if i <= busy or i + 1 >= N or not np.isfinite(A_[i]) or DAY[i + 1] != DAY[i]: continue
        s = int(sig[i]); e = O_[i + 1]; stopd = max(0.0025 * e, 1.5 * A_[i]); stop = e - s * stopd; tgt = e + s * 9 * A_[i]; best = e; be = False; res = None
        for j in range(i + 1, min(i + 1 + CAP, N)):
            if DAY[j] != DAY[i]: break
            adv = L_[j] if s == 1 else H_[j]; fav = H_[j] if s == 1 else L_[j]
            if (s == 1 and adv <= stop) or (s == -1 and adv >= stop): res = (stop, j); break
            if (s == 1 and fav >= tgt) or (s == -1 and fav <= tgt): res = (tgt, j); break
            best = max(best, fav) if s == 1 else min(best, fav)
            if not be and s * (best - e) >= 0.0014 * e: be = True; stop = e + s * e * cost_bp / 1e4
            if be:
                t = best - s * A_[i]
                if (s == 1 and t > stop) or (s == -1 and t < stop): stop = t
            if MM[j] >= 955: res = (C_[j], j); break          # flat at the close
        if res is None:
            j = min(i + CAP, N - 1)
            while DAY[j] != DAY[i]: j -= 1
            if j <= i: continue
            res = (C_[j], j)
        busy = res[1]; out.append((IDX[i], s, (s * (res[0] - e) / e) * 1e4 - cost_bp))        # bp per trade
    return pd.DataFrame(out, columns=["t", "side", "bp"])


tt = lambda x: round(x.bp.mean() / x.bp.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
res = {}
for nm, cb in (("base1.3bp", 1.3), ("stress2.5bp", 2.5), ("none0bp", 0.0)):
    t = run(cb); res[nm] = t; y = t.groupby(t.t.dt.year).bp.mean().round(2)
    h1 = t[t.t < "2022-01-01"]; h2 = t[t.t >= "2022-01-01"]
    print(f"\n{nm}: n {len(t)}  bp/trade {t.bp.mean():.2f}  t {tt(t)}  win {(t.bp > 0).mean() * 100:.1f}%  trades/day {len(t) / len(set(DAY)):.2f}")
    print(f"  halves 2016-21 {h1.bp.mean():.2f} (t {tt(h1)})  2022-26 {h2.bp.mean():.2f} (t {tt(h2)})  years+ {(y > 0).sum()}/{len(y)}  by year {y.to_dict()}")
s_ = res["stress2.5bp"]; yy = s_.groupby(s_.t.dt.year).bp.mean(); b_ = res["base1.3bp"]
ok = (tt(s_) >= 2.0) and ((yy > 0).sum() >= 7) and (b_[b_.t < "2022-01-01"].bp.mean() > 0) and (b_[b_.t >= "2022-01-01"].bp.mean() > 0)
print("\nPRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
res["base1.3bp"].to_csv("runs/research/ad_scores_qqq_trades.csv", index=False)
