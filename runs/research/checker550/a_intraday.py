"""CHECKER 550 part A (dealing time) - own code. SPY and QQQ 1-minute bars (data_alpaca, 2016 - Nov 2026), regular session only.
Is the 0.10 v 0.20 picture the same when IBS is read, and the trade dealt, at 15:40 New York (the live job) instead of at the close?
  CLOSE : decisions and fills at the session close (what every daily-bar test assumes)
  LIVE  : decisions and fills at 15:40 (20 minutes before the last bar on short days) on the bar so far: IBS = (price - low so far) / (high so far - low so far);
          exit when the 15:40 price is above the previous day's full high, or on the 5th bar. Costs 2bp a round trip + 2bp a night. ETF prices, dividends not added back."""
import sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
def days(sym):
    d = pd.read_csv(f"/home/claude/qlab/data_alpaca/{sym}_1m.csv.gz"); t = pd.to_datetime(d.ts, utc=True).dt.tz_convert("America/New_York")
    d["day"] = t.dt.date; d["m"] = t.dt.hour * 60 + t.dt.minute; d = d[(d.m >= 570) & (d.m < 960)]
    out = []
    for day, g in d.groupby("day"):
        if len(g) < 100: continue
        last = int(g.m.iloc[-1]); cut = 940 if last >= 955 else last + 1 - 20      # bars stamped before 15:40 (start-of-minute stamps)
        e = g[g.m < cut]
        if len(e) < 50: continue
        out.append((pd.Timestamp(day), g.open.iloc[0], g.high.max(), g.low.min(), g.close.iloc[-1], e.high.max(), e.low.min(), e.close.iloc[-1]))
    return pd.DataFrame(out, columns=["day", "open", "high", "low", "close", "h40", "l40", "p40"]).set_index("day")
def sim(x, lo, hi, live, rt=2e-4, night=2e-4, maxd=5):
    H = x.high.values; n = len(x)
    if live: px = x.p40.values; rng = (x.h40 - x.l40).values; ibs = np.where(rng > 0, (px - x.l40.values) / np.where(rng > 0, rng, 1), 0.5)
    else: px = x.close.values; rng = (x.high - x.low).values; ibs = np.where(rng > 0, (px - x.low.values) / np.where(rng > 0, rng, 1), 0.5)
    tr = []; pos = None; daily = np.zeros(n); c = x.close.values
    for i in range(1, n):
        if pos is not None:
            e, ei = pos
            if px[i] > H[i - 1] or i - ei >= maxd:
                r = px[i] / e - 1 - rt - night * (i - ei); tr.append((x.index[ei], r)); daily[i] += (px[i] - (c[i - 1] if i - 1 > ei or not live else e)) / e - night - rt; pos = None
            else: daily[i] += (c[i] - (c[i - 1] if i - 1 > ei or not live else e)) / e - night
            if pos is None and live and False: pass
        if pos is None and lo <= ibs[i] < hi:
            pos = (px[i], i)
            if live: daily[i] += (c[i] - px[i]) / px[i]
    # note: on the entry day of a LIVE trade the 15:40 -> close move is booked that day; afterwards close to close, the exit day to the 15:40 price
    t = pd.DataFrame(tr, columns=["ent", "r"]); return t, pd.Series(daily, index=x.index)
def fall(s): cs = s.cumsum(); return float((cs - cs.cummax()).min())
def show(tag, t, dl):
    by = dl.groupby(dl.index.year).sum(); r = t.r
    return f"  {tag:22s} n {len(r):4d} {1e4*r.mean():+6.1f}bp t {r.mean()/r.std()*np.sqrt(len(r)):+4.1f} won {100*(r>0).mean():2.0f}% total {100*r.sum():+6.1f}% | yrs up {int((by>0).sum()):2d}/{len(by)} worst yr {100*by.min():+5.1f}% fall {100*fall(dl):+6.1f}% worst trade {100*r.min():+5.1f}%"
for sym, nm in (("SPY", "US 500 (SPY)"), ("QQQ", "US Tech 100 (QQQ)")):
    x = days(sym); print(f"\n== {nm}: {x.index[0].date()} - {x.index[-1].date()}, {len(x)} sessions")
    ic = (x.close - x.low) / (x.high - x.low); i40 = (x.p40 - x.l40) / (x.h40 - x.l40)
    print(f"  IBS at 15:40 against IBS at the close: correlation {ic.corr(i40):.2f}")
    for a, b in ((0, 0.10), (0.10, 0.20), (0.10, 0.15), (0.15, 0.20)):
        s = (i40 >= a) & (i40 < b); k = ic[s]
        print(f"  15:40 IBS {a:.2f}-{b:.2f}: {int(s.sum()):4d} days; at the close IBS < 0.10 on {100*(k<0.10).mean():2.0f}%, 0.10-0.20 on {100*((k>=0.10)&(k<0.20)).mean():2.0f}%, over 0.20 on {100*(k>=0.20).mean():2.0f}% (over 0.50 on {100*(k>=0.5).mean():2.0f}%); 15:40 -> close move {1e4*(x.close/x.p40-1)[s].mean():+5.1f}bp")
    for a, b in ((0, 0.10), (0.10, 0.20)):
        s = (ic >= a) & (ic < b); k = i40[s]
        print(f"  close IBS {a:.2f}-{b:.2f}: {int(s.sum()):4d} days; at 15:40 IBS < 0.10 on {100*(k<0.10).mean():2.0f}%, 0.10-0.20 on {100*((k>=0.10)&(k<0.20)).mean():2.0f}%, over 0.20 on {100*(k>=0.20).mean():2.0f}%")
    R = {}
    for live in (False, True):
        print("  " + ("LIVE (15:40 reading and fill)" if live else "CLOSE (reading and fill at the close)"))
        for lo, hi, tag in ((0, 0.05, "IBS < 0.05"), (0, 0.10, "IBS < 0.10"), (0, 0.15, "IBS < 0.15"), (0, 0.20, "IBS < 0.20"), (0, 0.25, "IBS < 0.25"), (0.10, 0.20, "band 0.10-0.20 alone"), (0.10, 0.15, "band 0.10-0.15 alone"), (0.15, 0.20, "band 0.15-0.20 alone")):
            t, dl = sim(x, lo, hi, live); R[(live, tag)] = dl; print("  " + show(tag, t, dl))
        for a in ("IBS < 0.10", "IBS < 0.15"):
            df = R[(live, a)] - R[(live, "IBS < 0.20")]; by = df.groupby(df.index.year).sum()
            print(f"    CHANGE 0.20 -> {a[-4:]}: {100*by.sum():+6.1f}% in all ({100*by.mean():+5.2f}% a year, t {by.mean()/by.std()*np.sqrt(len(by)):+4.1f}), better in {int((by>0).sum())} of {len(by)} years; by year " + " ".join(f"{y%100:02d}:{100*v:+.0f}" for y, v in by.items()))
