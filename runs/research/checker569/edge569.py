"""Checker 569: crash paths and order shape for BRF on the amended runner (demo, fake IG)."""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil
ROOT = "/home/claude/qlab"; CK = ROOT + "/runs/research/checker569"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
os.makedirs(CK + "/tmp", exist_ok=True); tmp = tempfile.mkdtemp(prefix="e_", dir=CK + "/tmp"); os.environ["IG_OUT"] = tmp; os.environ["IG_MODE"] = "demo"
spec = importlib.util.spec_from_file_location("m", CK + "/" + sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd, numpy as np
H = {n: m.local(n) for n in m.MKT}; NOW = {"d": dt.date(2022, 8, 1)}; m.utcnow = lambda: dt.datetime.combine(NOW["d"], dt.time(15, 0), tzinfo=dt.timezone.utc); m.gex_negative = lambda: False
E2N = {v[1]: k for k, v in m.MKT.items()}; REC = []
class Fake:
    dry = False; n = 0
    def snap(self, epic):
        h = H[E2N[epic]]; day = pd.Timestamp(NOW["d"]); b = h.loc[day]; prev = h[h.index < day].close.iloc[-1]
        return {"marketStatus": "TRADEABLE", "bid": b.open - 0.5, "offer": b.open + 0.5, "netChange": b.open - prev, "high": b.open, "low": b.open}
    def min_size(self, epic): return 0.04
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.n += 1; REC.append((E2N[epic], direction, size, stop_dist, stop_level, limit_dist)); return {"dealStatus": "ACCEPTED", "dealId": f"D{self.n}", "level": None}
    def sell(self, deal_id, size, direction="SELL"): REC.append(("CLOSE", deal_id, direction, size)); return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
    def move_stop(self, *a, **k): return {}
ig = Fake()
def run(lab, hist, pos=None, day=dt.date(2022, 8, 1)):
    NOW["d"] = day; m.LOG.clear(); REC.clear(); s = {"eq": 500.0, "pos": pos or [], "start": "x"}
    m.job_open(ig, s, "us", hist); m.job_open(ig, s, "eu", hist)
    print(f"-- {lab}: orders {[r for r in REC]}"); print("   fails:", sum("failed" in x for x in m.LOG), "| regime lines:", [x[9:90] for x in m.LOG if "REGIME" in x or "regime" in x], "| BRF:", [x[9:130] for x in m.LOG if "BRF" in x]); return s
full = lambda n: H[n][H[n].index > pd.Timestamp(NOW["d"]) - pd.Timedelta(days=1100)]
s = run("normal day 1 Aug 2022 (US 500 below its 200-day, rally)", full)
for p in s["pos"]:
    if p["book"] in ("BRF",): print("   state:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in p.items() if k in ("book", "market", "size", "entry_ig", "stop_ig", "want", "risk", "side")}, "stop above entry:", p["stop_ig"] > p["entry_ig"])
# close path P&L sign for a short
p = dict(s["pos"][0]) if s["pos"] else None
brf = [q for q in s["pos"] if q["book"] == "BRF"][0]; e0 = s["eq"]; m.close_pos(ig, s, brf, brf["entry_ig"] - 100, "test", NOW["d"]); print("   close 100 pts BELOW a short's entry ->  GBP", round(s["eq"] - e0, 3), "(want", round(brf["want"], 4), ") closing order:", REC[-1])
short = lambda k: (lambda n: H[n][H[n].index < pd.Timestamp(NOW["d"]) + pd.Timedelta(days=1)].iloc[-k:])
run("150 rows of history (no 200-day)", short(150))
run("12 rows of history (no ATR, no 200-day)", short(12))
run("3 rows", short(3))
def nous(n):
    if n == "US500": raise RuntimeError("no US500 history")
    return full(n)
run("US 500 history missing", nous)
held = [{"book": "BRF", "market": "DAX", "deal_id": "X1", "size": 0.04, "entry_ig": 13400.0, "entered": "2022-07-20", "days": 0, "stop_ig": 14000.0, "k": 1, "want": 0.01, "risk": 0.0, "side": -1}]
s = run("existing BRF short, 12 rows of history (RSI ok, no ATR)", short(12), pos=[dict(held[0])]); print("   still held:", [(q["book"], q["market"], q["days"]) for q in s["pos"]])
s = run("existing BRF short, 3 rows", short(3), pos=[dict(held[0])]); print("   still held:", [(q["book"], q["market"], q["days"]) for q in s["pos"]])
s = run("existing BRF short entered 18 Jul, normal history, 1 Aug (10th day)", full, pos=[dict(held[0], entered="2022-07-18")]); print("   held:", [(q["book"], q["market"], q["days"], q["entered"]) for q in s["pos"]])
shutil.rmtree(tmp)
