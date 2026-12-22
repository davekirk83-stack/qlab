"""Doc 437 - when an oil shock met rising interest rates before: what gold and oil did, and what happened when it ended. Rules fixed before the run.
DATA monthly: gold (datahub.io, monthly averages from 1833; free market from 1971), West Texas crude (FRED WTISPLC, 1946-), Fed funds (FEDFUNDS, 1954-),
 consumer prices (CPIAUCSL). Monthly averages, so turning points are blunt by a few weeks.
PART A  NAMED EPISODES  shock start -> oil's peak month: 1973-10 -> 1974-01 (embargo); 1978-12 -> 1980-04 (Iran); 1990-07 -> 1990-10 (Kuwait);
        2021-12 -> 2022-06 (Ukraine); 2026-01 -> latest (Gulf). For each: oil and gold over the shock, Fed funds at start / peak / 12 months on, and gold and
        oil over the 6 and 12 months AFTER oil's peak.
PART B  ALL MONTHS 1971-2026 (no hand-picked dates)  STATE "oil shock with tightening" = oil up more than 30% on six months before AND Fed funds higher
        than six months before. Gold over the next 6 and 12 months v all months. STATE "shock over" = the first month oil is 20% or more below its high
        of the previous 12 months, having been in the shock state within that year. Gold and oil over the next 6 and 12 months v all months.
        Counted by separate episodes (months less than 12 apart are one episode), because five wars are five observations, not sixty months.
A read for the story layer (doc 433), not a trading rule: no pass mark."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna().resample("MS").mean()
g = pd.read_csv("data_risk/gold_monthly_datahub.csv"); g = pd.Series(g.Price.values, index=pd.to_datetime(g.Date + "-01")); o = fred("WTISPLC"); ff = fred("FEDFUNDS"); cpi = fred("CPIAUCSL")
D = pd.DataFrame({"gold": g, "oil": o, "ff": ff, "cpi": cpi}).loc["1971-01":].dropna(subset=["gold", "oil"]); print("data to", D.index[-1].date(), "| gold", D.gold.iloc[-1], "oil", round(D.oil.iloc[-1], 1), "Fed funds", D.ff.dropna().iloc[-1])
ch = lambda s, a, b: 100 * (s.get(b, np.nan) / s.get(a, np.nan) - 1)
print("== A named episodes")
for nm, a, p in (("1973 embargo", "1973-10", "1974-01"), ("1979 Iran", "1978-12", "1980-04"), ("1990 Kuwait", "1990-07", "1990-10"), ("2022 Ukraine", "2021-12", "2022-06"), ("2026 Gulf", "2026-01", str(D.index[-1])[:7])):
    a, p = pd.Timestamp(a + "-01"), pd.Timestamp(p + "-01"); p6, p12 = p + pd.DateOffset(months=6), p + pd.DateOffset(months=12)
    print(f"  {nm:13s} shock {str(a)[:7]}->{str(p)[:7]}: oil {ch(D.oil,a,p):+5.0f}% gold {ch(D.gold,a,p):+5.0f}% | Fed funds {D.ff.get(a,np.nan):.1f} -> {D.ff.get(p,np.nan):.1f} -> {D.ff.get(p12,np.nan):.1f} (12m on) | after oil's peak: oil 6m {ch(D.oil,p,p6):+5.0f}% 12m {ch(D.oil,p,p12):+5.0f}%; gold 6m {ch(D.gold,p,p6):+5.0f}% 12m {ch(D.gold,p,p12):+5.0f}%")
print("== B all months")
f6g, f12g, f6o, f12o = D.gold.shift(-6) / D.gold - 1, D.gold.shift(-12) / D.gold - 1, D.oil.shift(-6) / D.oil - 1, D.oil.shift(-12) / D.oil - 1
shock = (D.oil / D.oil.shift(6) - 1 > 0.30) & (D.ff > D.ff.shift(6)); ease = (D.oil / D.oil.shift(6) - 1 > 0.30) & (D.ff <= D.ff.shift(6))
def eps(m):
    idx = m[m].index; out = []; last = None
    for d in idx:
        if last is None or (d - last).days > 366: out.append(d)
        last = d
    return out
def rep(lab, m, first_only=False):
    idx = eps(m) if first_only else m[m].index; e = eps(m)
    print(f"  {lab:54s} months {int(m.sum()):3d} episodes {len(e):2d} ({', '.join(str(x)[:7] for x in e)})")
    for nm, f in (("gold next 6m", f6g), ("gold next 12m", f12g), ("oil next 6m", f6o), ("oil next 12m", f12o)):
        x = f.reindex(e).dropna(); print(f"      from each episode's first month: {nm:13s} avg {100*x.mean():+6.1f}% median {100*x.median():+6.1f}% up {int((x>0).sum())}/{len(x)}   (all months {100*f.mean():+.1f}%)   each: {[round(100*v) for v in x.values]}")
rep("oil up 30%+ in 6 months AND Fed funds rising", shock); rep("oil up 30%+ in 6 months AND Fed funds flat or falling", ease)
hi = D.oil.rolling(12).max(); recent = shock.rolling(12).max().fillna(0).astype(bool); over = (D.oil <= 0.8 * hi) & recent; rep("shock over: oil 20% off its 12-month high after a shock", over)
print(f"  now: oil 6-month change {100*(D.oil.iloc[-1]/D.oil.iloc[-7]-1):+.0f}%, Fed funds v 6 months ago {D.ff.dropna().iloc[-1]-D.ff.dropna().iloc[-7]:+.2f}; in shock state {bool(shock.iloc[-1])}; oil v 12-month high {100*(D.oil.iloc[-1]/hi.iloc[-1]-1):+.0f}%")
