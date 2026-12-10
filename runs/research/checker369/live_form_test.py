import os, sys, json
sys.path.insert(0, "src"); os.environ.update(IG_MODE="live", IG_DAILY_LIVE_CONFIRMED=sys.argv[1], IG_OUT=sys.argv[2])
import pandas as pd, ig_daily_books as B, live_limits as L
assert B.LIVE and B.OUT == sys.argv[2] and B.STATE.startswith(sys.argv[2]) and B.LEDGER.startswith(sys.argv[2])


class IG:
    dry = False
    def __init__(self): self.orders = []
    def min_size(self, e): return 0.01
    def account_notional(self): return 72.0
    def snap(self, e): return {"marketStatus": "TRADEABLE", "bid": 7000.0, "offer": 7000.5, "netChange": -10, "high": 7050, "low": 6990}
    def buy(self, epic, size, stop_dist=None, stop_level=None, **kw): self.orders.append(("buy", size, stop_dist)); return {"dealStatus": "ACCEPTED", "dealId": f"D{len(self.orders)}", "level": None}
    def sell(self, deal_id, size, direction="SELL"): self.orders.append(("close", deal_id, size)); return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
def data(name, lastday): d = B.local(name); return B.add_ind(d[d.index <= lastday].copy())
def run(name, lastday, pot, pos=()):
    d = data(name, lastday); ig = IG(); s = {"eq": 500, "pos": list(pos), "pot_now": pot, "entries_ok": True}
    B.con_close(ig, s, name, "E", d, 1.0, float(d.close.iloc[-1]), d.index[-1]); B.tt_close(ig, s, name, "E", d, 1.0, float(d.close.iloc[-1]), d.index[-1])
    return ig.orders, s, d
full = B.add_ind(B.local("US500")); days = [t for t in full.index[-700:] if t.dayofweek == 0 and full.close[t] < full.close.shift()[t]]
calm = min(days, key=lambda t: full.atr[t] / full.close[t]); wild = max(days, key=lambda t: full.atr[t] / full.close[t])
for lab, t in (("calm down Monday", calm), ("wild down Monday", wild)):
    for pot in (373, 5000):
        o, s, d = run("US500", t, pot); print(lab, t.date(), f"ATR {d.atr.iloc[-1]:.0f} pot {pot}:", o, [(p['book'], round(p['risk'], 2)) for p in s['pos']])
        assert all(x[1] == 0.01 for x in o if x[0] == "buy")
o, s, d = run("NQ", calm, 5000); print("NQ:", o); assert not o
# loss limit
open(B.LEDGER, "w").write("closed,book,market,entered,entry,exit,size,pnl_gbp,days,why\n2026-12-01,CON,US500,2026-11-30,1,1,0.01,-21,1,x\n")
o, s, d = run("US500", calm, 373); print("CON at its loss limit:", o, B.LOG[-6:][0][:0]); assert sum(x[0] == "buy" for x in o) == 1
os.remove(B.LEDGER)
# TT exit first when the history fetch fails
ig = IG(); s = {"eq": 500, "pos": [{"book": "TT", "market": "US500", "deal_id": "X1", "size": 0.01, "entry_ig": 6990.0, "entered": "2026-12-07", "days": 0, "stop_ig": 6800, "k": 1, "want": 0.01, "risk": 1.9, "side": 1}], "pot_now": 373, "entries_ok": True}
def boom(n): raise RuntimeError("yahoo down")
B.job_close(ig, s, "us", boom); print("history down:", ig.orders, "left:", s["pos"]); assert ig.orders == [("close", "X1", 0.01)] and not s["pos"]
print("state file written:", json.load(open(B.STATE))["pos"] == []); print("ledger:", open(B.LEDGER).read().splitlines()[-1])
