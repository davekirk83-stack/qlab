"""Checker 414 job 1: replay the daily runner offline (fake IG, local daily data) for the version BEFORE and AFTER the RSI4D commit.
usage: python replay.py <before|after> <demo|live|livebig> <start> <end> <outfile>
Records every order sent (open/close), every log line (clock removed) and the final state. No IG credentials, no network."""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil
ver, mode, start, end, outf = sys.argv[1:6]
ROOT = "/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
tmp = tempfile.mkdtemp(prefix="chk426_"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
if mode.startswith("live"):
    os.environ["IG_MODE"] = "live"; os.environ["IG_DAILY_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"; os.environ["IG_DAILY_LOOSE"] = "1"
    if mode == "livebig":   # same config but a big pot and no manual pause, so every live book really trades
        c = json.load(open("config/live_pot.json")); c["pot_gbp"] = 20000; c["manual_pause"] = {}; c["book_loss_limits_gbp"] = {}; c["ibs_exception"]["book_loss_limit_gbp"] = 0
        p = tmp + "/cfg/config"; os.makedirs(p); json.dump(c, open(p + "/live_pot.json", "w")); os.environ["LIVE_POT_CFG"] = p + "/live_pot.json"
else: os.environ["IG_MODE"] = "demo"; os.environ["IG_TPS_KILL"] = "0.10"
path = ROOT + ("/src/ig_daily_books.py" if ver == "after" else "/runs/research/checker426/replay/ig_daily_books_before.py")
spec = importlib.util.spec_from_file_location("m", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd, numpy as np
H = {n: m.local(n) for n in m.MKT}
NOW = {"d": dt.date.fromisoformat(start)}; m.utcnow = lambda: dt.datetime.combine(NOW["d"], dt.time(15, 0), tzinfo=dt.timezone.utc)
m.gex_negative = lambda: os.environ.get("CHK_GEX") == "1"
REC = []; MIN = {"US500": 0.04, "NQ": 0.01, "WALLST": 0.01, "GOLD": 0.04, "DAX": 0.04, "FTSE": 0.04}; E2N = {v[1]: k for k, v in m.MKT.items()}
class Fake:
    dry = False; phase = "open"; n = 0
    def snap(self, epic):
        name = E2N[epic]; h = H[name]; day = pd.Timestamp(NOW["d"])
        if day not in h.index: return {"marketStatus": "CLOSED"}
        b = h.loc[day]; prev = h[h.index < day].close.iloc[-1]
        if self.phase == "open": px = b.open; hi = lo = px
        else: px = b.close; hi, lo = b.high, b.low
        return {"marketStatus": "TRADEABLE", "bid": px - 0.5, "offer": px + 0.5, "netChange": px - prev, "high": hi, "low": lo}
    def min_size(self, epic): return MIN[E2N[epic]]
    def account_notional(self): return 0.0
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.n += 1; REC.append(("ORDER", str(NOW["d"]), self.phase, E2N[epic], direction, size, stop_dist, stop_level, limit_dist))
        return {"dealStatus": "ACCEPTED", "dealId": f"D{self.n}", "level": None}
    def sell(self, deal_id, size, direction="SELL"):
        REC.append(("CLOSE", str(NOW["d"]), self.phase, deal_id, direction, size)); return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
    def move_stop(self, *a, **k): REC.append(("MOVE", str(NOW["d"]), a)); return {}
ig = Fake(); hist = lambda n: H[n][H[n].index > pd.Timestamp(NOW["d"]) - pd.Timedelta(days=1100)]
s = m.load_state()
if m.LIVE: s["pot_now"] = m.START_EQ; s["entries_ok"] = True
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
for d in days:
    NOW["d"] = d.date()
    for job, grp in (("open", "eu"), ("open", "us"), ("close", "eu"), ("close", "us")):
        ig.phase = job; (m.job_open if job == "open" else m.job_close)(ig, s, grp, hist)
logs = [x.split(" ", 1)[1] for x in m.LOG]
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
json.dump({"rec": REC, "log": logs, "state": s, "ledger": led}, open(outf, "w"), default=str, indent=0)
print(ver, mode, "orders", sum(r[0] == "ORDER" for r in REC), "closes", sum(r[0] == "CLOSE" for r in REC), "fails", sum("failed" in x for x in logs), "books", sorted(m.BOOKS))
shutil.rmtree(tmp)
