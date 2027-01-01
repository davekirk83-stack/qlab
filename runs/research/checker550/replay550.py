"""CHECKER 550 copy of checker549/replay549.py with two additions (C550_SRC, C550_TH; see below). Original header:
DOC 537 copy of checker 529's replay529b.py with the dealer-gamma rule by date (see the G537 block). Original header:
CHECKER 529: my copy of runs/research/checker470/replay_fix.py (the live daily runner src/ig_daily_books.py driven day by day offline) with
four additions, all OFF unless asked for, so that with none of them it must reproduce replay_fix.py row for row:
  C529_SPREAD lo|hi: IG's spread in points (repo figures): buys fill at mid + half, sells at mid - half (stop exits are left at the stop level)
  C529_FIN   ff = (US policy rate that month + 2.5%) a year on the marked value of every position held overnight, per calendar night; or a number (0.064)
  C529_INTRA stake (pounds a point) of a US Tech 100 intraday position assumed open whenever the daily runner checks the 5x cap (0.01 = one minimum lot)
  always:    the runner's SKIP / fit-skip / LOSS LIMIT log lines are kept with their date and job, the day-stop and floor dates are kept,
             and exposure is measured straight after every accepted order (notional at entry prices / pot marked at that moment).
replay529b.py adds two more, for the question "what does TODAY's 395-pound account do under these rules":
  C529_MINSCALE=1  IG's minimum stake (and the spread in points) scaled by today's price / the price then, so that one minimum lot is the same
                   share of a 395-pound pot on every date as it is on 28 Dec 2026 (US Tech 100 0.01 a point = 279 pounds = 0.7x the pot)
  C529_RESET=395   on the first trading day of each calendar year the account is set back to this many pounds (profit taken out / loss topped up);
                   the cash moved is logged and left out of the returns
usage: python3 replay529b.py 1 <from> <to> <out.json> <cfg.json> <start pot>"""
import os, sys, json, importlib.util, datetime as dt, tempfile, shutil
sys.dont_write_bytecode = True
stops, start, end, outf = sys.argv[1] == "1", sys.argv[2], sys.argv[3], sys.argv[4]
SPREAD = os.environ.get("C529_SPREAD", ""); FIN = os.environ.get("C529_FIN", ""); INTRA = float(os.environ.get("C529_INTRA", "0"))
SP = {"lo": {"US500": 0.4, "NQ": 1.0, "WALLST": 2.4, "DAX": 1.4, "FTSE": 1.0, "GOLD": 0.3}, "hi": {"US500": 0.6, "NQ": 2.0, "WALLST": 4.0, "DAX": 2.0, "FTSE": 2.0, "GOLD": 0.6}}.get(SPREAD)   # IG spread in points, the repo's own figures (src/research/recost_record.py)
RT = bool(SP)
ROOT = "/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
tmp = tempfile.mkdtemp(prefix="chk529_"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
os.environ["IG_MODE"] = "live"; os.environ["IG_DAILY_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"; os.environ["IG_DAILY_LOOSE"] = "1"
os.environ["LIVE_POT_CFG"] = sys.argv[5]
spec = importlib.util.spec_from_file_location("m", os.environ.get("C550_SRC", ROOT + "/src/ig_daily_books.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import pandas as pd, math
# ---- checker 550: C550_TH="US500:0.10,NQ:0.15" overrides the IBS entry threshold per market AFTER the module is loaded (the runner reads the module
# global IBS_TH at call time); unset = the file's own IBS_TH. C550_SRC = path of the runner file to drive (default src/ig_daily_books.py).
_th = {k: float(v) for k, v in (x.split(":") for x in os.environ.get("C550_TH", "").split(",") if x)}
if _th:
    _orig_th = m.IBS_TH; m.IBS_TH = lambda name: _th.get(name, _orig_th(name))
H = {n: m.local(n) for n in m.MKT}
CLOCK = {"d": dt.date.fromisoformat(start)}
m.utcnow = lambda: dt.datetime.combine(CLOCK["d"], dt.time(15, 0), tzinfo=dt.timezone.utc)
# ---- doc 537: the dealer-gamma rule, by date, in four modes (G537): OFF (no rule), LIVE (the live code as it stands), HALF (half the stake in whole
# minimum lots, never below one lot: one lot stays one lot), HALFSKIP (half where that is at least one lot, else skip)
G537 = os.environ.get("G537", "OFF"); _gx = pd.read_csv(ROOT + "/runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date").gex
def _neg():
    x = _gx[_gx.index < pd.Timestamp(CLOCK["d"])]   # the latest reading before today (yesterday's close), no older than 5 days
    return bool(len(x) and (pd.Timestamp(CLOCK["d"]) - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
GLOG = []
# ---- checker 549: extra modes. LAG2 = the reading two sessions back (what live sees when the recorder has not fetched yesterday's row in time; also doc 260's lag);
# OWN = our own recorder's answer as the live gate read it at the US open (gate_by_day.csv, 23 Nov - 31 Dec 2026), SqueezeMetrics T-1 on every other date.
def _neg2():
    x = _gx[_gx.index < pd.Timestamp(CLOCK["d"])].iloc[:-1]
    return bool(len(x) and (pd.Timestamp(CLOCK["d"]) - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
_own = {}
if G537 == "OWN":
    _o = pd.read_csv(ROOT + "/runs/research/checker549/gate_by_day.csv"); _own = {str(t): (str(v) == "True") for t, v in zip(_o["T"], _o["own_neg"])}
CALLS = []
def _gate():
    r = _neg() if G537 == "LIVE" else _neg2() if G537 == "LAG2" else _own.get(str(CLOCK["d"]), _neg()) if G537 == "OWN" else False
    CALLS.append((str(CLOCK["d"]), JOB["j"], bool(r), bool(_neg()), bool(_neg2()))); return r
m.gex_negative = _gate
if G537 in ("HALF", "HALFSKIP"):
    _op = m.open_pos
    def _wrap(ig_, s_, book, name, epic, size, mid, k, stop_pts=None, stop_level=None, extra=None, want=None, risk=None, side=1, limit_pts=None):
        if book in m.DIP_BOOKS and name in m.IDX and _neg():
            mn = ig_.min_size(epic); half = math.floor(size * 0.5 / mn + 1e-9) * mn
            if half < mn - 1e-12:
                if G537 == "HALFSKIP": m.log(f"SKIP {book} {name}: gamma negative and half a minimum lot cannot be dealt"); return None
                half = mn
            half = round(half, 6); risk = risk * half / size if risk is not None else None; GLOG.append((str(CLOCK["d"]), book, name, size, half)); size = half; want = half
        return _op(ig_, s_, book, name, epic, size, mid, k, stop_pts=stop_pts, stop_level=stop_level, extra=extra, want=want, risk=risk, side=side, limit_pts=limit_pts)
    m.open_pos = _wrap
MINSZ = {"US500": 0.01, "NQ": 0.01, "WALLST": 0.01, "GOLD": 0.01, "DAX": 0.01, "FTSE": 0.01}
EPIC2NAME = {v[1]: k for k, v in m.MKT.items()}
MINSCALE = os.environ.get("C529_MINSCALE", "") == "1"; RESET = float(os.environ.get("C529_RESET", "0"))
PREF = {n: float(H[n].close.iloc[-1]) for n in H}
def scale(name):
    if not MINSCALE: return 1.0
    h = H[name]; return PREF[name] / float(h.close[h.index < pd.Timestamp(CLOCK["d"])].iloc[-1])
ORDERS = []; KEPT = []; POSTX = []; JOB = {"j": ""}
_log0 = m.log
def _log(*a):
    s_ = " ".join(str(x) for x in a)
    if s_.startswith("SKIP") or "skip" in s_ or "LOSS LIMIT" in s_ or "REJECTED" in s_ or "TPS STOP" in s_ or "TPS RESTART" in s_: KEPT.append((str(CLOCK["d"]), JOB["j"], s_[:160]))
    m.LOG.append(s_) if "failed" in s_ else None
m.log = _log

class Broker:
    dry = False; phase = "open"; seq = 0
    def px(self, name):
        h = H[name]; day = pd.Timestamp(CLOCK["d"])
        if day not in h.index: return None
        bar = h.loc[day]; return float(bar.open if self.phase == "open" else bar.close)
    def snap(self, epic):
        name = EPIC2NAME[epic]; h = H[name]; day = pd.Timestamp(CLOCK["d"])
        if day not in h.index: return {"marketStatus": "CLOSED"}
        bar = h.loc[day]; prev = h.close[h.index < day].iloc[-1]
        px = bar.open if self.phase == "open" else bar.close
        hi, lo = (px, px) if self.phase == "open" else (bar.high, bar.low)
        return {"marketStatus": "TRADEABLE", "bid": px - 0.5, "offer": px + 0.5, "netChange": px - prev, "high": hi, "low": lo}
    def min_size(self, epic): return round(MINSZ[EPIC2NAME[epic]] * scale(EPIC2NAME[epic]), 4)
    def account_notional(self):
        x = float(sum(p["size"] * p["entry_ig"] for p in S["pos"]))
        if INTRA: x += INTRA * scale("NQ") * mark("NQ")
        return x
    class _IG:
        def fetch_open_positions(self_):
            out = []
            for p in S["pos"]:
                out.append({"position": {"dealId": p["deal_id"], "size": p["size"], "level": p["entry_ig"]}, "market": {"bid": mark(p["market"])}})
            return {"positions": out}
    ig = _IG()
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        self.seq += 1; name = EPIC2NAME[epic]; ORDERS.append((str(CLOCK["d"]), self.phase, name, direction, size, stop_dist, stop_level))
        lvl = self.px(name) + SP[name] / scale(name) / 2 if RT else None
        pot = S["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in S["pos"])
        ntl = float(sum(p["size"] * p["entry_ig"] for p in S["pos"])) + size * self.px(name)
        POSTX.append((str(CLOCK["d"]), JOB["j"], name, size, round(ntl, 1), round(pot, 2), round(S.get("pot_now", 0), 2)))
        return {"dealStatus": "ACCEPTED", "dealId": f"X{self.seq}", "level": lvl}
    def sell(self, deal_id, size, direction="SELL"):
        if not RT: return {"dealStatus": "ACCEPTED", "level": None, "profit": None}
        p = [p for p in S["pos"] if p["deal_id"] == deal_id][0]
        return {"dealStatus": "ACCEPTED", "level": self.px(p["market"]) - SP[p["market"]] / scale(p["market"]) / 2, "profit": None}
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
START = float(sys.argv[6]); DAYLOG = []; NOFF = {"day": 0, "floor": 0}; OFFDAYS = {"day": [], "floor": []}; FINPAID = {"gbp": 0.0}
def account(s, job):
    JOB["j"] = job
    pot = s["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in s["pos"])
    if s.get("day") != str(CLOCK["d"]): s["day"], s["acc_day"] = str(CLOCK["d"]), pot
    today = pot - s["acc_day"]; ch = pot - m.L.POT; s["pot_now"] = pot; ok, why = True, ""
    FL = float(m.L.tier(m.L.POT).get("floor", m.L.FLOOR))
    if ch < -FL * m.L.POT: ok, why = False, f"books down {-ch:.2f} since start (floor): back to paper"; NOFF["floor"] += 1; OFFDAYS["floor"].append((str(CLOCK["d"]), job))
    elif today < -m.L.DAY_STOP * (pot - today): ok, why = False, f"books down {-today:.2f} today (day stop): no new entries today"; NOFF["day"] += 1; OFFDAYS["day"].append((str(CLOCK["d"]), job, round(today, 2), round(pot, 2)))
    s["entries_ok"], s["stop_why"] = ok, why
    m.RISK = float(m.L.tier(pot)["risk_per_trade"])
    try: m.tps_check(ig, s, hist)
    except Exception as e: m.LOG.append("tps_check failed " + str(e))
ig = Broker(); hist = lambda n: H[n][H[n].index > pd.Timestamp(CLOCK["d"]) - pd.Timedelta(days=1100)]
s = m.load_state(); s["eq"] = START; s["pot_now"] = START; s["entries_ok"] = True; S = s
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
nstop = 0; prev = None
if FIN == "ff":
    _ff = pd.read_csv("data_daily/FEDFUNDS.csv", comment="#"); _ff["d"] = pd.to_datetime(_ff.month); _ff = _ff.set_index("d").rate
    finrate = lambda d: (float(_ff.asof(d)) + 2.5) / 100.0   # the repo's rule: US policy rate that month + 2.5%, per calendar night
elif FIN: finrate = lambda d: float(FIN)
for d in days:
    if FIN and prev is not None and s["pos"]:
        CLOCK["d"] = prev.date(); ig.phase = "close"
        fee = sum(p["size"] * mark(p["market"]) for p in s["pos"]) * finrate(prev) * (d - prev).days / 365.0; s["eq"] -= fee; FINPAID["gbp"] += fee
    CLOCK["d"] = d.date(); cash = 0.0
    if RESET and (prev is None or d.year != prev.year):
        ig.phase = "open"; cash = RESET - (s["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in s["pos"])); s["eq"] += cash
        if os.path.exists(m.LEDGER):   # the yearly reset also restarts the per-book pound loss limits (as DK would): a balancing row per book, marked RESET, left out of every count
            _l = pd.read_csv(m.LEDGER).groupby("book").pnl_gbp.sum()
            for _b, _v in _l.items():
                if abs(_v) > 0.005: m.ledger({"closed": d.date(), "book": _b, "market": "-", "entered": d.date(), "entry": 0, "exit": 0, "size": 0, "pnl_gbp": round(-_v, 2), "days": 0, "why": "RESET"})
        if s.get("tps", {}).get("stopped"): s["tps"]["stopped"] = False; s["tps"]["base"] = s["tps"].get("realised", 0.0) + s["tps"].get("open", 0.0)
    prev = d
    if stops: nstop += run_stops(s, "gap")
    ig.phase = "open"; account(s, "eu_open"); m.job_open(ig, s, "eu", hist); account(s, "us_open"); m.job_open(ig, s, "us", hist)
    if stops: nstop += run_stops(s, "day")
    ig.phase = "close"; account(s, "eu_close"); m.job_close(ig, s, "eu", hist); account(s, "us_close"); m.job_close(ig, s, "us", hist)
    DAYLOG.append((str(CLOCK["d"]), round(s["eq"] + sum((mark(p["market"]) - p["entry_ig"]) * p["size"] for p in s["pos"]), 2), round(float(sum(p["size"] * p["entry_ig"] for p in s["pos"])), 1), len(s["pos"]), sum(p["market"] in m.IDX for p in s["pos"]),
                   round(float(sum(p["size"] * mark(p["market"]) for p in s["pos"])), 1), round(float(sum(max(p["entry_ig"] - float(p["stop_ig"]), 0) * p["size"] for p in s["pos"])), 2), round(cash, 2)))
led = open(m.LEDGER).read() if os.path.exists(m.LEDGER) else ""
json.dump({"orders": ORDERS, "ledger": led, "open_at_end": s["pos"], "books": sorted(m.BOOKS), "stops_hit": nstop, "fails": len(m.LOG), "daylog": DAYLOG, "noff": NOFF, "start": START,
           "g537": G537, "glog": GLOG, "gcalls": CALLS, "kept": KEPT, "postx": POSTX, "offdays": OFFDAYS, "fin_paid": round(FINPAID["gbp"], 2), "opts": {"SPREAD": SPREAD, "FIN": FIN, "INTRA": INTRA, "MINSCALE": MINSCALE, "RESET": RESET}}, open(outf, "w"), default=str)
print("orders", len(ORDERS), "ledger rows", led.count("\n") - 1, "off", NOFF, "stops", nstop, "fails", len(m.LOG), "fin", round(FINPAID["gbp"], 2))
shutil.rmtree(tmp)
