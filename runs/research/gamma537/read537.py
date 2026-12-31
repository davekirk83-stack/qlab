import json, io, sys, pandas as pd, numpy as np
gx = pd.read_csv("runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date").gex
def neg(d):
    x = gx[gx.index < pd.Timestamp(d)]; return bool(len(x) and (pd.Timestamp(d) - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
print(f"negative-gamma days: {(gx<0).mean():.0%} of {len(gx)}; by year: " + " ".join(f"{y}:{v:.0%}" for y, v in (gx < 0).groupby(gx.index.year).mean().items()))
for md in sys.argv[1:]:
    d = json.load(open(f"runs/research/gamma537/out/{md}.json")); L = pd.read_csv(io.StringIO(d["ledger"])); L = L[L.why != "RESET"]; L["y"] = pd.to_datetime(L.closed).dt.year
    dl = pd.DataFrame(d["daylog"]).iloc[:, [0, 1, 7]]; dl.columns = ["day", "pot", "cash"]; dl["day"] = pd.to_datetime(dl.day); dl["y"] = dl.day.dt.year
    yr = []; low = []
    for y, g in dl.groupby("y"):
        start = 395.0 if y > dl.y.min() else 395.0; yr.append((y, g.pot.iloc[-1] - 395.0)); low.append((y, g.pot.min() - 395.0))
    yr = pd.Series(dict(yr)); low = pd.Series(dict(low)); full = yr[(yr.index > 2011) & (yr.index < 2026)]
    L["gneg"] = [neg(x) for x in L.entered]; dip = L[L.book.isin(["RSI4", "RSI4L", "TPS"]) & L.market.isin(["US500", "NQ", "WALLST", "DAX", "FTSE"])]
    print(f"\n{md:9s} profit a year £{yr.mean():+.1f} (2011-18 {yr[yr.index<=2018].mean():+.1f}, 2019-26 {yr[yr.index>=2019].mean():+.1f}) | worst year £{yr.min():+.0f} ({yr.idxmin()}) | lowest point inside a year £{low.min():+.0f} ({low.idxmin()}) | trades {len(L)} | day-stop job runs {d['noff']['day']} | glog {len(d.get('glog', []))}")
    print("   by year £: " + " ".join(f"{y}:{v:+.0f}" for y, v in yr.items()))
    for lab, g in (("dip trades entered on negative-gamma days", dip[dip.gneg]), ("dip trades on other days", dip[~dip.gneg])):
        if len(g): print(f"   {lab}: n {len(g)}, total £{g.pnl_gbp.sum():+.0f}, per trade £{g.pnl_gbp.mean():+.2f}, won {(g.pnl_gbp>0).mean():.0%}, worst £{g.pnl_gbp.min():+.1f}; by book " + ", ".join(f"{b} {v:+.0f}" for b, v in g.groupby('book').pnl_gbp.sum().items()))
    k = pd.DataFrame(d["kept"], columns=["day", "job", "msg"]); print("   skips: over-risk " + str(k.msg.str.contains("more than").sum()) + ", gamma-half-lot " + str(k.msg.str.contains("gamma negative").sum()) + ", exposure cap " + str(k.msg.str.contains("exposure cap").sum()) + ", index-risk cap " + str(k.msg.str.contains("equity-index risk").sum()))
