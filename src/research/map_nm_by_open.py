"""Doc 519 - MAP (no rule): the live noise-momentum book's own days, split by how decisively the first five minutes moved.
Doc 518: on the Nasdaq, when 09:30-09:35 went nowhere its direction says nothing about the day; about half of that opening-range trade is the bet noise
momentum already holds. Question: do noise momentum's losses sit on "went nowhere" opens? If so that is a stand-aside rule for a live book.
BOOK: the engine's own code (src/engine/strategies/noise_momo.py, band + VWAP stop, 100% notional, flat at the close), QQQ 1-minute (Alpaca), IG cost 0.87bp.
CALIBRATION FIRST: must match doc 288 (10.9% a year, Sharpe 1.25, 2016 - Nov 2026).
TAGS known by 09:35 (the book's first decision is at 10:00): strength = |09:34 close - 09:30 open| / 14-day average first-candle high-low range;
body = the same move / that candle's own range; direction of the first five minutes; and at the day's FIRST trade, whether it agrees with that direction.
Daily result in bp of equity. Periods 2016-22 and 2023-26. Days the book does not trade count as zero where stated."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src/engine"); sys.path.insert(0, "src/engine/strategies")
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True); P = precompute(x)
R = Engine(x, Instrument("QQQ", "XNYS", spread_bp=0.87), NoiseMomo(P, stop="vwap", sizing="base"), 100000, 4.0).run(); T, cv = R["trades"], R["curve"]
d = cv.resample("1D").last().dropna(); dr = d.pct_change().dropna(); yrs = (d.index[-1] - d.index[0]).days / 365.25
print(f"CALIBRATION: CAGR {(d.iloc[-1] / d.iloc[0]) ** (1 / yrs) - 1:+.1%}, Sharpe {dr.mean() / dr.std() * math.sqrt(252):.2f}, worst fall {(d / d.cummax() - 1).min():.1%}, trades {len(T)}  (doc 288: 10.9%, 1.25, -9.9%)")
T.to_csv("runs/research/maps/nm_by_open_trades.csv"); print("trade columns:", list(T.columns)[:14])
ny = x.tz_convert("America/New_York").between_time("09:30", "09:34"); g = ny.groupby(ny.index.normalize().tz_localize(None)); F = pd.DataFrame(dict(o=g.open.first(), c=g.close.last(), h=g.high.max(), l=g.low.min(), n=g.close.count())); F = F[F.n >= 4]
F["rng"] = F.h - F.l; F["usual"] = F.rng.shift(1).rolling(14).mean(); F["strength"] = (F.c - F.o).abs() / F.usual; F["body"] = (F.c - F.o).abs() / F.rng.replace(0, np.nan); F["dir"] = np.sign(F.c - F.o)
D = pd.DataFrame(dict(ret=dr * 1e4)); D.index = D.index.tz_localize(None).normalize() if D.index.tz is not None else D.index.normalize(); D = D.join(F[["strength", "body", "dir"]], how="inner").dropna()
tcol = [c for c in T.columns if "entry" in c.lower() and "t" in c.lower()] or [T.columns[0]]; et = pd.to_datetime(T[tcol[0]], utc=True).dt.tz_convert("America/New_York"); T["day"] = et.dt.normalize().dt.tz_localize(None).values; T["mins"] = (et.dt.hour * 60 + et.dt.minute - 570).values
first = T.sort_values(tcol[0]).groupby("day").first(); D["traded"] = D.index.isin(first.index); D["fside"] = first.side.reindex(D.index) if "side" in first else np.nan; D["fmin"] = first.mins.reindex(D.index); D["agree"] = D.fside == D["dir"]
D.to_csv("runs/research/maps/nm_by_open_days.csv"); P1 = D.index < "2023-01-01"
def ln(m):
    g = D[m]; a = D[m & P1]; b = D[m & ~P1]
    return f"{len(g):5d} days | {g.ret.mean():+5.2f}bp a day, sum {g.ret.sum() / 100:+6.1f}% | up {(g.ret > 0).mean():3.0%} of days | 2016-22 {a.ret.mean():+5.2f}bp (n {len(a)}) | 2023-26 {b.ret.mean():+5.2f}bp (n {len(b)})" if len(g) >= 40 else f"{len(g):5d} (too few)"
tr = D.traded; print(f"\nDays {len(D)}; the book traded on {tr.mean():.0%} of them.\n  ALL DAYS                              {ln(D.ret == D.ret)}\n  days it traded                        {ln(tr)}")
def cut(col, edges, labs, title, base):
    print(f"\n{title}"); b = pd.cut(D[col], edges, labels=labs); [print(f"  {l:37s} {ln(base & (b == l))}") for l in labs]
inf = np.inf
cut("strength", [-inf, 0.15, 0.3, 0.5, 0.8, inf], ["went nowhere (<0.15 of usual range)", "0.15-0.3", "0.3-0.5", "0.5-0.8", "decisive (>0.8)"], "STRENGTH of the first five minutes, days the book traded", tr)
cut("body", [-inf, 0.3, 0.6, 0.85, inf], ["body under 30%", "30-60%", "60-85%", "over 85%"], "BODY share of the first candle, days the book traded", tr)
print("\nShare of days on which the book trades at all, by strength: " + ", ".join(f"{l} {D[pd.cut(D.strength, [-inf, 0.15, 0.3, 0.5, 0.8, inf], labels=list('abcde')) == k].traded.mean():.0%}" for l, k in zip(["nowhere", "0.15-0.3", "0.3-0.5", "0.5-0.8", "decisive"], "abcde")))
print("\nFIRST TRADE OF THE DAY against the first five minutes")
for lab, m in (("first trade agrees with the open", tr & D.agree), ("first trade against the open", tr & ~D.agree & (D["dir"] != 0)), ("agrees + open was decisive (>0.5)", tr & D.agree & (D.strength > 0.5)), ("against + open was decisive (>0.5)", tr & ~D.agree & (D.strength > 0.5)), ("agrees + open went nowhere (<0.3)", tr & D.agree & (D.strength < 0.3)), ("against + open went nowhere (<0.3)", tr & ~D.agree & (D.strength < 0.3)),
               ("first trade at 10:00", tr & (D.fmin <= 31)), ("first trade 10:30-11:30", tr & (D.fmin > 31) & (D.fmin <= 121)), ("first trade after 11:30", tr & (D.fmin > 121))):
    print(f"  {lab:37s} {ln(m)}")
