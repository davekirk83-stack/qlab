"""CHECKER 545: offline replay of a given copy of the daily runner (original src/ig_daily_books.py or a patched copy), in LIVE or DEMO mode.
Built on runs/research/checker470/replay_fix.py (same fake broker, same stop model, same account refresh on live). Additions:
  - the runner file to load is an argument, so the original and a patched copy are driven by exactly the same harness;
  - demo mode (IG_MODE=demo with the demo workflow's flags: IG_TPS_KILL=0.10, IG_FRANCE=1, IG_RUSSELL=1, IG_ADD_RULE=1; demo minimum stakes);
  - every call of open_pos() is recorded with its book, the job, and (if refused) the runner's own SKIP line;
  - the full runner log is hashed (and written to the path in R545_LOG, outside the repo) so two runs can be compared byte for byte.
usage: python3 -B replay545.py <runner.py> <live|demo> <from> <to> <out.json> [live cfg json] [start pot]
No network, no IG login; fills at mid (no spread, no funding); a stop is hit on a gap at the open or on the day's low (daily bars)."""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil, hashlib, io, contextlib
sys.dont_write_bytecode = True
modpath, mode, start, end, outf = sys.argv[1:6]
ROOT = "/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
tmp = tempfile.mkdtemp(prefix="chk545_"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
for k in ("IG_FRANCE", "IG_RUSSELL", "IG_ADD_RULE", "IG_TPS_KILL", "IG_DAILY_LOOSE", "IG_DAILY_LIVE_CONFIRMED", "LIVE_POT_CFG"): os.environ.pop(k, None)
if mode == "live":
    os.environ["IG_MODE"] = "live"; os.environ["IG_DAILY_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"; os.environ["IG_DAILY_LOOSE"] = "1"
    os.environ["LIVE_POT_CFG"] = sys.argv[6]; START = float(sys.argv[7])
    MINSZ = {"US500": 0.01, "NQ": 0.01, "WALLST": 0.01, "GOLD": 0.01, "DAX": 0.01, "FTSE": 0.01}
else:
    os.environ["IG_MODE"] = "demo"; os.environ.update({"IG_TPS_KILL": "0.10", "IG_FRANCE": "1", "IG_RUSSELL": "1", "IG_ADD_RULE": "1"}); START = float(sys.argv[7]) if len(sys.argv) > 7 else 500.0
    MINSZ = {"US500": 0.04, "NQ": 0.01, "WALLST": 0.04, "GOLD": 1.0, "DAX": 0.04, "FTSE": 0.04, "RUT": 0.04, "CAC": 0.04}   # sizes the demo account has dealt (runs/ig_daily/trades.csv, last_us_close.log)
spec = importlib.util.spec_from_file_location("m", modpath); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd
LIVE = mode == "live"; assert m.LIVE == LIVE
H = {n: m.local(n) for n in m.MKT}
CLOCK = {"d": dt.date.fromisoformat(start)}; JOB = {"j": ""}
m.utcnow = lambda: dt.datetime.combine(CLOCK["d"], dt.time(15, 0), tzinfo=dt.timezone.utc)
m.gex_negative = lambda: False
EPIC2NAME = {v[1]: k for k, v in m.MKT.items()}
ORDERS = []; CALLS = []; EXPO = []
_log0 = m.log
def _log(*a):
    s_ = f"{CLOCK['d']} {JOB['j']} " + " ".join(str(x) for x in a); m.LOG.append(s_)
m.log = _log
_op = m.open_pos
def _wrap(ig_, s_, book, name, *a, **kw):
    n0 = len(m.LOG); held = [(q["book"], q["market"]) for q in s_["pos"]]
    p = _op(ig_, s_, book, name, *a, **kw)
    why = "" if p else next((x for x in reversed(m.LOG[n0:]) if "SKIP" in x or "LOSS LIMIT" in x or "REJECTED" in x), "?")
    CALLS.append({"d": str(CLOCK["d"]), "job": JOB["j"], "book": book, "mkt": name, "ok": bool(p), "why": why.split(" ", 2)[-1] if why else "",
                  "size": p["size"] if p else None, "want": p["want"] if p else None, "risk": p.get("risk") if p else None, "entry": p["entry_ig"] if p else None,
                  "stop": p["stop_ig"] if p else None, "held_before": held, "eq": s_["eq"], "ntl_after": m.notional(s_), "idxrisk_after": sum(q.get("risk", 0.0) for q in s_["pos"] if q["market"] in m.IDX)})
    return p
m.open_pos = _wrap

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
    def account_notional(self): return float(sum(p["size"] * p["entry_ig"] for p in S["pos"]))
    class _IG:
        def fetch_open_positions(self_):
            return {"positions": [{"position": {"dealId": p["deal_id"], "size": p["size"], "level": p["entry_ig"]}, "market": {"bid": mark(p["market"])}} for p in S["pos"]]}
    ig = _IG()
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.seq += 1; ORDERS.append((str(CLOCK["d"]), JOB["j"], EPIC2NAME[epic], direction, size, stop_dist, stop_level, limit_dist))
        return {"dealStatus": "ACCEPTED", "dealId": f"X{self.seq}", "level": None}
    def sell(self, deal_id, size, direction="SELL"):
        ORDERS.append((str(CLOCK["d"]), JOB["j"], "close", deal_id, direction, size)); return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
    def move_stop(self, *a, **k): ORDERS.append((str(CLOCK["d"]), JOB["j"], "move_stop", str(a))); return {}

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
        m.LOG.append(f"{CLOCK['d']} stop-{phase} {p['book']} {p['market']} {lvl}")
    return n
def mark(name):
    h = H[name]; day = pd.Timestamp(CLOCK["d"])
    if day in h.index: return float(h.loc[day].open if ig.phase == "open" else h.loc[day].close)
    return float(h.close[h.index < day].iloc[-1])
NOFF = {"day": 0, "floor": 0}
def account(s, job):
    JOB["j"] = job
    if not LIVE: return
    pot = s["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in s["pos"])
    if s.get("day") != str(CLOCK["d"]): s["day"], s["acc_day"] = str(CLOCK["d"]), pot
    today = pot - s["acc_day"]; ch = pot - m.L.POT; s["pot_now"] = pot; ok, why = True, ""
    FL = float(m.L.tier(m.L.POT).get("floor", m.L.FLOOR))
    if ch < -FL * m.L.POT: ok, why = False, f"books down {-ch:.2f} since start (floor): back to paper"; NOFF["floor"] += 1
    elif today < -m.L.DAY_STOP * (pot - today): ok, why = False, f"books down {-today:.2f} today (day stop): no new entries today"; NOFF["day"] += 1
    s["entries_ok"], s["stop_why"] = ok, why
    m.RISK = float(m.L.tier(pot)["risk_per_trade"])
    try: m.tps_check(ig, s, hist)
    except Exception as e: m.log("tps_check failed", e)
    m.log(f"ACCOUNT pot {pot:.2f} today {today:+.2f} notional {ig.account_notional():.0f} entries {'on' if ok else 'OFF: ' + why}")
ig = Broker(); hist = lambda n: H[n][H[n].index > pd.Timestamp(CLOCK["d"]) - pd.Timedelta(days=1100)]
s = m.load_state(); s["eq"] = START; s["pot_now"] = START; s["entries_ok"] = True; S = s
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
nstop = 0; DAYLOG = []
with contextlib.redirect_stdout(io.StringIO()):
    for d in days:
        CLOCK["d"] = d.date()
        nstop += run_stops(s, "gap")
        ig.phase = "open"; account(s, "eu_open"); m.job_open(ig, s, "eu", hist); account(s, "us_open"); m.job_open(ig, s, "us", hist)
        nstop += run_stops(s, "day")
        ig.phase = "close"; account(s, "eu_close"); m.job_close(ig, s, "eu", hist); account(s, "us_close"); m.job_close(ig, s, "us", hist)
        held = [(p["book"], p["market"]) for p in s["pos"]]
        DAYLOG.append((str(CLOCK["d"]), round(s["eq"], 4), round(m.notional(s), 2), round(float(sum(p["size"] * p["entry_ig"] for p in s["pos"])), 2),
                       round(sum(q.get("risk", 0.0) for q in s["pos"] if q["market"] in m.IDX), 3), held))
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
logtxt = "\n".join(m.LOG) + "\n"
sha = lambda x: hashlib.sha256(x.encode()).hexdigest()
res = {"runner": modpath, "mode": mode, "from": start, "to": end, "start": START, "books": sorted(m.BOOKS), "n_orders": len(ORDERS), "ledger_rows": led.count("\n") - 1,
       "sha_orders": sha(json.dumps(ORDERS)), "sha_ledger": sha(led), "sha_log": sha(logtxt), "sha_state": sha(json.dumps(s, default=str, sort_keys=True)), "log_lines": len(m.LOG),
       "fails": sum("failed" in x for x in m.LOG), "stops_hit": nstop, "noff": NOFF, "end_eq": s["eq"], "orders": ORDERS, "ledger": led, "calls": CALLS, "daylog": DAYLOG, "open_at_end": s["pos"]}
json.dump(res, open(outf, "w"), default=str)
if os.environ.get("R545_LOG"): open(os.environ["R545_LOG"], "w").write(logtxt)
print(mode, os.path.basename(modpath), start, end, "books", len(m.BOOKS), "orders", len(ORDERS), "ledger rows", res["ledger_rows"], "log lines", len(m.LOG), "fails", res["fails"], "stops", nstop, "noff", NOFF, "end eq", round(s["eq"], 2))
print(" sha orders", res["sha_orders"][:16], "ledger", res["sha_ledger"][:16], "log", res["sha_log"][:16], "state", res["sha_state"][:16])
shutil.rmtree(tmp)
