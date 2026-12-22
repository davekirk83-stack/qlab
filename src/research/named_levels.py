"""Doc 424 part 2 - do the Bitcoin levels Nebraskan has NAMED matter more than other prices nearby? Rules fixed before the run.
LEVELS (from docs 422/423, his own words; counted from the day AFTER he named them so nothing is hindsight):
 58,000 from 4 Nov (range low) | 49,000 from 8 Dec | 43,000 from 18 Dec | 46,000 from 19 Dec | 48,000 from 19 Dec. (87,000 never came within reach.)
DATA  BTC daily bars: Binance to 12 Nov, Crypto.com 13 Nov-22 Dec 2026.
TEST 1 (touch and hold): a day "touches" a level if its high-low range contains it. It HOLDS if the close is on the same side of the level as the
 previous close, BREAKS if not. Hold rate at his levels v at 4,000 random levels per named level (uniform within +-8% of it, not within +-1.5%), same start dates.
TEST 2 (turning points): turning point = a day whose high is the highest (low the lowest) of the 2 days either side. Share of turning points within
 1% of a live named level v the same for the random levels.
Tiny sample (seven weeks, five levels, one downtrend): this is a first look and a method for the forward ledger, not proof either way."""
import numpy as np, pandas as pd
b = pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms"); b = b.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); b.columns = ["open", "high", "low", "close"]
c = pd.read_csv("runs/research/daily_voices/btc_daily_cryptocom_50.csv", parse_dates=["date"]); c["date"] = c.date.dt.tz_localize(None); c = c.set_index("date")[["open", "high", "low", "close"]]
d = pd.concat([b[(b.index >= "2026-10-25") & (b.index < c.index[0])], c]).sort_index(); d["pc"] = d.close.shift(1)
L = [(58000, "2026-11-04"), (49000, "2026-12-08"), (43000, "2026-12-18"), (46000, "2026-12-19"), (48000, "2026-12-19")]
def touch(lv, start):
    x = d[(d.index >= start) & (d.low <= lv) & (d.high >= lv)]; hold = ((x.pc > lv) == (x.close > lv)); return len(x), int(hold.sum())
hi = d.high[(d.high == d.high.rolling(5, center=True).max())]; lo = d.low[(d.low == d.low.rolling(5, center=True).min())]
piv = pd.concat([hi, lo]).sort_index()
def near(levels):
    k = n = 0
    for t, p in piv.items():
        live = [lv for lv, s in levels if str(t.date()) >= s]
        if not live: continue
        n += 1; k += any(abs(p / lv - 1) <= 0.01 for lv in live)
    return k, n
T = [touch(*x) for x in L]; nt = sum(a for a, _ in T); nh = sum(h for _, h in T)
print("named levels: touches, holds", [(lv, *t) for (lv, _), t in zip(L, T)], "| total", nt, nh, f"{100*nh/max(nt,1):.0f}%")
rng = np.random.default_rng(424); RT = RH = 0; rate = []; nearr = []
for i in range(4000):
    R = []
    for lv, s in L:
        while True:
            r = lv * (1 + rng.uniform(-.08, .08))
            if abs(r / lv - 1) > .015: break
        R.append((r, s))
    tt = [touch(*x) for x in R]; a = sum(x for x, _ in tt); h = sum(x for _, x in tt); RT += a; RH += h
    if a: rate.append(h / a)
    k, n = near(R); nearr.append(k / n if n else np.nan)
print(f"random levels: touches per set {RT/4000:.1f}, hold rate {100*RH/RT:.0f}% | share of random sets with a hold rate at least as high as his: {100*np.mean(np.array(rate) >= nh/max(nt,1)):.0f}%")
k, n = near(L); nr = np.array(nearr); print(f"turning points within 1% of a live named level: {k}/{n} = {100*k/n:.0f}% | random sets average {100*np.nanmean(nr):.0f}% | random sets at least as high: {100*np.nanmean(nr >= k/n):.0f}%")
print(piv[piv.index >= "2026-11-04"].round(0).to_string())
