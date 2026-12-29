import sys; sys.path.insert(0, "runs/research/checker527"); from sim import *
x = load("data_dukas/USATECHIDXUSD_1m.csv.gz")
z = x["2024-01-08":"2024-01-12"]; a = (z.high - z.low).groupby(z.index.hour).mean(); print("dukas mean 1m range by UTC hour (Jan 2024):", a.round(1).to_dict())
q = pd.read_csv("runs/research/checker527/days_twap_brake_stop1.5.csv", index_col=0, parse_dates=True)
for nm, kw in (("dukas live form, 0.87bp", dict()), ("dukas live form, 1.0pt~0.6bp+1bp slip/side", dict(slip_bp=1.0)), ("dukas no brake no stop", dict(brake=False, disaster=0))):
    D, T = run(x, **kw); D = D[D.ntr.cumsum() > 0] if False else D.iloc[16:]; s = stats(D.ret)
    qq = q.ret.reindex(D.index).dropna(); dd = D.ret.reindex(qq.index); print(f"{nm}: {D.index[0].date()}..{D.index[-1].date()} days {len(D)} trades {len(T)} CAGR {s['cagr']:+.2%} Sharpe {s['sharpe']:.2f} worst day {s['worst_day']:+.2%} MDD {s['mdd']:.2%} worst yr {s['worst_year']:+.1%} ({s['wy']}) disaster {(T.how=='disaster').sum()} | QQQ live form same days: CAGR {stats(qq)['cagr']:+.2%} Sharpe {stats(qq)['sharpe']:.2f}; daily corr {np.corrcoef(qq, dd)[0,1]:.3f}")
    print("   per year %:", (D.ret.groupby(D.index.year).sum() * 100).round(1).to_dict(), "| QQQ:", (qq.groupby(qq.index.year).sum() * 100).round(1).to_dict())
    if nm.startswith("dukas live form, 0.87"): D.to_csv("runs/research/checker527/days_dukas_live.csv"); T.to_csv("runs/research/checker527/trades_dukas_live.csv")
