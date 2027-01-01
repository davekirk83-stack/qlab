"""Checker 548 step 3: minute table. Dukascopy bars are stamped at the bar's START (c1_load.py: the cash-open jump is in the bar stamped 08:00 London in
winter and summer alike). The live job wakes at hh:mm:00 and its orders go ~3 s later, so the STRICT price for a job set to hh:mm is the OPEN of the bar
stamped hh:mm (the price at hh:mm:00); the proposal used the CLOSE of that bar (the price at hh:mm+1:00). Both readings are printed.
bp = price at the time / price at the reference - 1. Buy days want negative, sell days positive; round trip gain = sell mean - buy mean.
t is across DATES (markets and books dealing on one date are averaged first; an order counts once per market-date per action)."""
import pandas as pd, numpy as np, sys
sys.path.insert(0, "runs/research/checker548")
from c1_load import load
from c2_signals import build, daily
TIMES = ["07:30", "07:55", "07:56", "07:57", "07:58", "07:59", "08:00", "08:01", "08:02", "08:03", "08:04", "08:05", "08:06", "08:07", "08:08", "08:09", "08:10", "08:15", "08:30"]
S = build(); S = S[(S.day >= "2020-01-03") & (S.day <= "2026-11-25")]
R = []
for name, sym, df in (("DAX", "DEUIDXEUR", "DAX"), ("FTSE", "GBRIDXGBP", "FTSE")):
    x = load(sym); d = daily(df)
    def at(day, hhmm, strict):
        w = day + pd.Timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[3:]))
        if strict:   # price at hh:mm:00 = open of the bar stamped hh:mm; if that bar is missing, the last close before it (within 10 min)
            if w in x.index: return float(x.open.loc[w])
            i = x.index.searchsorted(w, side="left") - 1
        else:
            i = x.index.searchsorted(w, side="right") - 1
        return float(x.close.iloc[i]) if i >= 0 and (w - x.index[i]).total_seconds() <= 600 else np.nan
    for t in d.index[(d.index >= "2020-01-03") & (d.index <= "2026-11-25")]:
        row = dict(market=name, day=t)
        for tm in TIMES: row["s" + tm] = at(t, tm, True); row["c" + tm] = at(t, tm, False)
        pi = d.index.get_loc(t) - 1; row["prev_ret"] = d.close.iloc[pi] / d.close.iloc[pi - 1] - 1; row["r4"] = d.r4.iloc[pi]
        R.append(row)
P = pd.DataFrame(R); P.to_csv("runs/research/checker548/minute_prices.csv", index=False)
def ms(v):
    v = v.dropna(); n = len(v); return (v.mean(), v.mean() / (v.std() / n ** .5) if n > 3 else np.nan, n, v.std() / n ** .5 if n > 3 else np.nan)
def table(books, label, ref="08:05"):
    O = S[S.book.isin(books)].drop_duplicates(["market", "day", "act"]); M = P.merge(O[["market", "day", "act"]], on=["market", "day"], how="left")
    # a market-date with both a sell and a buy (exit and re-entry the same morning) appears in both sets - it nets to zero in the round trip, as it should
    oth = P.merge(S[S.book.isin(["RSI4", "RSI4L", "TPS"])][["market", "day"]].drop_duplicates().assign(sig=1), on=["market", "day"], how="left"); oth = oth[oth.sig.isna()]
    for pre, rd in (("s", "STRICT: price at hh:mm:00 (bar open) - what a job set to hh:mm deals at"), ("c", "PROPOSAL'S READING: close of the bar stamped hh:mm = price at hh:mm + 1 minute")):
        print(f"\n== {label} | {rd} | against {ref}")
        nb = M[M.act == "BUY"]; ns = M[M.act == "SELL"]
        print(f"   buy market-days {len(nb)} on {nb.day.nunique()} dates; sell market-days {len(ns)} on {ns.day.nunique()} dates; other market-days {len(oth)}")
        print(f"   {'time':6s} {'buy days':>15s} {'sell days':>15s} {'other days':>15s} | {'round trip':>10s} {'t':>5s} | 2020-22 / 2023-26 | DAX / FTSE")
        for tm in TIMES:
            if tm == ref: print(f"   {tm:6s}   (dealing time now)"); continue
            f = lambda X: ((X[pre + tm] / X[pre + ref] - 1) * 1e4).groupby(X.day).mean()
            b, s_, o = ms(f(nb)), ms(f(ns)), ms(f(oth)); rt = s_[0] - b[0]; t = rt / (s_[3] ** 2 + b[3] ** 2) ** .5
            h = [ms(f(ns[(ns.day >= a) & (ns.day <= z)]))[0] - ms(f(nb[(nb.day >= a) & (nb.day <= z)]))[0] for a, z in (("2020", "2022-12-31"), ("2023", "2026-12-31"))]
            mk = [ms(f(ns[ns.market == m]))[0] - ms(f(nb[nb.market == m]))[0] for m in ("DAX", "FTSE")]
            print(f"   {tm:6s} {b[0]:+6.2f} (t {b[1]:+4.1f}) {s_[0]:+6.2f} (t {s_[1]:+4.1f}) {o[0]:+6.2f} (t {o[1]:+4.1f}) | {rt:+9.2f} {t:+5.1f} | {h[0]:+6.2f} / {h[1]:+6.2f} | {mk[0]:+6.2f} / {mk[1]:+6.2f}")
table(["RSI4", "RSI4L"], "DIP BOOKS RSI4 + RSI4L (live on Germany 40 and FTSE)")
table(["TPS"], "TPS ladder (live book, same job): first rungs, later rungs and exits")
