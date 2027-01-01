"""Checker 548 step 1: load Dukascopy 1-minute mids for Germany 40 and FTSE, convert UTC -> London, check the bar-stamp convention and coverage."""
import pandas as pd, numpy as np, glob, sys
OUT = "runs/research/checker548"
def load(sym):
    x = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))]); x["ts"] = pd.to_datetime(x.ts)
    n0 = len(x); x = x.drop_duplicates("ts").set_index("ts").sort_index(); print(sym, "rows", n0, "after de-dup", len(x), x.index[0], x.index[-1])
    x = x.tz_localize("UTC").tz_convert("Europe/London"); x.index = x.index.tz_localize(None); return x
if __name__ == "__main__":
    for sym in ("DEUIDXEUR", "GBRIDXGBP"):
        x = load(sym); x["rng"] = (x.high - x.low) / x.close * 1e4; x["hm"] = x.index.strftime("%H:%M"); x["summer"] = (x.index.month >= 4) & (x.index.month <= 9)
        x = x[x.index.dayofweek < 5]
        for lab, sub in (("winter (Nov-Feb)", x[x.index.month.isin([11, 12, 1, 2])]), ("summer (May-Aug)", x[x.index.month.isin([5, 6, 7, 8])])):
            g = sub.groupby("hm"); r = g.rng.mean(); v = g.vol.mean(); c = g.size()
            print(f"  {sym} {lab}: mean bar range bp / mean vol / bars, by London minute stamp")
            for hm in ["06:58", "06:59", "07:00", "07:01", "07:58", "07:59", "08:00", "08:01", "08:02", "08:03", "08:04", "08:05", "08:06", "08:10", "08:59", "09:00", "09:01"]:
                print(f"    {hm}  range {r.get(hm, np.nan):5.2f}  vol {v.get(hm, np.nan):8.4f}  n {c.get(hm, 0)}")
        # years covered at 08:05
        y = x[x.hm == "08:05"]; print("  days with an 08:05 bar by year:", y.groupby(y.index.year).size().to_dict())
