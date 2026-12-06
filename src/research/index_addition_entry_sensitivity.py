"""Doc 357b robustness (run after the registered test, to expose the announcement-date weakness): same additions, same exit (close E-1), entry later: E-5..E-2. Abnormal = vs SPX. Reported only."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, index_addition_runup as m
S = m.spx(); mem = pd.read_csv("data_stocks_sp500_membership.csv", parse_dates=["start_date"]); mem = mem[(mem.start_date >= "2005-06-01") & (mem.start_date < "2026-11-15")]
for lead in (6, 5, 4, 3, 2):
    R = [r for t, E in zip(mem.ticker, mem.start_date) if (r := m.trade(t, E, S, -lead, -1))]; d = pd.DataFrame(R); d["y"] = d.E.dt.year
    for nm, lo, hi in (("TEST", 2013, 2026), ("13-19", 2013, 2019), ("20-26", 2020, 2026)):
        x = d[(d.y >= lo) & (d.y <= hi)]; print(f"entry E-{lead} {nm:6s} n={len(x):3d} abnormal {x.ab.mean()*100:+.2f}%  net {x.net.mean()*100:+.2f}%  t {x.ab.mean()/(x.ab.std(ddof=1)/np.sqrt(len(x))):+.2f}")
