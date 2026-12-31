import json, io, sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
gx = pd.read_csv("runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date").gex
def neg(d):
    d = pd.Timestamp(d); x = gx[gx.index < d]; return bool(len(x) and (d - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
print("neg share", (gx < 0).mean(), len(gx), gx.index[0], gx.index[-1])
D = {}
for md in ["LIVE", "OFF", "HALF", "HALFSKIP"]:
    d = json.load(open(f"runs/research/gamma537/out/{md}.json")); D[md] = d
    L = pd.read_csv(io.StringIO(d["ledger"])); L = L[L.why != "RESET"].copy(); d["L"] = L
    dl = pd.DataFrame(d["daylog"]); dl[0] = pd.to_datetime(dl[0]); d["dl"] = dl
    print(md, d["g537"], d["opts"], "start", d["start"], "fails", d["fails"], "noff", d["noff"], "glog", len(d["glog"]), "trades", len(L), "orders", len(d["orders"]), "open_end", len(d["open_at_end"]), "days", len(dl), dl[0].iloc[0].date(), dl[0].iloc[-1].date())
print(D["LIVE"]["dl"].head(3)); print(D["LIVE"]["L"].head(3)); print(D["LIVE"]["L"].book.value_counts().to_dict()); print(D["LIVE"]["L"].market.value_counts().to_dict())
# yearly profit: pot at last day of year - 395 (reset each Jan); verify with cash column
Y = {}
for md, d in D.items():
    dl = d["dl"]; yr = dl.groupby(dl[0].dt.year)[1].last() - 395.0; Y[md] = yr
    # check by ledger sum + cash flows
    cash = dl.groupby(dl[0].dt.year)[7].sum()
    L = d["L"]; led = L.groupby(pd.to_datetime(L.closed).dt.year).pnl_gbp.sum()
    low = dl.groupby(dl[0].dt.year)[1].min() - 395
    print(f"{md:9s} mean/yr {yr.mean():+.2f} | excl 2011,2026 {yr[(yr.index>2011)&(yr.index<2026)].mean():+.2f} | 2011-18 {yr[yr.index<=2018].mean():+.2f} 2019-26 {yr[yr.index>=2019].mean():+.2f} | worst {yr.min():+.1f} {yr.idxmin()} | low {low.min():+.1f} {low.idxmin()} | ledger sum/yr {led.sum()/len(yr):+.2f} fin {d['fin_paid']} | total {yr.sum():+.1f}")
Y = pd.DataFrame(Y); print(Y.round(1))
for md in ["OFF", "HALF", "HALFSKIP"]:
    df = Y[md] - Y["LIVE"]; t = df.mean() / (df.std(ddof=1) / np.sqrt(len(df)))
    print(f"{md}-LIVE: mean {df.mean():+.2f} sd {df.std(ddof=1):.2f} t {t:+.2f} years ahead {(df>0).sum()} behind {(df<0).sum()} same {(df==0).sum()} | median {df.median():+.2f} | biggest {df.max():+.1f} ({df.idxmax()}) smallest {df.min():+.1f} ({df.idxmin()})")
df = Y["HALFSKIP"] - Y["HALF"]; print("HALFSKIP-HALF", df.mean(), df.mean() / (df.std(ddof=1) / np.sqrt(len(df))))
# gamma-day dip tables
for md, d in D.items():
    L = d["L"]; L["gneg"] = [neg(x) for x in L.entered]
    dip = L[L.book.isin(["RSI4", "RSI4L", "TPS"]) & L.market.isin(["US500", "NQ", "WALLST", "DAX", "FTSE"])]
    for lab, g in (("gamma-neg", dip[dip.gneg]), ("other", dip[~dip.gneg])):
        if len(g): print(f"{md:9s} {lab:9s} n {len(g)} total {g.pnl_gbp.sum():+.1f} mean {g.pnl_gbp.mean():+.2f} won {(g.pnl_gbp>0).mean():.0%} worst {g.pnl_gbp.min():+.1f} | by book {g.groupby('book').pnl_gbp.agg(['size','sum']).round(1).to_dict('index')} | by mkt {g.groupby('market').pnl_gbp.agg(['size','sum']).round(1).to_dict('index')}")
        else: print(md, lab, "n 0")
    k = pd.DataFrame(d["kept"], columns=["day", "job", "msg"]); k["gneg"] = [neg(x) for x in k.day]; d["k"] = k
    k["kind"] = k.msg.str.replace(r"[0-9.£%+\-]+", "#", regex=True).str.slice(0, 60)
    mr = k[k.msg.str.contains("more than")]
    print("   'more than' skips:", len(mr), "on gneg days:", mr.gneg.sum(), "| books", mr.msg.str.split().str[1].value_counts().to_dict(), "| gamma half-lot skips", k.msg.str.contains("gamma negative").sum())
import pickle
