"""Doc 343 - do the live dip books' trend rules throw away the best trades? Doc 342: dip trades taken the day after the VIX curve inverts (VIX >= VIX3M)
made 2.5-5x as much as other dip trades (confirmed on unseen markets). The live dip books (RSI4, RSI4L, TPS; src/ig_daily_books.py) only enter when
(a) the market is above its own 200-day mean and (b) the US 500 is above its 200-day (doc 220). In a panic both are often false.
Simulator: the independent checker's clean one (src/research/dipsim_clean.py), six markets equal weight, as traded (mode A), real costs and funding.
VARIANTS (fixed before the run); "inverted" = the curve was inverted at the PREVIOUS day's close (known before the signal day's close):
  BASE          as live: both trend rules always apply.
  NO-SP-FILTER  rule (b) dropped altogether (own 200-day still applies).
  OVERRIDE-SP   rule (b) waived on inverted days.
  OVERRIDE-BOTH rules (a) and (b) both waived on inverted days.
  NO-RULES      neither trend rule ever (reference).
Periods 2008-15 and 2016-Nov 2026 (VIX3M starts Dec 2007).
PROPOSED FOR THE DEMO BOOKS (never straight to live) only if, for a book, a variant makes more money than BASE in BOTH periods AND its worst drawdown is
no more than 1.25x BASE's in both. REPORT money first: return a year and worst drawdown per book, variant, period."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import dipsim_clean as S
def fred(n): s = pd.read_csv(f"data_macro/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]; return pd.to_numeric(s, errors="coerce").dropna()
ratio = (fred("VIXCLS") / fred("VXVCLS")).dropna(); ratio.index = ratio.index.tz_localize("UTC")
D = {m: S.load(f) for m, f in S.MK.items()}; spx = S.load("SPX"); su = spx.close > spx.ma; rows = []; keep = {}
for book in ("RSI4", "RSI4L", "TPS"):
    for v in ("BASE", "NO-SP-FILTER", "OVERRIDE-SP", "OVERRIDE-BOTH", "NO-RULES"):
        P = {}
        for m, d in D.items():
            inv = (ratio.reindex(d.index).ffill() >= 1.0).shift(1).fillna(False).values; sp = su.reindex(d.index, method="ffill").fillna(False).values; dd_ = d.copy()
            if v == "BASE": reg = sp
            elif v == "NO-SP-FILTER": reg = np.ones(len(d), bool)
            elif v == "OVERRIDE-SP": reg = sp | inv
            elif v == "OVERRIDE-BOTH": reg = sp | inv; dd_.loc[inv, "ma"] = 0.0
            else: reg = np.ones(len(d), bool); dd_["ma"] = 0.0
            P[m] = S.sim(dd_, book, "A", reg)
        s = pd.DataFrame(P).fillna(0.0).mean(axis=1); keep[(book, v)] = s
        for p0, p1 in (("2008", "2015"), ("2016", "2026")):
            cg, dd, sh = S.st(s[p0:p1]); rows.append(dict(book=book, variant=v, period=f"{p0}-{p1}", cagr=round(cg * 100, 2), dd=round(dd * 100, 1), sharpe=round(sh, 2)))
O = pd.DataFrame(rows); pd.set_option("display.width", 250); print(O.pivot_table(index=["book", "variant"], columns="period", values=["cagr", "dd", "sharpe"], sort=False).to_string()); O.to_csv("runs/research/vix_curve_vs_filters.csv", index=False)
for book in ("RSI4", "RSI4L", "TPS"):
    B = O[(O.book == book) & (O.variant == "BASE")].set_index("period")
    for v in ("NO-SP-FILTER", "OVERRIDE-SP", "OVERRIDE-BOTH"):
        X = O[(O.book == book) & (O.variant == v)].set_index("period"); ok = bool((X.cagr > B.cagr).all() and (X.dd >= 1.25 * B.dd).all())
        print(f"{book} {v}: more money in {int((X.cagr > B.cagr).sum())} of 2 periods, drawdown within 1.25x in {int((X.dd >= 1.25 * B.dd).sum())} of 2 -> {'PROPOSED for demo' if ok else 'not proposed'}")
pd.DataFrame({f"{b}|{v}": s for (b, v), s in keep.items()}).to_csv("runs/research/vix_curve_vs_filters_daily.csv")
