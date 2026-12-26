"""Checker 467: the IBS book as the live runner really sees it. The runner's close job runs at 15:40 New York, 20 minutes before the cash close:
it computes the day's range position from the high/low SO FAR and the price THEN, and buys / sells at that price. The replay decides on the
official close and fills at the official close. This script runs the IBS rules both ways on the same 1-minute index data (jobpx.csv.gz, 2020-01..2026-11),
US Tech 100 and US 500 independently (no one-US-index rule, no stops, no costs), and the day-2 / day-3 add-if-losing on both.
Rules (src/ig_daily_books.py ibs_close): IBS < 0.2 -> buy; sell when the price is above the PRIOR day's full high, or after 5 days; half out at the first
price above the prior day's official close."""
import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = "/home/claude/qlab/runs/research/checker467"
J = pd.read_csv(HERE + "/jobpx.csv.gz", parse_dates=["date"]); out = []
def run(d, live):
    px = d.p_close_job if live else d.p_cash_close; hi = d.hi_to_job if live else d.hi_day; lo = d.lo_to_job if live else d.lo_day
    hi = np.maximum(hi, px); lo = np.minimum(lo, px); ibs = ((px - lo) / (hi - lo).replace(0, np.nan)).values; px = px.values
    ph = d.hi_day.shift().values; pc = d.p_cash_close.shift().values; tr = []; pos = None
    for i in range(1, len(d)):
        if np.isnan(px[i]): continue            # no price at the job time (half day / holiday): the job does nothing
        if pos:
            pos["days"] += 1; pos["path"].append(px[i])
            if px[i] > ph[i] or pos["days"] >= 5:
                r2 = px[i] / pos["e"] - 1; r = 0.5 * pos["half"] + 0.5 * r2 if pos["half"] is not None else r2
                adds = {k: (0.5 * (pos["hx"] if pos["hd"] is not None and pos["hd"] > k else px[i]) + 0.5 * px[i]) / pos["path"][k] - 1
                        for k in (2, 3) if pos["days"] > k and pos["path"][k] < pos["e"]}
                tr.append(dict(t=d.date.iloc[pos["i"]], r=100 * r, days=pos["days"], **{f"add{k}": 100 * v for k, v in adds.items()})); pos = None
            elif px[i] > pc[i] and pos["half"] is None: pos["half"] = px[i] / pos["e"] - 1; pos["hx"] = px[i]; pos["hd"] = pos["days"]
        if pos is None and ibs[i] < 0.2: pos = dict(i=i, e=px[i], days=0, half=None, hx=None, hd=None, path=[px[i]])
    return pd.DataFrame(tr)
def t(x): x = x.dropna(); return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 else np.nan
for mk in ("NQ", "US500"):
    d = J[J.market == mk].sort_values("date").reset_index(drop=True); d = d[d.nbars > 300].reset_index(drop=True)
    agree = None
    for live in (False, True):
        x = run(d, live); lab = "15:40 signal, 15:40 fills (live)" if live else "official close signal and fills (replay)"
        s = f"{mk:5s} {lab:42s} n {len(x):3d} per trade {x.r.mean():+.3f}% t {t(x.r):+.1f} won {100 * (x.r > 0).mean():.0f}% | 2020-22 {x[x.t < '2023'].r.mean():+.2f} 2023-26 {x[x.t >= '2023'].r.mean():+.2f}"
        for k in (2, 3):
            a = x.get(f"add{k}", pd.Series(dtype=float)).dropna(); s += f" | add day {k} if losing: n {len(a)} {a.mean():+.2f}% t {t(a):+.1f}"
        out.append(s); print(s)
    px, hi, lo = d.p_close_job, np.maximum(d.hi_to_job, d.p_close_job), np.minimum(d.lo_to_job, d.p_close_job); a = (px - lo) / (hi - lo) < 0.2; b = (d.p_cash_close - d.lo_day) / (d.hi_day - d.lo_day) < 0.2
    s = f"{mk:5s} days IBS < 0.2 at the official close {int(b.sum())}, at 15:40 {int(a.sum())}, both {int((a & b).sum())}; move 15:40 -> close on official-signal days {100 * (d.p_cash_close / d.p_close_job - 1)[b].mean():+.3f}%, on 15:40-signal days {100 * (d.p_cash_close / d.p_close_job - 1)[a].mean():+.3f}%"
    out.append(s); print(s)
open(HERE + "/ibs_1540_out.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
