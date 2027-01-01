"""CHECKER 550 part A (the runner's real bar) - own code. Dukascopy 1-minute index CFD prices 2020 - Nov 2026 (USA500IDXUSD, USATECHIDXUSD).
The live close job reads at 15:40 New York: price = mid; today's high/low = IG's snapshot, which covers the whole IG day (overnight included).
  IGDAY : IBS at 15:40 = (price - low since 18:00 NY the evening before) / (high - low over the same window); buy at the 15:40 price;
          sell at 15:40 when the price is above the previous day's high of the same kind the runner holds for yesterday (Yahoo cash-session high), or on the 5th bar.
  CASH40: same but the range is the cash session so far (09:30-15:40).
  CLOSE : cash-session bars, reading and fill at 16:00 (the daily-bar test).
Costs 2bp a round trip + 2bp a night. No stop."""
import sys, glob, numpy as np, pandas as pd
sys.dont_write_bytecode = True
def build(pref):
    fs = sorted(glob.glob(f"/home/claude/qlab/data_dukas/{pref}_*1m.csv.gz") + glob.glob(f"/home/claude/qlab/data_dukas/{pref}_1m.csv.gz"))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "high", "low", "close"]) for f in fs]).drop_duplicates("ts"); d["ts"] = pd.to_datetime(d.ts, utc=True); d = d.sort_values("ts")
    ny = d.ts.dt.tz_convert("America/New_York"); m = (ny.dt.hour * 60 + ny.dt.minute).values
    sess = (ny + pd.Timedelta(hours=6)).dt.date.values          # IG day: 18:00 NY the evening before belongs to the next date
    d["m"] = m; d["sess"] = sess; d["date"] = ny.dt.date.values
    cash = d[(d.m >= 570) & (d.m < 960)]; D = cash.groupby("date").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("close", "size")); D = D[D.n > 300]
    c40 = cash[cash.m < 940].groupby("date").agg(h40=("high", "max"), l40=("low", "min"), p40=("close", "last"))
    pre = d[((d.m < 940) | (d.m >= 1080))]; pre = pre[~((pre.date != pre.sess) & (pre.m < 1080))]
    g = pre.groupby("sess").agg(hig=("high", "max"), lig=("low", "min"))
    x = D.join(c40).join(g).dropna(); x.index = pd.to_datetime(x.index); return x
def sim(x, lo, hi, mode, rt=2e-4, night=2e-4, maxd=5):
    H = x.high.values; n = len(x); c = x.close.values
    if mode == "CLOSE": px = c; h = x.high.values; l = x.low.values
    elif mode == "CASH40": px = x.p40.values; h = x.h40.values; l = x.l40.values
    else: px = x.p40.values; h = np.maximum(x.hig.values, px); l = np.minimum(x.lig.values, px)
    ibs = np.where(h > l, (px - l) / np.where(h > l, h - l, 1), 0.5); tr = []; pos = None; daily = np.zeros(n); last = 0.0
    for i in range(1, n):
        if pos is not None:
            e, ei = pos
            if px[i] > H[i - 1] or i - ei >= maxd: tr.append((x.index[ei], px[i] / e - 1 - rt - night * (i - ei))); daily[i] += (px[i] - last) / e - night - rt; pos = None
            else: daily[i] += (c[i] - last) / e - night; last = c[i]
        if pos is None and lo <= ibs[i] < hi: pos = (px[i], i); daily[i] += (c[i] - px[i]) / px[i]; last = c[i]
    return pd.DataFrame(tr, columns=["ent", "r"]), pd.Series(daily, index=x.index)
def fall(s): cs = s.cumsum(); return float((cs - cs.cummax()).min())
for pref, nm in (("USA500IDXUSD", "US 500"), ("USATECHIDXUSD", "US Tech 100")):
    x = build(pref); print(f"\n== {nm} ({pref}): {x.index[0].date()} - {x.index[-1].date()}, {len(x)} sessions")
    ic = (x.close - x.low) / (x.high - x.low); ig = (x.p40 - np.minimum(x.lig, x.p40)) / (np.maximum(x.hig, x.p40) - np.minimum(x.lig, x.p40))
    for a, b in ((0, 0.10), (0.10, 0.20)):
        s = (ig >= a) & (ig < b); k = ic[s]; print(f"  IG-day IBS at 15:40 in {a:.2f}-{b:.2f}: {int(s.sum())} days; cash-session IBS at the close < 0.10 on {100*(k<0.10).mean():.0f}%, 0.10-0.20 on {100*((k>=0.10)&(k<0.20)).mean():.0f}%, over 0.20 on {100*(k>=0.20).mean():.0f}%")
    for mode in ("CLOSE", "CASH40", "IGDAY"):
        print(f"  {mode}"); R = {}
        for lo, hi, tag in ((0, 0.05, "IBS < 0.05"), (0, 0.10, "IBS < 0.10"), (0, 0.15, "IBS < 0.15"), (0, 0.20, "IBS < 0.20"), (0, 0.25, "IBS < 0.25"), (0.10, 0.20, "band 0.10-0.20 alone"), (0.10, 0.15, "band 0.10-0.15 alone"), (0.15, 0.20, "band 0.15-0.20 alone")):
            t, dl = sim(x, lo, hi, mode); R[tag] = dl; r = t.r; by = dl.groupby(dl.index.year).sum()
            print(f"    {tag:22s} n {len(r):4d} {1e4*r.mean():+6.1f}bp t {r.mean()/r.std()*np.sqrt(len(r)):+4.1f} won {100*(r>0).mean():2.0f}% total {100*r.sum():+6.1f}% | yrs up {int((by>0).sum())}/{len(by)} worst yr {100*by.min():+5.1f}% fall {100*fall(dl):+6.1f}% worst trade {100*r.min():+5.1f}%")
        for a in ("IBS < 0.10", "IBS < 0.15"):
            df = R[a] - R["IBS < 0.20"]; by = df.groupby(df.index.year).sum()
            print(f"      CHANGE 0.20 -> {a[-4:]}: {100*by.sum():+6.1f}% in all ({100*by.mean():+5.2f}% a year, t {by.mean()/by.std()*np.sqrt(len(by)):+4.1f}), better in {int((by>0).sum())} of {len(by)} years; by year " + " ".join(f"{y%100:02d}:{100*v:+.0f}" for y, v in by.items()))
