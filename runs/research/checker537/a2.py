import json, io, sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
gx = pd.read_csv("runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date").gex
def neg(d):
    d = pd.Timestamp(d); x = gx[gx.index < d]; return bool(len(x) and (d - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
IDX = ["US500", "NQ", "WALLST", "DAX", "FTSE"]; DIP = ["RSI4", "RSI4L", "TPS"]
D = {}
for md in ["LIVE", "OFF", "HALF", "HALFSKIP"]:
    d = json.load(open(f"runs/research/gamma537/out/{md}.json")); L = pd.read_csv(io.StringIO(d["ledger"])); L = L[L.why != "RESET"].copy()
    L["gneg"] = [neg(x) for x in L.entered]; L["dipidx"] = L.book.isin(DIP) & L.market.isin(IDX); L["key"] = L.book + "|" + L.market + "|" + L.entered.astype(str)
    k = pd.DataFrame(d["kept"], columns=["day", "job", "msg"]); k["gneg"] = [neg(x) for x in k.day]; D[md] = (d, L, k)
days = pd.to_datetime([x[0] for x in D["LIVE"][0]["daylog"]]); gd = pd.Series([neg(x) for x in days], index=days)
print("replay days", len(gd), "gamma-neg days", gd.sum(), f"{gd.mean():.1%}", "by year", gd.groupby(gd.index.year).sum().to_dict())
# 1. LIVE: skip lines on gamma days
d, L, k = D["LIVE"]
mr = k[k.msg.str.contains("more than")]; print("\nLIVE 'IG minimum..more than' skips", len(mr), "all on gamma-neg days:", bool(mr.gneg.all()), "| distinct days", mr.day.nunique(), "| jobs", mr.job.value_counts().to_dict())
print(mr.msg.head(4).tolist())
mr = mr.assign(book=mr.msg.str.split().str[1], mkt=mr.msg.str.split().str[2].str.rstrip(":"))
print("by market", mr.mkt.value_counts().to_dict())
# episodes: consecutive skip days per book/market = one would-be trade
print("LIVE dip-index trades entered on gamma days:", int((L.dipidx & L.gneg).sum()))
# other skip reasons on gamma days in each mode for dip books
for md in D:
    d, L, k = D[md]; kk = k[k.gneg & k.msg.str.contains(r"SKIP (?:RSI4L?|TPS) (?:US500|NQ|WALLST|DAX|FTSE)")]
    kind = kk.msg.str.replace(r"SKIP \S+ \S+: ", "", regex=True).str.replace(r"[0-9.,£%+\-/]+", "#", regex=True).str.slice(0, 45)
    print(f"\n{md}: dip-index SKIP lines on gamma days {len(kk)}:", kind.value_counts().to_dict(), "| entered", int((L.dipidx & L.gneg).sum()), "| glog", len(d["glog"]))
    fs = k[k.gneg & k.msg.str.contains("fit:") & k.msg.str.contains("skip")]; print("   fit-skips on gamma days (all books)", len(fs))
# HALF glog: sizes
for md in ["HALF", "HALFSKIP"]:
    g = pd.DataFrame(D[md][0]["glog"], columns=["day", "book", "mkt", "size", "half"]); g["ratio"] = g.half / g["size"]
    print(md, "glog n", len(g), "one-lot-kept (ratio 1)", int((g.ratio > 0.999).sum()), "halved", int((g.ratio < 0.999).sum()), "ratio dist", g.ratio.round(2).value_counts().head(6).to_dict(), "by mkt", g.mkt.value_counts().to_dict())
    # which glog calls became trades
    L = D[md][1]; ent = set(L[L.dipidx].key); g["took"] = [(b + "|" + m_ + "|" + dd) in ent for dd, b, m_ in zip(g.day, g.book, g.mkt)]; print("   became trades", int(g.took.sum()), "by mkt", g[g.took].mkt.value_counts().to_dict(), "| size in lots of trades (size/half):", g[g.took].ratio.round(2).value_counts().to_dict())
# 2. decomposition X - LIVE by trade matching
dL, LL, kL = D["LIVE"]
for md in ["OFF", "HALF", "HALFSKIP"]:
    d, L, k = D[md]; a = LL.groupby("key").pnl_gbp.sum(); b = L.groupby("key").pnl_gbp.sum(); both = a.index.intersection(b.index)
    onlyb = L[~L.key.isin(a.index)]; onlya = LL[~LL.key.isin(b.index)]
    same = (b[both] - a[both]); print(f"\n{md} - LIVE: ledger total {L.pnl_gbp.sum()-LL.pnl_gbp.sum():+.1f} = gamma-day dip trades only in {md} {onlyb[onlyb.dipidx&onlyb.gneg].pnl_gbp.sum():+.1f} (n {int((onlyb.dipidx&onlyb.gneg).sum())})"
          f" + other trades only in {md} {onlyb[~(onlyb.dipidx&onlyb.gneg)].pnl_gbp.sum():+.1f} (n {int((~(onlyb.dipidx&onlyb.gneg)).sum())}) - trades only in LIVE {onlya.pnl_gbp.sum():+.1f} (n {len(onlya)}) + matched trades changed {same.sum():+.1f} (n changed {int((same.abs()>0.005).sum())} of {len(both)}) | financing diff {-(d['fin_paid']-dL['fin_paid']):+.1f}")
    print("   only-in-LIVE by book", onlya.groupby("book").pnl_gbp.agg(["size", "sum"]).round(1).to_dict("index"))
    print("   other-only-in-%s by book" % md, onlyb[~(onlyb.dipidx&onlyb.gneg)].groupby("book").pnl_gbp.agg(["size", "sum"]).round(1).to_dict("index"))
# OFF gamma-day trades: stats + Welch vs others
from math import sqrt
d, L, k = D["OFF"]; g = L[L.dipidx & L.gneg]; o = L[L.dipidx & ~L.gneg]
t = (g.pnl_gbp.mean() - o.pnl_gbp.mean()) / sqrt(g.pnl_gbp.var() / len(g) + o.pnl_gbp.var() / len(o)); t0 = g.pnl_gbp.mean() / (g.pnl_gbp.std() / sqrt(len(g)))
print(f"\nOFF gamma-day dip trades: n {len(g)} mean {g.pnl_gbp.mean():+.2f} sd {g.pnl_gbp.std():.2f} t vs zero {t0:+.2f}; vs other days Welch t {t:+.2f}; by year {g.groupby(pd.to_datetime(g.entered).dt.year).pnl_gbp.agg(['size','sum']).round(1).to_dict('index')}")
print(g.sort_values("pnl_gbp")[["entered", "closed", "book", "market", "size", "pnl_gbp", "why"]].head(8).to_string())
print("distinct entry dates", g.entered.nunique(), "| without DAX:", g[g.market != "DAX"].pnl_gbp.agg(["size", "sum", "mean"]).round(2).to_dict())
