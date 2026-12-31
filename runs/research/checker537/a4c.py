import sys; sys.dont_write_bytecode = True
import io, contextlib, json
src = open("runs/research/checker537/a4.py").read().split("print(\"== runner-style")[0].replace("stp = e - 3 * b.atr", "stp = e - KATR * b.atr")
KATR = 2
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import pandas as pd
print("== same rule with a 2 ATR stop (the stop the live runner falls back to when one minimum lot is too big for a 3 ATR stop)")
P = []
for f, nm in (("SPX", "US 500"), ("NDX", "US Tech 100"), ("DAX", "Germany 40"), ("FTSE", "FTSE 100")):
    T = trades(load(f), 35, True); rep(f"{nm} RSI4<35 2ATR stop", T); P.append(T)
rep("four pooled 2ATR", pd.concat(P)); rep("US two pooled 2ATR", pd.concat(P[:2]))
# replay OFF gamma-day trades, in % of entry, by market
d = json.load(open("runs/research/gamma537/out/OFF.json")); L = pd.read_csv(io.StringIO(d["ledger"])); L = L[L.why != "RESET"]
L["g"] = [neg(pd.Timestamp(x)) for x in L.entered]; L["pct"] = (L.exit / L.entry - 1) * 100
X = L[L.book.isin(["RSI4", "RSI4L"]) & L.market.isin(["US500", "NQ", "DAX", "FTSE", "WALLST"])]
for lab, g in (("replay OFF gamma-neg", X[X.g]), ("replay OFF other", X[~X.g])):
    print(lab, "n", len(g), "mean % move entry->exit", round(g.pct.mean(), 2), "win", round((g.pct > 0).mean(), 2), "stopped share", round(g.why.str.contains("stop").mean(), 2), "| by mkt", g.groupby("market").pct.agg(["size", "mean"]).round(2).to_dict("index"))
u = X[X.g].drop_duplicates(["market", "entered"]); print("replay OFF gamma-neg, one per market/date: n", len(u), "mean %", round(u.pct.mean(), 2), "stopped", round(u.why.str.contains("stop").mean(), 2))
print(X[X.g & (X.market == "US500")][["entered", "closed", "book", "entry", "exit", "size", "pnl_gbp", "why", "pct"]].round(2).to_string())
