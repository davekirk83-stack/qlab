"""Check 6: what the daily books at each risk setting do to the intraday books that share the account (day stop, 5x cap), and gap risk."""
import json, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
noise = pd.read_csv("/home/claude/qlab/runs/research/checker527/days_twap_brake_stop1.5.csv", parse_dates=["d"]).set_index("d").ret   # checker 527's live-form noise momentum day series (1x)
for f in sys.argv[1:]:
    o = json.load(open(f)); d = pd.DataFrame(o["daylog"]); d[0] = pd.to_datetime(d[0]); d = d.set_index(0); pot = d[1].astype(float); cash = d[7].astype(float) if 7 in d.columns else 0.0
    prev = pot.shift().fillna(o["start"]); r = (pot - cash) / prev - 1; yrs = len(r) / 252
    x = d[2] / pot; risk = d[6] / pot
    if 7 in d.columns:   # yearly-reset replays: the 15 trading days after a reset still hold positions sized for the bigger pre-reset pot - leave them out of the exposure and stop-risk figures
        keep = ~(d[7].astype(float).abs() > 0).rolling(15, min_periods=1).max().astype(bool); x = x[keep]; risk = risk[keep]
    pass; off = sorted({pd.Timestamp(k[0]) for k in o["offdays"]["day"]})
    print(f"\n{f.split('/')[-1]}  ({yrs:.1f} years)")
    print(f"   days the daily books alone moved the account by -4% or worse: {int((r<=-0.04).sum())} ({(r<=-0.04).sum()/yrs:.1f} a year); -3% or worse: {int((r<=-0.03).sum())} ({(r<=-0.03).sum()/yrs:.1f} a year); -6% or worse: {int((r<=-0.06).sum())}; worst five days: " + ", ".join(f"{i.date()} {100*v:.1f}%" for i, v in r.nsmallest(5).items()))
    print(f"   day stop tripped at a daily-book job on {len(off)} days ({len(off)/yrs:.1f} a year)")
    nz = noise.reindex(pd.DatetimeIndex(off)).dropna(); allm = noise[(noise.index >= r.index[0]) & (noise.index <= r.index[-1])]
    bad = noise.reindex(r.index[r <= -0.03]).dropna()
    if len(allm): print(f"   noise momentum (1x, checker 527 series) on those day-stop days: n {len(nz)}, mean {1e4*nz.mean() if len(nz) else float('nan'):+.0f}bp a day, sum {100*nz.sum():+.1f}% | on the days daily books fell 3%+: n {len(bad)}, mean {1e4*bad.mean() if len(bad) else float('nan'):+.0f}bp, sum {100*bad.sum():+.1f}% | every day: mean {1e4*allm.mean():+.1f}bp, total {100*allm.sum():+.0f}%")
    print(f"   exposure at the close: median {x.median():.2f}x, 90th pct {x.quantile(.9):.2f}x, max {x.max():.2f}x; days with less than 0.7x of room left (no room for one intraday US Tech 100 lot): {int((x>4.3).sum())} ({100*(x>4.3).mean():.1f}%); less than 1.4x of room: {100*(x>3.6).mean():.1f}%")
    print(f"   loss if every open stop were hit at once, as % of the pot: median {100*risk.median():.1f}%, 95th pct {100*risk.quantile(.95):.1f}%, max {100*risk.max():.1f}% on {risk.idxmax().date()}; days over 20%: {int((risk>0.20).sum())}, over 25.6% (the whole distance to the floor): {int((risk>0.256).sum())}")
