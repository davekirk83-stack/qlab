import sys; sys.path.insert(0, "runs/research/checker527"); from sim import *
A = 395.38
rep = pd.read_csv("runs/research/maps/nm_by_open_days.csv", index_col=0, parse_dates=True).ret / 1e4
nb = pd.read_csv("runs/research/checker527/days_vwap_nobrake_nostop.csv", index_col=0, parse_dates=True)
lv = pd.read_csv("runs/research/checker527/days_twap_brake_stop1.5.csv", index_col=0, parse_dates=True)
j = pd.concat([rep, nb.ret], axis=1, keys=["repo", "mine"]).dropna(); print("repo vs mine (vwap, no brake): corr", round(j.corr().iloc[0, 1], 4), "n", len(j), "sum repo", round(j.repo.sum(), 4), "mine", round(j.mine.sum(), 4), "max abs diff", round((j.repo - j.mine).abs().max(), 4))
print("repo series:", {k: round(v, 4) for k, v in stats(rep).items()})
def tab(r, nm):
    print(f"\n{nm}")
    for per, m in (("2016-26", r.index >= "2016"), ("2023-26", r.index >= "2023-01-01")):
        for L in (0.7, 1.0, 1.4, 2.1):
            s = stats(r[m], L); z = r[m] * L; nd4 = int((z <= -0.04).sum()); 
            print(f"  {per} {L:.1f}x: {s['cagr']:+6.1%}/yr = GBP {A * s['cagr']:+6.1f}/yr | worst day {s['worst_day']:+6.2%} = GBP {A * s['worst_day']:+6.1f} | worst fall {s['mdd']:+6.1%} = GBP {A * s['mdd']:+6.1f} | worst yr {s['worst_year']:+6.1%} ({s['wy']}) | days <= -4%: {nd4} | Sharpe {s['sharpe']:.2f}")
tab(rep, "REPO series (QQQ 1m, VWAP, no brake, no stop) - proposal's basis"); tab(nb.ret, "MINE same form"); tab(lv.ret, "MINE live form (5-min, TWAP, brake, 1.5% disaster stop)")
# losing trades a day, live form
print("\nlive form: trades/day distribution", lv.ntr.value_counts().sort_index().to_dict(), "losers/day", lv.nloss.value_counts().sort_index().to_dict())
T = pd.read_csv("runs/research/checker527/trades_twap_brake_stop1.5.csv"); print("worst trades (live form):", T.ret.nsmallest(6).round(4).tolist(), "| trade loss < -1%:", int((T.ret < -0.01).sum()), "of", len(T), "| < -1.5%:", int((T.ret < -0.015).sum()))
print("per-year live form 1x:", (lv.ret.groupby(lv.index.year).sum() * 100).round(1).to_dict())
print("per-year nobrake 1x:", (nb.ret.groupby(nb.index.year).sum() * 100).round(1).to_dict())
