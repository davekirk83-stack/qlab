"""Doc 412 paper ledger: gold bought at 19:00 New York (IG offer) and sold at 08:00 London (IG bid), Tuesday-Friday mornings, from IG's own logged
quotes (runs/ig_range4h/quotes_*.csv, rows GOLD). No orders. Writes runs/gold_asia/paper.csv. A night counts only if a quote exists within 10 minutes
after 19:00 New York and within 10 minutes before 08:00 London."""
import glob, os, pandas as pd
os.makedirs("runs/gold_asia", exist_ok=True)
fs = sorted(glob.glob("runs/ig_range4h/quotes_*.csv"))
q = pd.concat(pd.read_csv(f, header=0) for f in fs) if fs else pd.DataFrame()
q.columns = [c.lower() for c in q.columns]; pc = [c for c in q.columns if c in ("pair", "name", "market")][0]; tc = [c for c in q.columns if c in ("ts", "time", "t")][0]; oc = [c for c in q.columns if c in ("offer", "off", "ask")][0]
g = q[q[pc] == "GOLD"].copy(); g[tc] = pd.to_datetime(g[tc], utc=True); g = g.sort_values(tc).set_index(tc); rows = []
if len(g):
    for d in pd.date_range(g.index[0].date(), g.index[-1].date(), freq="D"):
        if d.dayofweek in (0, 5, 6): continue
        a = (d - pd.Timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=19); b = d.tz_localize("Europe/London") + pd.Timedelta(hours=8)
        x = g[(g.index >= a) & (g.index <= a + pd.Timedelta(minutes=10))]; y = g[(g.index <= b) & (g.index >= b - pd.Timedelta(minutes=10))]
        if len(x) and len(y):
            e, o = x.iloc[0], y.iloc[-1]; rows.append(dict(morning=str(d.date()), buy=e[oc], sell=o.bid, entry_spread=round(e[oc] - e.bid, 2), net_bp=round(1e4 * (o.bid / e[oc] - 1), 2)))
T = pd.DataFrame(rows); T.to_csv("runs/gold_asia/paper.csv", index=False)
print(T.tail(10).to_string(index=False) if len(T) else "no complete nights yet"); print("nights", len(T), "total bp", round(T.net_bp.sum(), 1) if len(T) else 0)
