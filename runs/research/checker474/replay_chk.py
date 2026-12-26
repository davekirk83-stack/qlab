"""CHECKER 470 variant of src/research/replay_pot.py with the account-wide rules the original leaves out actually applied:
(1) pot compounds: pot_now = start + closed result + open result marked at the job's price, refreshed before every job (as main() does live);
(2) the 5x exposure cap sees every open position (the original's account_notional() returns 0, so it only ever tested one trade alone);
(3) the -4% day stop and the account floor (Pot.entries_ok logic: day measured from the first job of the day; floor = tier floor x pot_gbp);
(4) risk_per_trade by tier and the TPS book stop (tps_check) run before every job.
extra arg 6 = starting pot in pounds (402.84 = the live pot on 25 Dec). Everything else is the original, unchanged.

Original docstring: Checker 467: my own offline replay of the live daily runner (src/ig_daily_books.py, live config, big pot) 2010-2026,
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
os.environ["IG_MODE"] = "live"; os.environ["IG_DAILY_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"; os.environ["IG_DAILY_LOOSE"] = "1"
os.environ["LIVE_POT_CFG"] = sys.argv[5]   # pot-share test: the given live config, REAL pot (no big-pot override, pauses and loss limits as written)
spec = importlib.util.spec_from_file_location("m", ROOT + "/src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd
H = {n: m.local(n) for n in m.MKT}
# ---- checker 474 options (env): CHK_FTSE=proxy -> FTSE open (Yahoo's is the previous close on 95% of days) replaced by previous close x (1 + beta x DAX overnight gap);
# CHK_CAP=1 -> history handed to the runner is cut at the replay day (look-ahead test: the ledger must not change)
if os.environ.get("CHK_FTSE") == "proxy":
    _f, _d = H["FTSE"], H["DAX"]; _rf, _rd = _f.close.pct_change(), _d.close.pct_change().reindex(_f.index)
    _ok = _rf.notna() & _rd.notna(); _beta = float((_rf[_ok] * _rd[_ok]).sum() / (_rd[_ok] ** 2).sum())
    _gap = (_d.open / _d.close.shift() - 1).reindex(_f.index).fillna(0.0)
    _f["open"] = (_f.close.shift() * (1 + _beta * _gap)).fillna(_f.open); print("FTSE open proxy, beta", round(_beta, 3), flush=True)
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
    def account_notional(self): return float(sum(p["size"] * p["entry_ig"] for p in S["pos"]))
    class _IG:
        def fetch_open_positions(self_):
            out = []
            for p in S["pos"]:
                out.append({"position": {"dealId": p["deal_id"], "size": p["size"], "level": p["entry_ig"]}, "market": {"bid": mark(p["market"])}})
            return {"positions": out}
    ig = _IG()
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

def mark(name):
    h = H[name]; day = pd.Timestamp(CLOCK["d"])
    if day in h.index: return float(h.loc[day].open if ig.phase == "open" else h.loc[day].close)
    return float(h.close[h.index < day].iloc[-1])
START = float(sys.argv[6]); DAYLOG = []; NOFF = {"day": 0, "floor": 0}
def account(s):
    """whole-account refresh before a job, as main() does on live"""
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
    m.log(f"ACCOUNT pot {pot:.2f} today {today:+.2f} notional {ig.account_notional():.0f} ({ig.account_notional() / pot:.2f}x) entries {'on' if ok else 'OFF: ' + why}")
ig = Broker(); hist = (lambda n: H[n][(H[n].index > pd.Timestamp(CLOCK["d"]) - pd.Timedelta(days=1100)) & (H[n].index <= pd.Timestamp(CLOCK["d"]))]) if os.environ.get("CHK_CAP") == "1" else (lambda n: H[n][H[n].index > pd.Timestamp(CLOCK["d"]) - pd.Timedelta(days=1100)])
s = m.load_state(); s["eq"] = START; s["pot_now"] = START; s["entries_ok"] = True; S = s
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
nstop = 0
for d in days:
    CLOCK["d"] = d.date()
    if stops: nstop += run_stops(s, "gap")
    ig.phase = "open"; account(s); m.job_open(ig, s, "eu", hist); account(s); m.job_open(ig, s, "us", hist)
    if stops: nstop += run_stops(s, "day")
    ig.phase = "close"; account(s); m.job_close(ig, s, "eu", hist); account(s); m.job_close(ig, s, "us", hist)
    DAYLOG.append((str(CLOCK["d"]), round(s["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in s["pos"]), 2), round(ig.account_notional(), 1), len(s["pos"]), sum(p["market"] in m.IDX for p in s["pos"])))
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
json.dump({"orders": ORDERS, "ledger": led, "open_at_end": s["pos"], "books": sorted(m.BOOKS), "stops_hit": nstop,
           "fails": sum("failed" in x for x in m.LOG), "daylog": DAYLOG, "noff": NOFF, "start": START}, open(outf, "w"), default=str)
print("stops", stops, "orders", len(ORDERS), "ledger rows", led.count("\n") - 1, "entries-off job runs", NOFF, "stops hit", nstop, "fails", sum("failed" in x for x in m.LOG))
shutil.rmtree(tmp)
