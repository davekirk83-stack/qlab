"""Doc 518 - MAP (no rule): on which days does the first 5-minute candle call the day? (work-list line 2)
RECORD FIRST: the opening-range breakout of Zarattini and Aziz was already built as published and calibrated (doc 288: engine 29.7% a year against the
paper's 33.2% on QQQ Jan 2016-Feb 2023) and at IG costs made +0.12R a trade 2016-22 and +0.04 to +0.08R on 2023-26: weak, faded after publication.
So the open question is not "does it work" but "is the edge concentrated somewhere a trader could see at 09:35".
TRADE (as published, no target since the 10R target is rarely hit): QQQ 1-minute bars (Alpaca SIP, 2016-2026). First 5-minute candle 09:30-09:35 New York.
Up candle = buy the 09:35 open, down = sell; skip a doji (body under 5% of its range). Stop at the candle's other end (checked on 1-minute bars; gaps
filled at the bar's open). Exit 15:59 close. Cost: IG US Tech 100 about 0.87bp a side. Result in R (risk = entry to stop) and in bp of price.
CONTROLS: (a) same day, same stop distance, direction by coin flip; (b) direction of the overnight gap instead of the candle.
SPLITS, all known at 09:35: candle range against the 14-day average first-candle range; body share of range; gap from yesterday's close (size, and with or
against the candle); first-candle volume against its 14-day average; daily trend (close above the 50-day average, prior day); yesterday's range
(narrow NR7 / wide); day of week; VIX level (prior close) against its 1-year median; 4-hour range live / narrow (scanner on US Tech 100, last completed bar).
Periods: 2016-22 (paper's years) and 2023-26 (after publication)."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S
d = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59"); COST = 0.87e-4
rows = []; rng = np.random.default_rng(7)
for day, g in d.groupby(d.index.date):
    if len(g) < 300 or g.index[0].strftime("%H:%M") != "09:30": continue
    f = g.iloc[:5]
    if f.index[-1].strftime("%H:%M") != "09:34": continue
    o, h, l, c = f.open.iloc[0], f.high.max(), f.low.min(), f.close.iloc[-1]; r = g.iloc[5:]; e = r.open.iloc[0]; R = h - l
    if R <= 0: continue
    def run(sd, stop):
        risk = abs(e - stop)
        if risk <= 0: return np.nan, np.nan
        hit = (r.low <= stop) if sd > 0 else (r.high >= stop)
        if hit.any(): b = r[hit].iloc[0]; x = min(stop, b.open) if sd > 0 else max(stop, b.open)
        else: x = r.close.iloc[-1]
        pnl = sd * (x - e) - 2 * COST * e; return pnl / risk, pnl / e * 1e4
    sd = 1 if c > o else -1; doji = abs(c - o) < 0.05 * R; a = run(sd, l if sd > 0 else h); cf = 1 if rng.random() < 0.5 else -1; dist = abs(e - (l if sd > 0 else h)); b = run(cf, e - cf * dist)
    rows.append(dict(day=pd.Timestamp(day), sd=sd, doji=doji, R=a[0], bp=a[1], cR=b[0], cbp=b[1], rng=R, body=abs(c - o) / R, o=o, e=e, vol=f.vol.sum(), hi=g.high.max(), lo=g.low.min(), close=g.close.iloc[-1], dayret=(g.close.iloc[-1] / e - 1) * 1e4, risk=dist / e * 1e4))
T = pd.DataFrame(rows).set_index("day"); pc = T.close.shift(1); T["gap"] = (T.o / pc - 1) * 1e4; T["gapwith"] = np.sign(T.gap) == T.sd; T["rr"] = T.rng / T.rng.shift(1).rolling(14).mean(); T["vr"] = T.vol / T.vol.shift(1).rolling(14).mean()
T["up50"] = (pc > T.close.shift(1).rolling(50).mean()); dr = (T.hi - T.lo).shift(1); T["nr7"] = dr <= dr.rolling(7).min(); T["wide"] = dr >= dr.rolling(20).quantile(0.8); T["dow"] = T.index.dayofweek
v = pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]; v = pd.to_numeric(v, errors="coerce").dropna(); T["vix"] = v.shift(1).reindex(T.index, method="ffill"); T["vixhi"] = T.vix > v.rolling(252).median().shift(1).reindex(T.index, method="ffill")
try:
    from map_break_confirmation_speed import m15
    q = m15("USATECHIDXUSD"); d4 = q.resample("4h").agg(S.AGG).dropna(); cl, cur, X = S.walk(d4); n = len(d4); W = np.full(n, np.nan)
    for r_ in cl + ([cur] if cur else []): W[r_["det"]:r_.get("end", n)] = (r_["RH"] - r_["RL"]) / X["A"][r_["det"]]
    st = pd.Series(W, index=d4.index + pd.Timedelta(hours=4)); tt = (T.index + pd.Timedelta(hours=14, minutes=35)).tz_localize("UTC"); ix = st.index.searchsorted(tt, side="right") - 1; T["rw"] = np.where(ix >= 0, st.values[np.clip(ix, 0, None)], np.nan); T.loc[T.index < "2020-03-01", "rw"] = np.nan; T["has_scan"] = T.index >= "2020-03-01"
except Exception as ex: print("scanner tag skipped:", str(ex)[:100]); T["rw"] = np.nan; T["has_scan"] = False
T = T[~T.doji & T.R.notna() & T.rr.notna()]; T.to_csv("runs/research/maps/orb_days.csv"); P1 = T.index < "2023-01-01"
def ln(g): return f"{len(g):5d} days | {g.R.mean():+.3f}R ({g.bp.mean():+5.1f}bp) won {(g.R > 0).mean():3.0%} | 2016-22 {g[P1[T.index.get_indexer(g.index)]].R.mean():+.3f}R | 2023-26 {g[~P1[T.index.get_indexer(g.index)]].R.mean():+.3f}R ({g[~P1[T.index.get_indexer(g.index)]].bp.mean():+5.1f}bp, n {(~P1[T.index.get_indexer(g.index)]).sum()}) | coin flip {g.cR.mean():+.3f}R" if len(g) >= 40 else f"{len(g):5d} (too few)"
print(f"QQQ opening-range trade as published, after IG cost, {T.index[0].date()} to {T.index[-1].date()}. Average risk {T.risk.mean():.0f}bp of price; cost is {2 * COST * 1e4 / T.risk.mean():.2f}R a trade.")
print(f"  ALL                               {ln(T)}"); print("  by year (R total): " + ", ".join(f"{y}:{x:+.0f}" for y, x in T.R.groupby(T.index.year).sum().items()))
gd = T.copy(); gd["gsd"] = np.sign(gd.gap).replace(0, 1); print(f"  candle agrees with the gap        {ln(T[T.gapwith])}\n  candle against the gap            {ln(T[~T.gapwith])}")
def cut(col, edges, labs, title):
    print(f"\n{title}"); b = pd.cut(T[col], edges, labels=labs); [print(f"  {l:33s} {ln(T[b == l])}") for l in labs]
inf = np.inf
cut("rr", [-inf, 0.6, 0.9, 1.3, 2, inf], ["small candle (<0.6x usual)", "0.6-0.9x", "0.9-1.3x", "1.3-2x", "big candle (>2x)"], "SIZE of the first candle against its 14-day average")
cut("body", [-inf, 0.3, 0.6, 0.85, inf], ["body under 30% of range", "30-60%", "60-85%", "closed at its end (>85%)"], "BODY of the first candle")
T["ag"] = T.gap.abs(); cut("ag", [-inf, 15, 40, 80, inf], ["gap under 15bp", "15-40bp", "40-80bp", "gap over 80bp"], "OVERNIGHT GAP size")
cut("vr", [-inf, 0.7, 1.0, 1.5, inf], ["volume under 0.7x usual", "0.7-1x", "1-1.5x", "over 1.5x"], "VOLUME of the first candle against its 14-day average")
cut("vix", [-inf, 14, 18, 24, inf], ["VIX under 14", "14-18", "18-24", "VIX over 24"], "VIX (prior close)")
print("\nCONTEXT")
for lab, m in (("daily uptrend, long", T.up50 & (T.sd > 0)), ("daily uptrend, short", T.up50 & (T.sd < 0)), ("daily downtrend, long", ~T.up50 & (T.sd > 0)), ("daily downtrend, short", ~T.up50 & (T.sd < 0)), ("after a narrow day (NR7)", T.nr7), ("after a wide day (top fifth)", T.wide),
               ("Mon", T.dow == 0), ("Tue", T.dow == 1), ("Wed", T.dow == 2), ("Thu", T.dow == 3), ("Fri", T.dow == 4),
               ("2020-26: 4-hour range live, narrow", T.has_scan & (T.rw < 6)), ("2020-26: range live, wide", T.has_scan & (T.rw >= 6)), ("2020-26: no range live", T.has_scan & T.rw.isna())):
    print(f"  {lab:33s} {ln(T[m])}")
print("\nCOMBINATIONS named before looking")
for lab, m in (("big candle + agrees with gap", (T.rr > 1.3) & T.gapwith), ("big candle + high volume", (T.rr > 1.3) & (T.vr > 1.5)), ("VIX over 18 + candle closed at end", (T.vix > 18) & (T.body > 0.6)), ("small candle, low VIX", (T.rr < 0.9) & (T.vix < 16))):
    print(f"  {lab:33s} {ln(T[m])}")
