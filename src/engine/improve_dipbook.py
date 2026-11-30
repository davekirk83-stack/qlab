"""Doc 295 (improve the failed): equity-index dip book. One FIXED rule applied to all 10 equity-index proxies (no per-market picking),
long only, equal weight. Rules tried (4 variants, counted in the evidence bar): Bollinger lower-band dip (base/calm) and RSI(2)<10 dip (base/calm).
Choice made on train (to 2023), judged on 2016-2026. IG spreads + 1.9bp/night funding (from retest_daily.ETF)."""
import sys, os, math, itertools, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; import daily_set as DS, gates, register, retest_daily as RD
EQ = ["SPY", "QQQ", "DIA", "IWM", "EWG", "EWU", "EWQ", "EWJ", "EWA", "EWH"]
out = {}
for strat, filt in itertools.product(("Bollinger", "Dip"), ("none", "calm")):
    per = {}; n = 0
    for s in EQ:
        lab, spr, fund = RD.ETF[s]; D = RD.alpaca_daily(s); inst = Instrument(s, "24/7", spread_bp=spr, funding_bp_night=fund)
        r, k = RD.run(D, inst, DS.DSTRATS[strat], filt=filt, side="long", exit="base"); per[lab] = r; n += k
    B = pd.concat(per, axis=1).fillna(0); out[(strat, filt)] = (B, n)
rows = []
for (strat, filt), (B, n) in out.items():
    bk = B.mean(axis=1); tr = bk[bk.index < "2023-01-01"]; ttr = RD.mt(tr); g = gates.evaluate(bk, n, 4)
    pos = (B.add(1).prod() > 1).sum()
    rows.append(dict(rule=f"{strat} long {filt}", train_t=round(ttr, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"],
                     t_month=g["t_month"], t_needed=g["t_needed"], trades=n, mkts_positive=f"{pos}/10", verdict="PASS" if g["passed"] else "FAIL",
                     failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
    register.log(idea="equity-index dip book", variant=rows[-1]["rule"], market="10 equity indices", data="Alpaca 1Day ETF proxy", period="2016-2026", costs="IG spread + funding", trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], reason=rows[-1]["failed"] or "all gates", doc="295", script="src/engine/improve_dipbook.py")
    B.assign(book=bk).to_csv(f"runs/research/dipbook_{strat}_{filt}.csv")
O = pd.DataFrame(rows).sort_values("train_t", ascending=False); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/improve_dipbook.csv", index=False)
best = O.iloc[0]; print("chosen on train:", best.rule, best.verdict)
