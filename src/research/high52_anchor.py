"""376 52-WEEK-HIGH ANCHORING (George & Hwang 2004), S&P 500 shares, share account held months.  RULES AND PASS MARKS FIXED BEFORE THE RUN.

WHY (written before testing): investors judge whether a share is "expensive" or "cheap" against its 52-week high, not against what it is worth.
A share close to its high gets good news but holders and buyers anchor on the old high, so they under-react and resist paying up: the price
creeps toward the news instead of jumping. A share far below its high gets dumped on bad news by holders who will not sell at a loss until forced.
So nearness to the 52-week high should predict the next 3-12 months. Who is "forced": nobody; it is a behavioural reaction speed, held for months.
Known risk: it may only be ordinary momentum in disguise, so ordinary 12-1 momentum is run beside it as the control.

RULES
  Universe: S&P 500 members on the formation date (data_stocks_sp500_membership.csv, point-in-time) with a daily price file in data_stocks/ (US names).
  Formation: last trading day of each month, from 2006-01 (needs 252 days of history). nearness = close / max(close over the last 252 trading days).
  MOM control: 12-1 return = close(t-21)/close(t-252) - 1.
  Portfolios: TOP decile of nearness (closest to high), BOTTOM decile, equal weight, vs the equal-weight universe. Forward return = close(t+H)/close(t) - 1,
  H = 126 trading days (primary), also 63 and 252. Non-overlapping t-stats use every 6th month (H=126).
  Costs: 20bp round trip per position, once per hold (monthly overlapping books turn over 1/6 a month).
  TRAIN formation 2006-01..2015-12, TEST 2016-01..2026-06 (so the 126-day window ends before the price data ends). Bear check: 2008, 2022 reported.
  Survivorship caveat: names that were delisted may be missing from data_stocks; the effect is on the level, much less on top-vs-universe.
PASS MARKS (verdict on TEST only):
  M1 money: TOP decile mean forward 126d return > 0 net of cost in TRAIN and TEST and both TEST halves (2016-2020 / 2021-2026).
  M2 specific: TOP minus universe mean > 0 in TRAIN and TEST and in >= 60% of calendar years; AND TOP-nearness beats TOP-momentum in TEST OR is positive after removing the momentum names (TOP nearness not in TOP momentum decile).
  M3 info only: non-overlapping t on TOP minus universe in TEST.
Calendar check: excess by formation month, descriptive.
"""
import os, numpy as np, pandas as pd
mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
cl = {}
for t in sorted(set(mem.ticker)):
    f = f"data_stocks/{t}.csv.gz"
    if os.path.exists(f):
        d = pd.read_csv(f, index_col=0, parse_dates=True); cl[t] = d.Close[~d.index.duplicated()]
C = pd.DataFrame(cl).sort_index(); C = C[C.index >= "2004-06-01"]
print("stocks with prices", C.shape[1], "of", mem.ticker.nunique(), "| last date", C.index[-1].date())
hi = C.rolling(252, min_periods=240).max(); near = C / hi; mom = C.shift(21) / C.shift(252) - 1
eom = C.groupby([C.index.year, C.index.month]).tail(1).index
ismem = {}
def members(d):
    m = mem[(mem.s <= d) & (mem.e.isna() | (mem.e >= d))].ticker
    return [t for t in m if t in C.columns]
rows = []
for d in eom:
    if d < pd.Timestamp("2006-01-01"): continue
    i = C.index.get_loc(d)
    ms = members(d); n = near.loc[d, ms].dropna(); mo = mom.loc[d, ms].dropna()
    if len(n) < 200: continue
    r = {"d": d, "n": len(n)}
    for H in (63, 126, 252):
        if i + H >= len(C): r[f"fr{H}"] = np.nan; continue
        fr = (C.iloc[i + H] / C.iloc[i] - 1).reindex(n.index).dropna() * 100  # percent; delisted before d+H -> missing (survivorship)
        k = max(len(n) // 10, 5)
        top = n.sort_values().index[-k:]; bot = n.sort_values().index[:k]
        mtop = mo.sort_values().index[-k:]
        topx = [t for t in top if t not in set(mtop)]
        r.update({f"uni{H}": fr.mean(), f"top{H}": fr.reindex(top).mean(), f"bot{H}": fr.reindex(bot).mean(), f"mom{H}": fr.reindex(mtop).mean(), f"topx{H}": fr.reindex(topx).mean()})
    rows.append(r)
B = pd.DataFrame(rows).set_index("d"); B.to_csv("runs/research/high52_376_periods.csv")
COST = 0.20  # percent round trip
def rep(H, lo, hi_, lab):
    x = B[(B.index >= lo) & (B.index < hi_)].dropna(subset=[f"top{H}"])
    if len(x) == 0: return
    ex = x[f"top{H}"] - x[f"uni{H}"]; no = ex.iloc[::max(H // 21, 1)]
    t = no.mean() / no.std() * np.sqrt(len(no)) if len(no) > 2 else float("nan")
    print(f"H={H:3d} {lab:6s} months {len(x):3d} | TOP {x[f'top{H}'].mean():+6.2f}% (net {x[f'top{H}'].mean()-COST:+6.2f}) UNI {x[f'uni{H}'].mean():+6.2f}% BOT {x[f'bot{H}'].mean():+6.2f}% MOM-TOP {x[f'mom{H}'].mean():+6.2f}% TOP-not-MOM {x[f'topx{H}'].mean():+6.2f}% | TOP-UNI {ex.mean():+5.2f} (nonoverlap t {t:5.2f}, n {len(no)}) TOP-MOMTOP {(x[f'top{H}']-x[f'mom{H}']).mean():+5.2f}")
P = {"TRAIN": ("2006-01-01", "2016-01-01"), "TEST": ("2016-01-01", "2027-01-01"), "TESTa": ("2016-01-01", "2021-01-01"), "TESTb": ("2021-01-01", "2027-01-01"), "2008": ("2008-01-01", "2009-01-01"), "2022": ("2022-01-01", "2023-01-01")}
for H in (126, 63, 252):
    for lab, (a, b) in P.items(): rep(H, pd.Timestamp(a), pd.Timestamp(b), lab)
    print()
x = B.dropna(subset=["top126"]); x = x.assign(ex=x.top126 - x.uni126, y=x.index.year, m=x.index.month)
yy = x.groupby("y").ex.mean(); print("TOP-UNI by formation year (126d):\n", yy.round(1).to_string()); print("years positive:", int((yy > 0).sum()), "of", len(yy), "| TEST years positive:", int((yy[yy.index >= 2016] > 0).sum()), "of", int((yy.index >= 2016).sum()))
print("by formation month (TRAIN / TEST mean TOP-UNI):"); print(pd.DataFrame({"TRAIN": x[x.index < "2016"].groupby("m").ex.mean(), "TEST": x[x.index >= "2016"].groupby("m").ex.mean()}).round(1).T.to_string())
