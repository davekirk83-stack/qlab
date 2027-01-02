"""Paper ledger (no orders): sector intramonth momentum cycle (Quantpedia 17 Aug 2026; Nathan, Suominen, Tasa 2026). Doc 562, register 020.
Nine sector SPDRs ranked at each month-end by trailing 252-day return; winners = top 3, losers = bottom 3.
Leg 1: long winners / short losers over the first trading day. Leg 2: the reverse over days 2 and 3. Leg 3: long winners / short losers from the close of
D-10 to the close of D-5. 1bp a side charged at each change. Forward record from 1 Jan 2027; judged at 12 months against +3 to +4.5% a year (legs 1+2 carry it)."""
import os, sys, numpy as np, pandas as pd, yfinance as yf
OUT = "runs/sector_month_paper"; os.makedirs(OUT, exist_ok=True); S = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
d = yf.download(S, period="3y", auto_adjust=True, progress=False)["Close"].dropna()
if len(d) < 300: sys.exit("no data")
R = d.pct_change(); idx = d.index; per = idx.to_period("M"); g = pd.Series(np.arange(len(idx)), index=idx).groupby(per)
dp = g.cumcount() + 1; dm = dp - g.transform("count") - 1; mom = d / d.shift(252) - 1; me = idx[(dm == -1).values]
me = me[:-1] if idx[-1].to_period("M") == pd.Timestamp.utcnow().tz_localize(None).to_period("M") and dm.iloc[-1] == -1 and idx[-1].day < 25 else me   # the current month's last bar so far is not a month-end
rows = []
for t in idx[idx >= "2027-01-01"]:
    pm = me[me < t]
    if not len(pm): continue
    m = mom.loc[pm[-1]].dropna().sort_values()
    if len(m) < 6: continue
    win, los = list(m.index[-3:]), list(m.index[:3]); spr = R.loc[t, win].mean() - R.loc[t, los].mean(); k = dp[t]; q = dm[t]; leg = ""; r = 0.0
    done = t.to_period("M") < idx[-1].to_period("M")      # D-minus counts are only final once the month is complete
    if k == 1: leg, r = "L1", spr - 0.0004
    elif k in (2, 3): leg, r = "L2", -spr - (0.0004 if k == 2 else 0)
    elif done and -10 < q <= -5: leg, r = "L3", spr - (0.0004 if q == -9 else 0)
    if leg: rows.append(dict(date=str(t.date()), leg=leg, winners=" ".join(win), losers=" ".join(los), ret_pct=round(r * 100, 3)))
L = pd.DataFrame(rows); L.to_csv(f"{OUT}/ledger.csv", index=False)
m = mom.loc[me[-1]].dropna().sort_values(); print("ranking at", me[-1].date(), "winners", list(m.index[-3:]), "losers", list(m.index[:3])); print(L.tail(8).to_string(index=False) if len(L) else "no rows yet")
