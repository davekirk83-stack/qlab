"""Checker 467: my own offline replay of the live daily runner (src/ig_daily_books.py, live config, big pot) 2010-2026,
WITH the protective stops the runner attaches to every order actually enforced.

The checker428 harness never triggers a stop: its fake broker accepts stop_dist / stop_level and then ignores them, so a trade that
falls through its 3 ATR / 5 ATR stop and later recovers is booked at the recovered price. Live, IG closes it at the stop.

usage: python replay_pot.py <stops 0|1> <start> <end> <out.json> <live_pot config json>   (doc 470: copy of checker 467's stop-enforcing replay, real pot, 0.01 minimum stakes)
Stop model (daily bars): gap through the stop at the open -> out at the open; otherwise low <= stop during the day -> out at the stop.
A position opened at today's close cannot be stopped today. Fills at mid (no spread), exactly like checker428, so the two ledgers differ
only by the stops. No IG credentials, no network, nothing written inside the repo except the outfile path given."""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil
sys.dont_write_bytecode = True
stops, start, end, outf = sys.argv[1] == "1", sys.argv[2], sys.argv[3], sys.argv[4]
ROOT = "/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
tmp = tempfile.mkdtemp(prefix="chk467_"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
os.environ["IG_MODE"] = "demo"; os.environ["IG_DAILY_LOOSE"] = "1"
os.environ["LIVE_POT_CFG"] = sys.argv[5]   # pot-share test: the given live config, REAL pot (no big-pot override, pauses and loss limits as written)
spec = importlib.util.spec_from_file_location("m", ROOT + "/src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd
H = {n: m.local(n) for n in m.MKT}
CLOCK = {"d": dt.date.fromisoformat(start)}
m.utcnow = lambda: dt.datetime.combine(CLOCK["d"], dt.time(15, 0), tzinfo=dt.timezone.utc)
m.gex_negative = lambda: False
MINSZ = {"US500": 0.01, "NQ": 0.01, "WALLST": 0.01, "GOLD": 0.01, "DAX": 0.01, "FTSE": 0.01}   # the live account has dealt 0.01 on each of these
EPIC2NAME = {v[1]: k for k, v in m.MKT.items()}
ORDERS = []

class Broker:
    dry = False; phase = "open"; seq = 0
    def snap(self, epic):
        name = EPIC2NAME[epic]; h = H[name]; day = pd.Timestamp(CLOCK["d"])
        if day not in h.index: return {"marketStatus": "CLOSED"}
        bar = h.loc[day]; prev = h.close[h.index < day].iloc[-1]
        px = bar.open if self.phase == "open" else bar.close
        hi, lo = (px, px) if self.phase == "open" else (bar.high, bar.low)
        return {"marketStatus": "TRADEABLE", "bid": px - 0.5, "offer": px + 0.5, "netChange": px - prev, "high": hi, "low": lo}
    def min_size(self, epic): return MINSZ[EPIC2NAME[epic]]
    def account_notional(self): return 0.0
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.seq += 1; ORDERS.append((str(CLOCK["d"]), self.phase, EPIC2NAME[epic], direction, size, stop_dist, stop_level))
        return {"dealStatus": "ACCEPTED", "dealId": f"X{self.seq}", "level": None}
    def sell(self, deal_id, size, direction="SELL"): return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
    def move_stop(self, *a, **k): return {}

def run_stops(s, phase):
    day = pd.Timestamp(CLOCK["d"]); n = 0
    for p in list(s["pos"]):
        h = H[p["market"]]
        if day not in h.index or p.get("side", 1) != 1: continue
        bar = h.loc[day]; stop = float(p["stop_ig"]); lvl = None
        if phase == "gap" and bar.open <= stop: lvl = float(bar.open)
        if phase == "day" and bar.low <= stop: lvl = stop
        if lvl is None: continue
        pnl = (lvl - p["entry_ig"]) * p.get("want", p["size"]); s["eq"] += pnl; s["pos"].remove(p); n += 1
        if p["book"] == "TPS": s.setdefault("tps", {}); s["tps"]["realised"] = s["tps"].get("realised", 0.0) + pnl
        m.ledger({"closed": day.date(), "book": p["book"], "market": p["market"], "entered": p["entered"], "entry": p["entry_ig"], "exit": round(lvl, 2),
                  "size": p["size"], "pnl_gbp": round(pnl, 2), "days": p.get("days", 0), "why": "IG stop" + (" (gap)" if phase == "gap" else "")})
    return n

_op = m.open_pos; SNAP = {}
def _wrap(*a, **k):
    q = _op(*a, **k)
    if q is not None and (k.get("extra") or {}).get("is_add") and "armed" in SNAP: SNAP["disk"] = open(m.STATE).read(); SNAP["n"] = SNAP.get("n", 0) + 1
    return q
m.open_pos = _wrap; SNAP["armed"] = 1
ig = Broker(); hist = lambda n: H[n][H[n].index > pd.Timestamp(CLOCK["d"]) - pd.Timedelta(days=1100)]
s = m.load_state(); s["pot_now"] = m.START_EQ; s["entries_ok"] = True
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
nstop = 0; DONE = {}
for d in days:
    CLOCK["d"] = d.date()
    if stops: nstop += run_stops(s, "gap")
    ig.phase = "open"; SNAP.pop("disk", None); n0 = len(ORDERS); m.job_open(ig, s, "eu", hist); m.job_open(ig, s, "us", hist)
    if "disk" in SNAP:
        open(m.STATE, "w").write(SNAP.pop("disk")); s2 = m.load_state(); del SNAP["armed"]; n1 = len(ORDERS); m.job_open(ig, s2, "eu", hist); m.job_open(ig, s2, "us", hist)
        print("CRASHTEST open", CLOCK["d"], "adds held after the rerun:", [(p["book"], p["market"], p["entered"], p["size"]) for p in s2["pos"] if p.get("is_add")], "orders in rerun", ORDERS[n1:]); sys.exit(0) if DONE.get("close") else DONE.update(open=1); SNAP["armed"] = 1; del ORDERS[n1:]; m.save_state(s)
    if stops: nstop += run_stops(s, "day")
    ig.phase = "close"; SNAP.pop("disk", None); m.job_close(ig, s, "eu", hist); m.job_close(ig, s, "us", hist)
    if "disk" in SNAP:
        open(m.STATE, "w").write(SNAP.pop("disk")); s2 = m.load_state(); del SNAP["armed"]; n1 = len(ORDERS); m.job_close(ig, s2, "eu", hist); m.job_close(ig, s2, "us", hist)
        print("CRASHTEST close", CLOCK["d"], "adds held after the rerun:", [(p["book"], p["market"], p["entered"], p["size"]) for p in s2["pos"] if p.get("is_add")], "orders in rerun", ORDERS[n1:]); sys.exit(0) if DONE.get("open") else DONE.update(close=1); SNAP["armed"] = 1; del ORDERS[n1:]; m.save_state(s)
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
json.dump({"orders": ORDERS, "ledger": led, "open_at_end": s["pos"], "books": sorted(m.BOOKS), "stops_hit": nstop,
           "fails": sum("failed" in x for x in m.LOG)}, open(outf, "w"), default=str)
print("stops", stops, "orders", len(ORDERS), "ledger rows", led.count("\n") - 1, "stops hit", nstop, "fails", sum("failed" in x for x in m.LOG))
shutil.rmtree(tmp)
