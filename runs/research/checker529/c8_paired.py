"""Paired comparison of every setting against 2% on the today-equivalent replays: year by year and month by month (pounds on a 395 account)."""
import json, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
def ser(tag):
    out = []
    for per in ("2010_18", "2019_26"):
        o = json.load(open(f"out/t_{tag}_{per}.json")); d = pd.DataFrame(o["daylog"]); d[0] = pd.to_datetime(d[0]); d = d.set_index(0); pot = d[1].astype(float); cash = d[7].astype(float)
        out.append(pot - cash - pot.shift().fillna(o["start"]))   # pounds made each day
    return pd.concat(out)
base = ser("r2")
for tag in sys.argv[1:]:
    x = ser(tag); dy = (x - base).groupby(x.index.year).sum(); dm = (x - base).groupby([x.index.year, x.index.month]).sum(); by = base.groupby(base.index.year).sum(); xy = x.groupby(x.index.year).sum()
    print(f"{tag} minus 2%: mean {dy.mean():+.0f} pounds a year (t {dy.mean()/dy.std()*np.sqrt(len(dy)):.1f} on {len(dy)} years; by month t {dm.mean()/dm.std()*np.sqrt(len(dm)):.1f}); better in {int((dy>0).sum())} of {len(dy)} years; "
          f"2010-18 {dy[dy.index <= 2018].mean():+.0f}, 2019-26 {dy[dy.index >= 2019].mean():+.0f}; without its best 2 years {dy.sort_values()[:-2].mean():+.0f}; in 2%'s five worst years ({', '.join(str(y) for y in by.nsmallest(5).index)}): 2% made {by.nsmallest(5).sum():+.0f}, {tag} {xy[by.nsmallest(5).index].sum():+.0f}")
