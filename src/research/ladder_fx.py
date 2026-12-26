"""Doc 462 part 1 - the improved range ladder on low-spread currency pairs it has NOT seen. RULES FIXED BEFORE THE RUN.
Round 2 (doc 461): best version = deep rungs only (lower band -0.25 and -0.55 ATR, 50/50), new ladders only while ADX(14) on 15-minute bars < 20, no
regime exit ('DEEP+ADX20+HOLD'); GBP/USD was positive in all seven versions. Hypothesis: the ladder pays where the spread is small against the range.
ONE version, no tuning: DEEP+ADX20+HOLD, long and short ladders, exactly the round-2 simulator. BASE shown beside it for reference only.
UNSEEN pairs and modelled IG spread per round trip (pips): EUR/USD 0.6, AUD/USD 0.6, EUR/GBP 0.9, USD/CHF 1.5, EUR/CHF 2.0, AUD/CAD 2.5, AUD/NZD 3.0,
NZD/CAD 3.5. GBP/USD (1.2, already seen) is reported separately and does not count.
Periods A 2020-22, B 2023-Nov 2026 (as far as each file goes). PASS = pooled result of the eight unseen pairs after cost positive on A AND on B, AND
at least 5 of the 8 pairs positive over the whole period. Reported: per pair by period and by year, win rate, average win and loss, trades a week."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research")
from ladder_improve import load; from ladder_improve2 import sim
PIP = 0.0001; MK = {"EURUSD": 0.6, "AUDUSD": 0.6, "EURGBP": 0.9, "USDCHF": 1.5, "EURCHF": 2.0, "AUDCAD": 2.5, "AUDNZD": 3.0, "NZDCAD": 3.5, "GBPUSD": 1.2}
out = []; ALL = {}
for v, kw in (("DEEP+ADX20+HOLD", dict(deep=True, adxmax=20, hold=True)), ("BASE", {})):
    rows = []
    for k, sp in MK.items():
        d = load(k); K = 2 * d.high.max(); m = pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index)
        for side, x in (("L", d), ("S", m)): rows += [(k, side, t, r, why) for t, r, why in sim(x, sp * PIP, **kw)]
        if v == "BASE": continue
        T = pd.DataFrame([r for r in rows if r[0] == k], columns=["mkt", "side", "t", "r", "why"]); wk = (d.index[-1] - d.index[0]).days / 7
        s = f"  {k}: {d.index[0].date()}..{d.index[-1].date()} n {len(T)} ({len(T)/wk:.1f}/wk) A {100*T[T.t < '2023'].r.sum():+6.1f}% B {100*T[T.t >= '2023'].r.sum():+6.1f}% won {(T.r > 0).mean():.0%} avg win {100*T.r[T.r > 0].mean():+.3f}% avg loss {100*T.r[T.r < 0].mean():+.3f}% by year {(100*T.r.groupby(T.t.dt.year).sum()).round(1).to_dict()}"
        out.append(s); print(s, flush=True)
    T = pd.DataFrame(rows, columns=["mkt", "side", "t", "r", "why"]); ALL[v] = T; U = T[T.mkt != "GBPUSD"]; a = U[U.t < "2023"].r.sum(); b = U[U.t >= "2023"].r.sum(); pos = sum(U[U.mkt == k].r.sum() > 0 for k in MK if k != "GBPUSD")
    mon = U.r.groupby(U.t.dt.strftime("%Y-%m")).sum()
    s = f"{v}: unseen pooled A {100*a:+.1f}% B {100*b:+.1f}% pairs positive {pos}/8 | n {len(U)} mean {100*U.r.mean():+.4f}% t {U.r.mean()/U.r.std()*len(U)**.5:+.2f} | months up {100*(mon>0).mean():.0f}% worst month {100*mon.min():+.1f}% | by year {(100*U.r.groupby(U.t.dt.year).sum()).round(1).to_dict()} | by exit {(100*U.groupby('why').r.sum()).round(1).to_dict()} | PASS {a > 0 and b > 0 and pos >= 5}"
    out.append(s); print(s, flush=True)
ALL["DEEP+ADX20+HOLD"].to_csv("runs/research/ladder_fx_trades.csv", index=False); open("runs/research/ladder_fx_out.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
