import sys; sys.path.insert(0, "runs/research/checker527"); from sim import *
x = load("data_alpaca/QQQ_1m.csv.gz"); x = x[x.index >= "2015-12-01"]
print("COST SENSITIVITY, QQQ live form (brake, 1.5% stop), round-trip cost in bp (0.87 = backtest; live matched trades measured ~5.1bp):")
for cb in (0.87, 2.0, 3.0, 4.0, 5.1, 6.0, 7.0):
    D, T = run(x, cost_bp=cb); D = D[D.index >= "2016-01-25"]; s = stats(D.ret); s2 = stats(D.ret[D.index >= "2023"]); s14 = stats(D.ret, 1.4)
    print(f"  {cb:4.2f}bp: 1x CAGR {s['cagr']:+6.2%} Sharpe {s['sharpe']:5.2f} MDD {s['mdd']:6.1%} worst yr {s['worst_year']:+5.1%} | 2023-26 {s2['cagr']:+6.2%} | at 1.4x: {s14['cagr']:+6.1%}/yr = GBP {395.38 * s14['cagr']:+6.1f}, worst fall {s14['mdd']:6.1%}; trades/yr {len(T) / 10.85:.0f}; gross per trade {T.ret.mean() * 1e4 + cb:.2f}bp")
