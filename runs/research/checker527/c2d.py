import sys, types, glob; sys.dont_write_bytecode = True; sys.path.insert(0, "runs/research/checker527"); from sim import *
x = load("data_alpaca/QQQ_1m.csv.gz"); x = x[x.index >= "2015-12-01"]
for dl in (0, 1, 2):
    D, T = run(x, delay=dl); D = D[D.index >= "2016-01-25"]; s = stats(D.ret); print(f"QQQ live form, fill delayed {dl} min after the decision bar: CAGR {s['cagr']:+.2%} Sharpe {s['sharpe']:.2f} net per trade {T.ret.mean() * 1e4:.2f}bp")
# decisions at 10:00 NY vs later; exits at close
D, T = run(x); T = T[T.d >= "2016-01-25"]; print("share of entries at 10:00 NY:", round((T.em == 30).mean(), 2), "| net bp per trade by entry time 10:00 / later:", round(T[T.em == 30].ret.mean() * 1e4, 2), round(T[T.em > 30].ret.mean() * 1e4, 2), "| exits at the close:", round((T.how == "close").mean(), 2))
