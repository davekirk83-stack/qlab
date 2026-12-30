"""Check 4: where the extra profit comes from. Trades matched across settings on (book, market, entry date)."""
import json, io, sys, pandas as pd, numpy as np
from c1_table import load
P = sys.argv[1] if len(sys.argv) > 1 else "proposal/out_"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
def trades(f):
    o, led, dl = load(f); led["closed"] = pd.to_datetime(led.closed)
    pot = dl.set_index("date").pot
    g = led.groupby(["book", "market", "entered"]).agg(pnl=("pnl_gbp", "sum"), size=("size", "max"), entry=("entry", "first"), closed=("closed", "max"), why=("why", "last")).reset_index()
    g["pot_in"] = [float(pot.asof(pd.Timestamp(e) - pd.Timedelta(days=1))) if pd.Timestamp(e) > pot.index[0] else o["start"] for e in g.entered]
    g["ret"] = g.pnl / g.pot_in; g["lev"] = g["size"] * g.entry / g.pot_in; g["y"] = g.closed.dt.year
    return o, g, pot
for per in ("2010_18", "2019_26"):
    T = {r: trades(f"{P}{r}_{per}.json") for r in ("r2", "r3", "r4")}
    print(f"\n================ {per}")
    for r in ("r2", "r3", "r4"):
        o, g, pot = T[r]; yr = pot.groupby(pot.index.year).last(); y0 = yr.shift().fillna(o["start"]); yret = (yr / y0 - 1)
        mret = pot.resample("ME").last().pct_change().dropna()
        print(r, "years %:", " ".join(f"{y}:{100*v:+.0f}" for y, v in yret.items()), "| months mean %.2f%% sd %.2f%% worst %.1f%%" % (100 * mret.mean(), 100 * mret.std(), 100 * mret.min()))
        print("   by book £:", g.groupby("book").pnl.sum().round(0).to_dict(), " sum of trade returns on pot %:", (100 * g.groupby("book").ret.sum()).round(0).to_dict())
        print("   by market £:", g.groupby("market").pnl.sum().round(0).to_dict(), " %:", (100 * g.groupby("market").ret.sum()).round(0).to_dict())
    base = T["r2"][1].set_index(["book", "market", "entered"])
    for r in ("r3", "r4"):
        g = T[r][1].set_index(["book", "market", "entered"]); both = g.index.intersection(base.index); new = g.index.difference(base.index); lost = base.index.difference(g.index)
        print(f"\n -- {r} against r2: same trades {len(both)}, new in {r} {len(new)}, dropped {len(lost)}")
        # in % of pot at entry so that compounding does not blur it
        sb = 100 * (g.loc[both].ret.sum() - base.loc[both].ret.sum()); sn = 100 * g.loc[new].ret.sum(); sl = -100 * base.loc[lost].ret.sum()
        print(f"    sum of trade returns (% of pot at entry): r2 total {100*base.ret.sum():.0f}, {r} total {100*g.ret.sum():.0f}; extra = same trades at bigger stake {sb:+.0f}, new trades {sn:+.0f}, dropped trades {sl:+.0f}")
        print(f"    in pounds as booked: same {g.loc[both].pnl.sum() - base.loc[both].pnl.sum():+.0f} (r2 {base.loc[both].pnl.sum():.0f}), new {g.loc[new].pnl.sum():+.0f}, dropped {-base.loc[lost].pnl.sum():+.0f}")
        n = g.loc[new].reset_index(); 
        print("    NEW trades by book: ", {k: (int(v.pnl.count()), round(100 * v.ret.sum(), 0), round(v.pnl.sum(), 0)) for k, v in n.groupby("book")})
        print("    NEW trades by market:", {k: (int(v.pnl.count()), round(100 * v.ret.sum(), 0), round(v.pnl.sum(), 0)) for k, v in n.groupby("market")}, "win %.0f%% mean %.2f%% t %.1f" % (100 * (n.ret > 0).mean(), 100 * n.ret.mean(), n.ret.mean() / n.ret.std() * np.sqrt(len(n))))
        d = (g.loc[both].ret - base.loc[both].ret).reset_index(); d["szr"] = (g.loc[both, "size"].values / base.loc[both, "size"].values)
        print("    SAME trades, extra % by book:", (100 * d.groupby("book").ret.sum()).round(0).to_dict(), "by market:", (100 * d.groupby("market").ret.sum()).round(0).to_dict(), "median stake ratio %.2f" % d.szr.median())
        allx = pd.concat([d.assign(kind="same"), n.assign(kind="new")[["book", "market", "entered", "ret", "kind"]]]); allx["y"] = pd.to_datetime(allx.entered).dt.year
        print("    extra % by entry year:", (100 * allx.groupby("y").ret.sum()).round(0).to_dict())
        gg = g.reset_index(); top = gg.nlargest(5, "pnl"); topr = gg.nlargest(5, "ret")
        print("    best 5 trades £:", [(a, b_, c, round(p)) for a, b_, c, p in zip(top.book, top.market, top.entered, top.pnl)], "sum", round(top.pnl.sum()), "of", round(gg.pnl.sum()))
        b2 = base.reset_index()
        print(f"    sum of trade returns %: all {100*gg.ret.sum():.0f} v r2 {100*b2.ret.sum():.0f} | without 2025: {100*gg[gg.y!=2025].ret.sum():.0f} v {100*b2[b2.y!=2025].ret.sum():.0f} | without best 5 (by %): {100*(gg.ret.sum()-topr.ret.sum()):.0f} v {100*(b2.ret.sum()-b2.nlargest(5,'ret').ret.sum()):.0f} | best 5 months removed see below")
        ma = T[r][2].resample("ME").last().pct_change().dropna(); mb = T["r2"][2].resample("ME").last().pct_change().dropna(); dm = (ma - mb).dropna()
        print(f"    monthly return {r} minus r2: mean {100*dm.mean():+.2f}% t {dm.mean()/dm.std()*np.sqrt(len(dm)):.1f}; better in {100*(dm>0).mean():.0f}% of months; best 5 months give {100*dm.nlargest(5).sum():.0f} of {100*dm.sum():.0f} points; in r2's 10 worst months r2 {100*mb.nsmallest(10).sum():.0f}% {r} {100*ma[mb.nsmallest(10).index].sum():.0f}%")
        for nm, idx in (("lev same trades", both), ("lev new trades", new)):
            print(f"    {nm}: median position = {g.loc[idx].lev.median():.2f}x pot, 90th pct {g.loc[idx].lev.quantile(.9):.2f}x, max {g.loc[idx].lev.max():.2f}x")
