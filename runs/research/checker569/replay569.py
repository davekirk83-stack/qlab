"""Checker 569: offline replay of the daily runner (fake IG, local daily data, IG stops simulated on the day's range).
usage: python replay569.py <orig|prop|amend> <demo|live|livebig> <start> <end> <outfile>   No credentials, no network, writes only under checker569/."""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil
ver, mode, start, end, outf = sys.argv[1:6]
ROOT = "/home/claude/qlab"; CK = ROOT + "/runs/research/checker569"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
os.makedirs(CK + "/tmp", exist_ok=True); tmp = tempfile.mkdtemp(prefix="r_", dir=CK + "/tmp"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
if mode.startswith("live"):
    os.environ["IG_MODE"] = "live"; os.environ["IG_DAILY_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"; os.environ["IG_DAILY_LOOSE"] = "1"
    if mode == "livebig":
        c = json.load(open("config/live_pot.json")); c["pot_gbp"] = 20000; c["manual_pause"] = {}; c["book_loss_limits_gbp"] = {}; c["ibs_exception"]["book_loss_limit_gbp"] = 0; c.pop("book_markets", None)
        json.dump(c, open(tmp + "/live_pot.json", "w")); os.environ["LIVE_POT_CFG"] = tmp + "/live_pot.json"
else:
    os.environ["IG_MODE"] = "demo"
    for k, v in (("IG_TPS_KILL", "0.10"), ("IG_FRANCE", "1"), ("IG_RUSSELL", "1"), ("IG_ADD_RULE", "1"), ("IG_CON_MDD", "1")): os.environ[k] = v
path = {"orig": ROOT + "/src/ig_daily_books.py", "prop": CK + "/proposal/ig_daily_books.py", "amend": CK + "/ig_daily_books_amended.py"}[ver]
spec = importlib.util.spec_from_file_location("m", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd, numpy as np
H = {n: m.local(n) for n in m.MKT}
NOW = {"d": dt.date.fromisoformat(start)}; m.utcnow = lambda: dt.datetime.combine(NOW["d"], dt.time(15, 0), tzinfo=dt.timezone.utc)
m.gex_negative = lambda: False
if m.LIVE: m.L.paused = lambda e: (False, "")
REC = []; MIN = {"US500": 0.04, "NQ": 0.01, "WALLST": 0.01, "GOLD": 0.04, "DAX": 0.04, "FTSE": 0.04, "RUT": 0.04, "CAC": 0.04}; E2N = {v[1]: k for k, v in m.MKT.items()}
class Fake:
    dry = False; phase = "open"; n = 0; gone = {}
    def snap(self, epic):
        name = E2N[epic]; h = H[name]; day = pd.Timestamp(NOW["d"])
        if day not in h.index: return {"marketStatus": "CLOSED"}
        b = h.loc[day]; prev = h[h.index < day].close.iloc[-1]
        if self.phase == "open": px = b.open; hi = lo = px
        else: px = b.close; hi, lo = b.high, b.low
        return {"marketStatus": "TRADEABLE", "bid": px - 0.5, "offer": px + 0.5, "netChange": px - prev, "high": hi, "low": lo}
    def min_size(self, epic): return MIN[E2N[epic]]
    def account_notional(self): return float(sum(p["size"] * p["entry_ig"] for p in s["pos"]))
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.n += 1; REC.append(("ORDER", str(NOW["d"]), self.phase, E2N[epic], direction, size, stop_dist, stop_level, limit_dist))
        return {"dealStatus": "ACCEPTED", "dealId": f"D{self.n}", "level": None}
    def sell(self, deal_id, size, direction="SELL"):
        REC.append(("CLOSE", str(NOW["d"]), self.phase, deal_id, direction, size)); return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
    def move_stop(self, *a, **k): return {}
    def open_ids(self): return {p["deal_id"] for p in s["pos"] if p["deal_id"] not in self.gone}
    def closed_level(self, p): return self.gone[p["deal_id"]]
ig = Fake(); hist = lambda n: H[n][H[n].index > pd.Timestamp(NOW["d"]) - pd.Timedelta(days=1100)]
s = m.load_state()
if m.LIVE: s["pot_now"] = m.START_EQ; s["entries_ok"] = True
def stops(day):
    for p in s["pos"]:
        h = H[p["market"]]
        if day not in h.index or p["deal_id"] in ig.gone: continue
        b = h.loc[day]; side = p.get("side", 1); st = p["stop_ig"]; lim = p.get("limit_ig")
        if side == 1 and b.low <= st: ig.gone[p["deal_id"]] = (min(st, b.open), "IG stop")
        elif side == -1 and b.high >= st: ig.gone[p["deal_id"]] = (max(st, b.open), "IG stop")
        elif lim and ((side == 1 and b.high >= lim) or (side == -1 and b.low <= lim)): ig.gone[p["deal_id"]] = (lim, "IG limit")
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
MAXN = [0, None]; SH = [0, None]; EXPO_SKIP = 0
for d in days:
    NOW["d"] = d.date()
    for job, grp in (("open", "eu"), ("open", "us"), ("close", "eu"), ("close", "us")):
        ig.phase = job; m.reconcile(ig, s, d.date()); (m.job_open if job == "open" else m.job_close)(ig, s, grp, hist)
        if job == "open" and grp == "us": stops(d)
    nsh = sum(1 for p in s["pos"] if p.get("side", 1) == -1); 
    if nsh > SH[0]: SH = [nsh, str(d.date()), sorted((p["book"], p["market"]) for p in s["pos"] if p.get("side", 1) == -1)]
    x = m.notional(s) / max(s["eq"], 1)
    if x > MAXN[0]: MAXN = [round(x, 2), str(d.date())]
logs = [x.split(" ", 1)[1] for x in m.LOG]
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
json.dump({"rec": REC, "log": logs, "state": s, "ledger": led, "max_short": SH, "max_expo": MAXN}, open(outf, "w"), default=str, indent=0)
print(ver, mode, "orders", sum(r[0] == "ORDER" for r in REC), "closes", sum(r[0] == "CLOSE" for r in REC), "fails", sum("failed" in x for x in logs), "expo skips", sum("exposure cap" in x for x in logs),
      "idx-risk skips", sum("equity-index risk" in x for x in logs), "one-US skips", sum("one US index" in x for x in logs), "eq", round(s["eq"], 2), "max shorts", SH, "max expo x", MAXN, "BRF in BOOKS", "BRF" in m.BOOKS)
shutil.rmtree(tmp)
