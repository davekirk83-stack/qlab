import sys, pickle; sys.path.insert(0, "runs/research/checker527"); from sim import *
x = load("data_alpaca/QQQ_1m.csv.gz"); out = {}
for nm, kw in [("vwap_nobrake_nostop", dict(brake=False, disaster=0, twap=False)), ("twap_nobrake_nostop", dict(brake=False, disaster=0)), ("LIVE twap_brake_stop1.5", dict()), ("twap_brake_nostop", dict(disaster=0)), ("twap_brake_stop1.4", dict(disaster=0.014)), ("twap_brake_stop1.0", dict(disaster=0.010))]:
    D, T = run(x, **kw); D = D[D.index >= "2016-01-25"]; out[nm] = (D, T); s = stats(D.ret)
    print(f"{nm:26s} days {len(D)} trades {len(T)} CAGR {s['cagr']:+.2%} Sharpe {s['sharpe']:.2f} worst day {s['worst_day']:+.2%} MDD {s['mdd']:.2%} worst yr {s['worst_year']:+.1%} ({s['wy']}) disaster hits {(T.how=='disaster').sum()} maxtr/day {D.ntr.max()} maxlosers/day {D.nloss.max()}")
for k, (D, T) in out.items(): D.to_csv(f"runs/research/checker527/days_{k.split()[-1]}.csv"); T.to_csv(f"runs/research/checker527/trades_{k.split()[-1]}.csv")
