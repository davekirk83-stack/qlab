"""Doc 313 round 2 (pre-registered before running): same sleeves as connors_stack.py; KEEP a sleeve only if its 2000-2015 (train) Sharpe >= 0.5.
Verdict = the kept set on 2016-Nov 2026 with the SAME pass marks as round 1 (Sharpe >= 0.9, >= 8/11 years+, DD >= -25%, double-spread Sharpe >= 0.7, corr with IBS < 0.5).
No other change, no further rounds on this idea."""
import numpy as np, pandas as pd, io, contextlib
src = open("src/research/connors_stack.py").read(); src = src[:src.index("print(\"sleeves hold-out")]
exec(src)
trn = P[P.index < "2016-01-01"].apply(lambda s: s.mean() / s.std() * np.sqrt(252)); keep = [k for k in P.columns if trn[k] >= 0.5]
print("train Sharpe:", trn.round(2).to_dict()); print("KEPT:", keep)
book = P[keep].sum(axis=1); book2 = res[2.0][keep].sum(axis=1)
sh, dd, yp, yn, cagr, y = stats(book); sh2, dd2, *_ = stats(book2); corr = book[book.index >= "2016-01-01"].corr(ibs[ibs.index >= "2016-01-01"])
print(f"BOOK hold-out: Sharpe {sh:.2f} CAGR {cagr*100:.1f}% DD {dd*100:.1f}% years+ {yp}/{yn} | double spread Sharpe {sh2:.2f} | corr IBS {corr:.2f}")
print("by year %:", (y * 100).round(1).to_dict()); print("peak exposure", (P[keep] != 0).sum(axis=1).max() * SZ, "x")
print("PRE-REGISTERED VERDICT:", "PASS" if (sh >= 0.9 and yp >= 8 and dd >= -0.25 and sh2 >= 0.7 and corr < 0.5) else "FAIL")
book.to_csv("runs/research/connors_stack_v2_daily.csv")
