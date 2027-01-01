import json, io, sys, pandas as pd
def load(tag):
    d = json.load(open(f"out_{tag}.json")); L = pd.read_csv(io.StringIO(d["ledger"])); L = L[L.why != "RESET"]
    dl = pd.DataFrame(d["daylog"]).iloc[:, [0, 1, 7]]; dl.columns = ["day", "pot", "cash"]; dl["y"] = pd.to_datetime(dl.day).dt.year
    yr = dl.groupby("y").pot.last() - 395.0; low = dl.groupby("y").pot.min() - 395.0
    k = pd.DataFrame(d["kept"], columns=["day", "job", "msg"]); gc = pd.DataFrame(d.get("gcalls", []), columns=["day", "job", "used", "t1", "t2"])
    return d, L, yr, low, k, gc
for grp in sys.argv[1:]:
    tags = grp.split(","); base = None
    for t in tags:
        d, L, yr, low, k, gc = load(t)
        gs = k[k.msg.str.contains("gamma is negative")]
        print(f"{t:14s} profit a year £{yr.mean():+.2f} | by year " + " ".join(f"{y}:{v:+.0f}" for y, v in yr.items()) + f" | worst £{yr.min():+.0f} | low inside a year £{low.min():+.0f} | trades {len(L)} | gamma skips {len(gs)} on {gs.day.nunique()} days | gate asked {len(gc)} times, said negative {int(gc.used.sum()) if len(gc) else 0}; T-1 and T-2 readings differed on {int((gc.t1 != gc.t2).sum()) if len(gc) else 0}")
        if base is None: base = yr
        else: print(f"{'':14s} against {tags[0]}: {(yr - base).mean():+.2f} a year; years ahead {(yr > base + 0.005).sum()}, behind {(yr < base - 0.005).sum()}, level {((yr - base).abs() <= 0.005).sum()}")
