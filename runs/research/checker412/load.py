"""Checker 412 - own loader. Dukascopy XAUUSD 1m bid bars, UTC."""
import glob, pandas as pd, numpy as np, os
CACHE = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/xau.pkl"
def load():
    if os.path.exists(CACHE): return pd.read_pickle(CACHE)
    fr = []
    for f in sorted(glob.glob("/home/claude/qlab/data_dukas/XAUUSD_*_1m.csv.gz")):
        d = pd.read_csv(f); d["src"] = os.path.basename(f); fr.append(d)
    d = pd.concat(fr); d["ts"] = pd.to_datetime(d.ts, utc=True)
    d = d.sort_values(["ts", "src"]).drop_duplicates("ts", keep="first").set_index("ts")
    os.makedirs(os.path.dirname(CACHE), exist_ok=True); d.to_pickle(CACHE); return d
if __name__ == "__main__":
    d = load(); print(d.shape, d.index[0], d.index[-1]); print(d.src.value_counts())
    print(d.tail(3))
    # bars per UTC hour, and weekdays with no bars
    days = pd.Series(1, index=d.index).resample("D").sum()
    wk = days[days.index.dayofweek < 5]
    print("weekdays total", len(wk), "with zero bars", (wk == 0).sum(), "with <600 bars", (wk < 600).sum())
    print(wk[wk == 0].groupby(wk[wk == 0].index.year).size())
    print("zero-bar weekdays:", [str(x.date()) for x in wk[wk == 0].index])
    h = d.groupby(d.index.hour).size(); print((h / h.max()).round(2).to_dict())
    # overlap consistency between fill and yearly: check duplicates
    print("yearly closes:", d.close.resample("YE").last().round(1).to_dict())
