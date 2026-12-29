"""Doc 518 - the one clean split of the opening-range map (first-candle BODY) judged on markets it was not found on.
Found on QQQ (src/research/map_orb_days.py): candles whose body is under 30% of their range lose (-0.145R, both periods); the fuller the body the better
(over 85%: +0.385R). FROZEN before this run: take the published trade only when the first 5-minute candle's body is at least 30% of its range (TAKE30);
also reported, the stricter 60% (TAKE60). Same trade, stop, exit as the map. Costs per side: SPY 0.5bp (IG US 500 about 0.4-0.6 pt), IWM 1.5bp (IG Russell),
TQQQ as QQQ x3 for information. Unseen markets: SPY, IWM (and any other 1-minute file present). Result in bp of price a trade and in R."""
import sys, glob, os, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
COST = {"SPY": 0.5e-4, "IWM": 1.5e-4, "QQQ": 0.87e-4, "TQQQ": 2.6e-4}
def trades(sym):
    d = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59"); c_ = COST.get(sym, 1e-4); rows = []
    for day, g in d.groupby(d.index.date):
        if len(g) < 300 or g.index[0].strftime("%H:%M") != "09:30": continue
        f = g.iloc[:5]
        if f.index[-1].strftime("%H:%M") != "09:34": continue
        o, h, l, c = f.open.iloc[0], f.high.max(), f.low.min(), f.close.iloc[-1]; r = g.iloc[5:]; e = r.open.iloc[0]; R = h - l
        if R <= 0 or c == o: continue
        sd = 1 if c > o else -1; stop = l if sd > 0 else h; risk = abs(e - stop)
        if risk <= 0: continue
        hit = (r.low <= stop) if sd > 0 else (r.high >= stop)
        if hit.any(): b = r[hit].iloc[0]; x = min(stop, b.open) if sd > 0 else max(stop, b.open)
        else: x = r.close.iloc[-1]
        pnl = sd * (x - e) - 2 * c_ * e; rows.append(dict(day=pd.Timestamp(day), R=pnl / risk, bp=pnl / e * 1e4, body=abs(c - o) / R, sd=sd))
    return pd.DataFrame(rows).set_index("day")
def ln(g): 
    a = g[g.index < "2023"]; b = g[g.index >= "2023"]; m = g.bp.resample("ME").sum(); t = m.mean() / m.std() * len(m) ** .5 if len(m) > 3 and m.std() > 0 else 0
    return f"{len(g):5d} | {g.bp.mean():+5.2f}bp ({g.R.mean():+.3f}R) won {(g.R > 0).mean():3.0%} | sum {g.bp.sum() / 100:+6.1f}% | monthly t {t:+.1f} | to 2022 {a.bp.mean():+5.2f}bp | 2023-26 {b.bp.mean():+5.2f}bp (n {len(b)}) | years up {(g.bp.groupby(g.index.year).sum() > 0).sum()}/{g.index.year.nunique()}"
for f in sorted(glob.glob("data_alpaca/*_1m.csv.gz")):
    s = os.path.basename(f).split("_")[0]; T = trades(s); print(f"\n{s}  {T.index[0].date()} to {T.index[-1].date()}" + ("   (the market it was found on)" if s == "QQQ" else "   UNSEEN"))
    for lab, m in (("every non-doji day (published)", T.body >= 0.05), ("body under 30% (skipped)", (T.body >= 0.05) & (T.body < 0.3)), ("TAKE30: body 30% or more", T.body >= 0.3), ("TAKE60: body 60% or more", T.body >= 0.6), ("body over 85%", T.body > 0.85)):
        print(f"  {lab:32s} {ln(T[m])}")
