"""Doc 330 part 2 - the standing event check (DK 4 Dec 11:36: "test each strategy for whether it does, or does not, improve its returns for missing high
volatility events"), applied to the three TradingView strategies. Events: US CPI days (data_cpi_dates.txt), FOMC statement days (src/fomc.py, from 2018),
payrolls (first Friday of the month). A trade is tagged with an event if that day falls between its entry day and exit day inclusive (intraday strategies: the trade's day).
Reported: mean on event trades vs the rest, and the whole result with event trades removed. No rule is adopted from this run: a sit-out is only proposed if the
event trades are worse in BOTH halves of the history."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src"); import fomc
src = open("src/research/tv_strategies.py").read()
cpi = set(pd.to_datetime(open("data_cpi_dates.txt").read().split()).date); fo = set(pd.DatetimeIndex(fomc.FOMC).date)
allf = pd.date_range("2016-01-01", "2026-12-31", freq="B"); nfp = set(d.date() for d in allf if d.dayofweek == 4 and d.day <= 7)
EV = {"CPI": cpi, "FOMC": fo, "Payrolls": nfp, "Any": cpi | fo | nfp}
def report(T, name, half):
    T = pd.DataFrame(T, columns=["d0", "d1", "bp"]); print(f"\n=== {name}: trades {len(T)} mean {T.bp.mean():+.2f}bp sum {T.bp.sum():+.0f}")
    for ev, S in EV.items():
        hit = np.array([any((a <= x <= b) for x in S if a <= x <= b) if (b - a).days <= 10 else False for a, b in zip(T.d0, T.d1)])
        e, o = T[hit], T[~hit]; h1 = T.d0 < half; t = (e.bp.mean() - o.bp.mean()) / np.sqrt(e.bp.var() / max(len(e), 1) + o.bp.var() / max(len(o), 1)) if len(e) > 5 else np.nan
        print(f"  {ev:8s}: event trades n {len(e):5d} mean {e.bp.mean():+7.2f} | others n {len(o):5d} mean {o.bp.mean():+7.2f} | diff t {t:+.2f} | without them: sum {o.bp.sum():+.0f} (was {T.bp.sum():+.0f})"
              f" | first half event {T[hit & h1].bp.mean():+.2f} vs {T[~hit & h1].bp.mean():+.2f}, second half {T[hit & ~h1].bp.mean():+.2f} vs {T[~hit & ~h1].bp.mean():+.2f}")
# A with entry and exit days
a = src.index("q = pd.concat"); b = src.index("A = verdict(")
exec(src[a:b].replace("TA.append((g.index[0], (res / e - 1) * 1e4 - 1.5 - 1.9 * nights))", "TA.append((d0, D[i], (res / e - 1) * 1e4 - 1.5 - 1.9 * nights))"))
report(TA, "A. TASC One Percent A Week (QQQ)", pd.Timestamp("2021-07-01").date())
a = src.index("d = pd.concat"); b = src.index('verdict(TB'); exec(src[a:b].replace("TB.append((g.index[0], s * (res / e - 1) * 1e4 - 1.5))", "TB.append((day, day, s * (res / e - 1) * 1e4 - 1.5))"))
report(TB, "B. ICT 10AM First FVG", pd.Timestamp("2023-07-01").date())
a = src.index("O, H, L, C = d.open.values, d.high.values"); b = src.index('verdict(TC'); nyd = np.array(d.index.tz_convert("America/New_York").date)
exec(src[a:b].replace("TC.append((d.index[i + 1], (res / e - 1) * 1e4 - 1.5))", "TC.append((nyd[i + 1], nyd[j], (res / e - 1) * 1e4 - 1.5))"))
report(TC, "C. Momentum Sequence", pd.Timestamp("2023-07-01").date())
