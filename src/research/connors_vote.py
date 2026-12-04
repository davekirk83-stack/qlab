"""Doc 337 - Connors stack in the form IG can actually trade on a ~GBP 380 pot. Doc 313 tested 10 sleeves at 0.25x each; IG's minimum stake on a
US index is about 0.7x the pot, so separate sleeves cannot be held. TRADEABLE FORM: one position per market, held whenever at least K of the five
published sleeves (Double 7s, Cumulative RSI2, 3-Day High/Low, R3, Turnaround Tuesday; rules unchanged from published_daily_index.py) are in a trade.
K = 1 and K = 2 both reported; size 1x per market (scale 0.7 for the minimum stake). Costs: 1bp spread per exit, 1.9bp funding per night held.
Entry/exit at the close, as doc 313.
REPORT (DK 4 Dec: did it make money first; proof second): per market and K: CAGR, worst drawdown, years up, Sharpe, share of days held, for
train 2000-15 and hold-out 2016-Nov 2026. Fixed before the run: it goes to IG DEMO if the hold-out AND the train both made money with worst drawdown
no worse than -25% at 1x; the K with the better TRAIN Sharpe is the one built (no picking on the hold-out)."""
import sys, numpy as np, pandas as pd
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); return d[d.high > d.low]
def st(s):
    if len(s) == 0 or s.std() == 0: return dict(cagr=0, dd=0, sh=0, yp=0, yn=0)
    eq = (1 + s).cumprod(); y = s.groupby(s.index.year).apply(lambda x: (1 + x).prod() - 1)
    return dict(cagr=(eq.iloc[-1] ** (252 / len(s)) - 1) * 100, dd=(eq / eq.cummax() - 1).min() * 100, sh=s.mean() / s.std() * np.sqrt(252), yp=int((y > 0).sum()), yn=len(y))
rows = []; keep = {}
for nm in ("NDX", "SPX"):
    d = load(nm); c = d.close; r = c.pct_change().fillna(0.0); cnt = pd.Series(0, index=d.index)
    for s, (e, x) in strategies(d).items():
        if s.startswith("IBS"): continue
        for _, row in trades(c, e.fillna(False), x).iterrows():
            i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1); cnt.iloc[i + 1:j + 1] += 1
    for K in (1, 2):
        held = cnt >= K; ret = held * r - held * FUND; ex = held & ~held.shift(-1, fill_value=False); ret = ret - ex * SPREAD; keep[(nm, K)] = ret
        for lab, a, b in (("train 2000-15", "2000", "2015"), ("hold-out 2016-26", "2016", "2026")):
            z = ret[a:b]; m = st(z); rows.append(dict(market=nm, K=K, period=lab, held=round(held[a:b].mean() * 100), trades=int(ex[a:b].sum()), **{k: round(v, 2) for k, v in m.items()}))
        y = ret["2016":].groupby(ret["2016":].index.year).apply(lambda x: (1 + x).prod() - 1); print(nm, "K", K, "by year %:", (y * 100).round(1).to_dict())
out = pd.DataFrame(rows); print(out.to_string(index=False)); out.to_csv("runs/research/connors_vote.csv", index=False)
for nm in ("NDX", "SPX"):
    for K in (1, 2): keep[(nm, K)].to_csv(f"runs/research/connors_vote_{nm}_K{K}.csv")
