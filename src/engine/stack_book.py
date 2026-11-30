"""Doc 294: stacked book of what works - each sleeve at its own 100% notional, returns summed (they mostly occupy different hours:
NM/WVB intraday, ONF/TOM/PREHOL overnight, S3 multi-day). Reports peak simultaneous exposure, pass marks, by year."""
import sys, os, pandas as pd, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gates, register
E = pd.read_csv("runs/research/extend_winners_daily.csv", index_col=0, parse_dates=True)
B = pd.read_csv("runs/research/combined_book_daily.csv", index_col=0, parse_dates=True)
K = pd.read_csv("runs/research/calendar_effects_daily.csv", index_col=0, parse_dates=True)
S = pd.concat([E[["NM US Tech 100", "WVB US Tech 100"]], B[["S3", "ONF"]], K[["TOM US Tech 100", "PREHOL US Tech 100"]]], axis=1).fillna(0)
S = S[S.index >= "2016-02-01"]
books = {"core: NM + WVB (US Tech 100)": ["NM US Tech 100", "WVB US Tech 100"],
         "core + overnight: + ONF + S3": ["NM US Tech 100", "WVB US Tech 100", "ONF", "S3"],
         "full stack: + TOM + pre-holiday": list(S.columns)}
for name, cols in books.items():
    r = S[cols].sum(axis=1); g = gates.evaluate(r, 5000, len(books))
    eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min(); yr = r.groupby(r.index.year).sum()
    print(f"{name}: {g['annual']:+.1%}/yr  Sharpe {g['sharpe']:.2f}  hold-out {g['sharpe_out']:.2f}  12m windows+ {g['windows_pos']:.0%}  max DD {dd:.1%}  {'PASS' if g['passed'] else 'FAIL'}")
    print("   by year %:", (yr * 100).round(1).to_dict())
    register.log(idea=f"stack {name}", variant="sum of sleeves", market="US Tech 100 (+US500 S3/ONF)", period="2016-2026", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="294", script="src/engine/stack_book.py")
print(S.corr().round(2).to_string())
S.to_csv("runs/research/stack_book_daily.csv")
