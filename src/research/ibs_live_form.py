"""Doc 346 - IBS dip book: is the form the LIVE runner would actually trade as good as the test? (DK 4 Dec 15:55: "If you are confident about the numbers, bring
IBS to live.") The checked test (doc 306) used cash-session daily bars and no stop. The runner (src/ig_daily_books.py ibs_close) differs in four ways:
  1. it decides about 15:40 New York, 20 minutes before the close;
  2. today's high and low come from IG's snapshot, which covers the whole IG day (overnight hours included), not the cash session;
  3. a stop sits at IG: 5 ATR, or 2 ATR when the 5 ATR stop at the minimum stake would risk more than the live risk limit;
  4. at the minimum stake a position cannot be halved, so today's staggered-exit code would sell ALL of it at the first up close.
TEST on Dukascopy 1-minute US Tech 100 and US 500, 2020-Nov 2026 (bid prices), every piece as the runner does it:
  signal at 15:40 NY: (price - day low) / (day high - day low) < 0.2, day range measured (W) over the cash session so far / from midnight London / from 18:00 NY the evening before;
  buy at the 15:40 price; each later trading day at 15:40: sell if the price is above the previous day's cash-session high, or on the 5th day;
  stop: none / 5 ATR / 2 ATR (ATR = 20-day mean true range of cash-session bars), watched on every minute round the clock, filled at the stop;
  exit variant F: sell all at the first 15:40 price above the previous day's cash close (what the code would do at minimum stake today).
Costs: 1 bp per round trip + 1.9 bp per calendar night.
CONFIDENCE TEST (fixed before the run): the runner's form = IG-day range (the two overnight windows must agree with each other in sign and roughly in size),
15:40 entry, plain exit, with the stop the risk rules allow. It counts as confirmed if on US Tech 100 it made money in total, was up in at least 5 of 7 years,
and its mean per trade is at least half the cash-session version's on the same data; and it made money in total on US 500.
REPORT money first: trades, win rate, mean % per trade, total %, worst trade, by year."""
import glob, numpy as np, pandas as pd
def load(pref):
    fs = sorted(set(glob.glob(f"data_dukas/{pref}_*1m.csv.gz")) | set(glob.glob(f"data_dukas/{pref}_1m.csv.gz")))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True); return d
def run(pref, M=940, only=None):   # M = decision minute of the New York day (940 = 15:40)
    d = load(pref); ny = d.index.tz_convert("America/New_York"); ld = d.index.tz_convert("Europe/London"); d["date"] = ny.date; mm = ny.hour * 60 + ny.minute
    cash = d[(mm >= 570) & (mm < 960)]; D = cash.groupby("date").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("close", "size")); D = D[D.n > 300]
    pc = D.close.shift(); D["atr"] = pd.concat([D.high - D.low, (D.high - pc).abs(), (D.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().shift(1)
    dates = list(D.index); t1540 = {}; rng = {}
    hi_c = d.high.where((mm >= 570) & (mm <= M)); lo_c = d.low.where((mm >= 570) & (mm <= M))
    key_l = pd.Series(ld.date, index=d.index); key_g = pd.Series((ny + pd.Timedelta(hours=6)).date, index=d.index)      # London day; "Globex day" starting 18:00 NY
    at = d[mm == M]
    for ts, row in at.iterrows():
        dt_ = row["date"]
        if dt_ not in D.index: continue
        day = d.loc[ts - pd.Timedelta(hours=30):ts]
        c_ = day[(day["date"] == dt_) & (((day.index.tz_convert("America/New_York").hour * 60 + day.index.tz_convert("America/New_York").minute) >= 570))]
        l_ = day[key_l.loc[day.index].values == ld[d.index.get_loc(ts)].date()]; g_ = day[key_g.loc[day.index].values == (ny[d.index.get_loc(ts)] + pd.Timedelta(hours=6)).date()]
        t1540[dt_] = (ts, float(row.close)); rng[dt_] = {"cash": (c_.high.max(), c_.low.min()), "london": (l_.high.max(), l_.low.min()), "globex": (g_.high.max(), g_.low.min())}
    lows = d.low; out = {}
    for W in ("cash", "london", "globex"):
        for stop_k in (None, 5, 2):
            for F in (False, True):
                if only and (W, stop_k, F) not in only: continue
                T = []; i = 21
                while i < len(dates) - 1:
                    dt_ = dates[i]
                    if dt_ not in t1540 or np.isnan(D.atr.iloc[i]): i += 1; continue
                    ts, px = t1540[dt_]; hi, lo = rng[dt_][W]; hi, lo = max(hi, px), min(lo, px)
                    if hi <= lo or (px - lo) / (hi - lo) >= 0.2: i += 1; continue
                    stop = px - stop_k * D.atr.iloc[i] if stop_k else None; j = i + 1; res = None
                    while j < len(dates):
                        dj = dates[j]
                        if dj not in t1540: j += 1; continue
                        tj, pj = t1540[dj]
                        if stop is not None:
                            seg = lows.loc[ts:tj]
                            if (seg <= stop).any(): res = (seg.index[(seg <= stop).values][0], stop, "stop"); break
                        if pj > D.high.iloc[j - 1] or j - i >= 5 or (F and pj > D.close.iloc[j - 1]): res = (tj, pj, "exit"); break
                        j += 1
                    if res is None: break
                    nights = (res[0].normalize() - ts.normalize()).days
                    T.append((ts, res[1] / px - 1 - 1e-4 - 1.9e-4 * nights, res[2])); i = j + (0 if res[2] == "stop" else 0); i += 1
                out[(W, stop_k, F)] = pd.DataFrame(T, columns=["t0", "r", "how"])
    return out
if __name__ == "__main__":
    for nm, pref in (("US Tech 100", "USATECHIDXUSD"), ("US 500", "USA500IDXUSD")):
        o = run(pref); print(f"\n== {nm}")
        for (W, k, F), T in o.items():
            y = (T.groupby(T.t0.dt.year).r.sum() * 100).round(0).astype(int).tolist()
            print(f"  range {W:7s} stop {'none' if k is None else str(k)+' ATR':5s} {'all out at first up close' if F else 'plain exit':25s}: n {len(T):3d} win {(T.r > 0).mean()*100:3.0f}% mean {T.r.mean()*100:+.2f}% total {T.r.sum()*100:+6.1f}% worst {T.r.min()*100:+.1f}% stops {int((T.how == 'stop').sum()):2d} years up {(T.groupby(T.t0.dt.year).r.sum() > 0).sum()}/7 {y}")
            T.to_csv(f"runs/research/ibs_live_form_{pref}_{W}_{k}_{int(F)}.csv", index=False)
