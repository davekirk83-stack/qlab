"""Doc 338 - ORIGINAL IDEA 1 (DK 4 Dec: "original, varied, fresh ideas"): Bitcoin CME weekend gap.
Where it comes from: CME Bitcoin futures stop Friday 16:00 Chicago and reopen Sunday 17:00 Chicago; spot trades all weekend. Crypto traders widely hold
that "CME gaps get filled". Plain reason it could work: funds that can only trade CME products are shut out for 49 hours; when they return they trade
against a weekend move made in thin retail markets.
RULE (fixed before the run; spot, LONG ONLY because Revolut X is spot): ref = spot price at Friday 16:00 Chicago. At Sunday 17:00 Chicago, if spot is
1.0% or more BELOW ref: buy; sell at ref if touched (limit), otherwise at Monday 16:00 Chicago. Cost 0.20% round trip. Secondary thresholds 0.5% and 2.0%
reported, not picked from. For information only (not tradeable on spot): the mirror short after an up gap.
BASELINE: buy EVERY Sunday reopen, sell Monday 16:00 Chicago (does the gap add anything to simply being long?).
Data: data_long/btc_1m.parquet (15-minute spot bars, Jan 2021-Nov 2026). First half 2021-23, second half 2024-26.
REPORT money first: n, win rate, mean and total per trade net, by year, both halves, worst trade; then the per-trade t."""
import numpy as np, pandas as pd
d = pd.read_parquet("data_long/btc_1m.parquet"); d.index = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/Chicago")
COST = 0.0020; rows = []
fr = d[(d.index.dayofweek == 4) & (d.index.hour == 16) & (d.index.minute == 0)]
for t in fr.index:
    ref = float(d.open.loc[t]); t_open = t + pd.Timedelta(days=2, hours=1); t_end = t + pd.Timedelta(days=3)
    t_open = t_open.tz_convert("UTC").tz_convert("America/Chicago")
    t_open = pd.Timestamp(year=(t + pd.Timedelta(days=2)).year, month=(t + pd.Timedelta(days=2)).month, day=(t + pd.Timedelta(days=2)).day, hour=17, tz="America/Chicago")
    t_end = pd.Timestamp(year=(t + pd.Timedelta(days=3)).year, month=(t + pd.Timedelta(days=3)).month, day=(t + pd.Timedelta(days=3)).day, hour=16, tz="America/Chicago")
    if t_open not in d.index: continue
    w = d.loc[t_open:t_end]
    if len(w) < 80: continue
    px = float(d.open.loc[t_open]); gap = px / ref - 1; last = float(w.close.iloc[-1])
    hit_up = bool((w.high >= ref).any()); hit_dn = bool((w.low <= ref).any())
    long_r = (ref / px - 1 if hit_up else last / px - 1) - COST if gap < 0 else np.nan
    short_r = (px / ref - 1 if hit_dn else px / last - 1) - COST if gap > 0 else np.nan
    rows.append(dict(t=t_open, gap=gap, long=long_r, short=short_r, base=last / px - 1 - COST, filled=hit_up if gap < 0 else hit_dn, mae=(w.low.min() / px - 1) if gap < 0 else (1 - w.high.max() / px)))
R = pd.DataFrame(rows).set_index("t"); R.to_csv("runs/research/btc_cme_gap.csv")
def rep(x, lab):
    x = x.dropna()
    if len(x) < 3: print(f"{lab}: n {len(x)}"); return
    y = x.groupby(x.index.year).sum() * 100; a, b = x[:"2023"], x["2024":]
    print(f"{lab}: n {len(x)} win {(x > 0).mean()*100:.0f}% mean {x.mean()*100:+.2f}% total {x.sum()*100:+.1f}% worst {x.min()*100:+.1f}% t {x.mean()/x.std()*np.sqrt(len(x)):.2f} | 2021-23 n {len(a)} mean {a.mean()*100:+.2f}% | 2024-26 n {len(b)} mean {b.mean()*100:+.2f}% | by year {y.round(1).to_dict()}")
print(f"weekends {len(R)}; gap median {R.gap.median()*100:+.2f}%, |gap| >= 1%: {(R.gap.abs() >= .01).mean()*100:.0f}%")
rep(R.base, "BASELINE buy every Sunday reopen -> Monday close")
for th in (0.01, 0.005, 0.02):
    rep(R.long[R.gap <= -th], f"LONG after a down gap of {th*100:.1f}%+" + (" [THE RULE]" if th == 0.01 else " (secondary)"))
    g = R[R.gap <= -th]; print(f"    filled by Monday close: {g.filled.mean()*100:.0f}%; worst dip while held (median / worst): {g.mae.median()*100:+.1f}% / {g.mae.min()*100:+.1f}%")
for th in (0.01, 0.005, 0.02): rep(R.short[R.gap >= th], f"(info) SHORT after an up gap of {th*100:.1f}%+")
