"""Doc 334 - OKX copy-trading leaders (public API, no key). Long record first (doc 327's lesson): all listed swap leaders -> those leading >= 300 days -> weekly P&L
history -> closed positions for the ones with a steady record. Cached in data_okx/."""
import json, time, os, urllib.request, numpy as np, pandas as pd
def get(u):
    for k in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40))
            if r.get("code") == "0": return r["data"]
            time.sleep(1.5 + k)
        except Exception as e: time.sleep(2 + 2 * k)
    return None
B = "https://www.okx.com/api/v5/copytrading/"; lf = "data_okx/leaders_2026-12-04.csv"
if not os.path.exists(lf):
    rows = {}
    for st in ("overview", "pnl", "aum", "win_ratio", "pnl_ratio", "current_copy_trader_pnl"):
        for page in range(1, 60):
            d = get(B + f"public-lead-traders?instType=SWAP&sortType={st}&limit=20&page={page}")
            if not d or not d[0].get("ranks"): break
            for r in d[0]["ranks"]:
                rows[r["uniqueCode"]] = dict(code=r["uniqueCode"], name=r["nickName"], leadDays=int(r["leadDays"]), aum=float(r["aum"] or 0), pnl=float(r["pnl"] or 0), pnlRatio=float(r["pnlRatio"] or 0), win=float(r["winRatio"] or 0),
                                             copiers=int(r["copyTraderNum"] or 0), tradfi=r.get("tradFiTrader"), n_inst=len(r.get("traderInsts") or []), idx=int(any(x.split("-")[0] in ("QQQ", "SPY", "SPX", "TQQQ", "IWM", "XAU") for x in (r.get("traderInsts") or []))))
            if page >= int(d[0].get("totalPage", 1)): break
            time.sleep(0.25)
        print(st, len(rows), flush=True)
    pd.DataFrame(rows.values()).to_csv(lf, index=False)
L = pd.read_csv(lf); print("leaders", len(L), "| leadDays quantiles", L.leadDays.quantile([.25, .5, .75, .9]).tolist(), "| >= 300 days:", (L.leadDays >= 300).sum())
S = L[(L.leadDays >= 300) & (L.pnl > 0)]; wf = "data_okx/weekly_pnl.csv.gz"
if not os.path.exists(wf):
    rows = []
    for c in S.code:
        d = get(B + f"public-weekly-pnl?instType=SWAP&uniqueCode={c}")
        if d: rows += [dict(code=c, ts=int(x["beginTs"]), pnl=float(x["pnl"] or 0), ratio=float(x["pnlRatio"] or 0)) for x in d]
        time.sleep(0.25)
    pd.DataFrame(rows).to_csv(wf, index=False)
W = pd.read_csv(wf); W["t"] = pd.to_datetime(W.ts, unit="ms", utc=True)
g = W.groupby("code").agg(weeks=("pnl", "size"), act=("pnl", lambda x: (x != 0).sum()), pos=("pnl", lambda x: (x > 0).sum()), neg=("pnl", lambda x: (x < 0).sum()), sum=("pnl", "sum"), worst=("pnl", "min"), best=("pnl", "max"), first=("t", "min"))
g["win_w"] = g.pos / g.act.clip(lower=1) * 100; g["worst_vs_sum"] = g.worst / g["sum"].clip(lower=1); g["top_share"] = g.best / g["sum"].clip(lower=1)
g = g.join(L.set_index("code")[["name", "leadDays", "aum", "pnl", "win", "copiers", "idx", "n_inst"]]); g.to_csv("data_okx/leader_weekly_summary.csv")
pd.set_option("display.width", 250); print("with weekly history:", len(g), "| weeks available per leader median", g.weeks.median())
c = g[(g.act >= 20) & (g["sum"] > 0) & (g.win_w >= 60) & (g.worst_vs_sum > -0.25) & (g.top_share < 0.35)].sort_values("sum", ascending=False)
print("steady (>=20 active weeks, >=60% winning weeks, worst week < 25% of total, best week < 35% of total):", len(c)); print(c[["name", "leadDays", "weeks", "act", "win_w", "sum", "worst", "best", "aum", "win", "copiers", "idx", "n_inst"]].round(1).head(30).to_string())
c.to_csv("data_okx/steady.csv")
