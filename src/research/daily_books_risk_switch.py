"""Doc 521 - the carry book's risk switch on each live daily book's own 17-year record (work-list line 22). DEFINITION FIXED, NO TUNING.
Record: runs/research/daily_books_ledger_2010_2026.csv (the live runner replayed 2010-2026, doc 466; pct = profit as % of position per trade; unit size).
A trade belongs to the month it was ENTERED. Monthly result of a book = sum of pct of trades entered that month.
SWITCH (as doc 516): take new trades in a month only if, at the prior month-end, VIX was below its 12-month average AND the book's own running total
(always-on, all months) was above its 10-month average. Reported for information only: each half of the switch alone.
QUESTION: does it cut the worst fall without giving up most of the return, in BOTH halves (2010-18, 2019-26)? Prior from the record (docs 280, 478): dip
books earn most in fear, so the VIX half is expected to hurt them.  MARK for "worth a registered test on a book": worst fall at least a third shallower
AND return per unit of worst fall higher, in both halves. Otherwise no further work on that book."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
L = pd.read_csv("runs/research/daily_books_ledger_2010_2026.csv", parse_dates=["entered"]); v = pd.to_numeric(pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna().resample("ME").last(); calm = (v < v.rolling(12).mean()).shift(1)
idx = pd.date_range("2010-01-31", "2026-12-31", freq="ME")
def st(z):
    cu = z.cumsum(); dd = (cu - cu.cummax()).min(); return z.sum(), dd, (z.sum() / -dd if dd < 0 else np.nan)
def row(lab, z):
    out = f"  {lab:22s}"
    for a, b in (("2010", "2026"), ("2010", "2018"), ("2019", "2026")):
        s, dd, q = st(z[a:b]); out += f" | {s:+7.0f}% fall {dd:+6.1f} ratio {q:5.1f}"
    return out
print("                          whole 2010-26                 | 2010-18                       | 2019-26          (sum of % of position; worst fall of the running sum; ratio = sum / worst fall)")
for bk in list(L.book.unique()) + ["ALL BOOKS"]:
    g = L if bk == "ALL BOOKS" else L[L.book == bk]; m = g.groupby(g.entered.dt.to_period("M").dt.to_timestamp("M")).pct.sum().reindex(idx).fillna(0.0); cu = m.cumsum(); own = (cu > cu.rolling(10).mean()).shift(1).fillna(False); c = calm.reindex(idx).fillna(False).astype(bool)
    sw = m.where(own & c, 0.0); print(f"{bk}  ({len(g)} trades)"); print(row("always on", m)); print(row("switch (both)", sw) + f" | in the market {(own & c).mean():.0%}"); print(row("  VIX-calm half only", m.where(c, 0.0))); print(row("  own-trend half only", m.where(own, 0.0)))
    A = [st(m[a:b]) for a, b in (("2010", "2018"), ("2019", "2026"))]; B = [st(sw[a:b]) for a, b in (("2010", "2018"), ("2019", "2026"))]; ok = all(b[1] >= a[1] * 2 / 3 and (b[2] > a[2]) for a, b in zip(A, B)); print(f"  MARK met: {ok}")
