"""Checker 566 harness. Own code: fake IG client, fake range engine, real BookEquity (src/ig_book.py) pointed at a temp folder.
No broker, no network. Usage: python3 -B harness.py <path to engine file>"""
import os, sys, json, shutil, importlib.util, datetime as dt, io, contextlib, inspect
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TMP = os.path.join(HERE, "tmp", "out_" + os.path.basename(sys.argv[1]).replace(".py", ""))
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
os.environ["IG_MODE"] = "demo"; os.environ["IG_OUT"] = TMP; os.environ.pop("IG_LIVE_CONFIRMED", None)
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
import pandas as pd, numpy as np
import ig_book
spec = importlib.util.spec_from_file_location("eng_under_test", sys.argv[1]); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
if hasattr(M, "RESOLVE_WAIT"): M.RESOLVE_WAIT = 0.0   # no sleeping in tests
NY = "America/New_York"; EPIC = "IX.D.NASDAQ.CASH.IP"
RES = []
def check(name, ok, detail=""):
    RES.append(ok); print(("PASS " if ok else "FAIL ") + name + (("  | " + detail) if detail else ""))

class FakeIG:
    def __init__(self): self.pos = {}; self.n = 0; self.opens = []; self.closes = []; self.tx = []; self.raise_open_after_fill = 0; self.raise_open_no_fill = 0; self.raise_close = 0; self.reject_close = 0; self.raise_fetch = 0; self.now = None; self.px = 25000.0
    def create_open_position(self, **k):
        if self.raise_open_no_fill: self.raise_open_no_fill -= 1; self.opens.append((self.now, None, k)); raise TimeoutError("connect timed out (nothing sent)")
        self.n += 1; d = f"DEAL{self.n}"; self.pos[d] = dict(dealId=d, size=k["size"], level=self.px, direction=k["direction"], stopLevel=k["stop_level"], epic=k["epic"]); self.opens.append((self.now, d, k))
        if self.raise_open_after_fill: self.raise_open_after_fill -= 1; raise TimeoutError("read timed out (order was filled at IG)")
        return dict(dealStatus="ACCEPTED", dealId=d, level=self.px)
    def fetch_open_positions(self):
        if self.raise_fetch: self.raise_fetch -= 1; raise ConnectionError("IG unreadable")
        return {"positions": [dict(position=dict(dealId=d, size=p["size"], level=p["level"], direction=p["direction"], stopLevel=p["stopLevel"]), market=dict(epic=p["epic"])) for d, p in self.pos.items()]}
    def close_open_position(self, **k):
        if self.raise_close: self.raise_close -= 1; raise TimeoutError("close timed out (not closed)")
        if self.reject_close: self.reject_close -= 1; return dict(dealStatus="REJECTED", reason="MARKET_CLOSED_WITH_EDITS", level=None)
        p = self.pos.pop(k["deal_id"]); self.closes.append((self.now, k["deal_id"])); return dict(dealStatus="ACCEPTED", level=self.px + 50)
    def stop_out(self, d): p = self.pos.pop(d); self.tx.append(dict(openLevel=p["level"], closeLevel=p["level"] * 0.97, size=p["size"]))

class FakeRange:
    def __init__(self, ig, disabled=False):
        self.ig = ig; self.mkt = {"NQ": dict(epic=EPIC, expiry="DFB", min=0.01)}; self.disabled = {"NQ"} if disabled else set(); self.epic2name = {EPIC: "NQ", "IX.D.SPTRD.DAILY.IP": "US500"}
        self.bars5 = {"NQ": pd.DataFrame(dict(close=[25000.0]))}
    def exit_levels(self, name, lots):
        out = {}
        for l in lots:
            for t in self.ig.tx:
                if abs(t["openLevel"] - l["px"]) <= 0.5 and abs(t["size"] - l["sz"]) < 1e-6: out[l["deal_id"]] = t["closeLevel"]
        return out

class World:
    def __init__(self, tag, dry=False, disabled=False, days=None):
        d = os.path.join(TMP, tag); os.makedirs(d, exist_ok=True); self.d = d
        M.STATE = f"{d}/prefomc_state.json"; M.TRADES = f"{d}/prefomc_trades.csv"; ig_book.F = f"{d}/book_eq.json"
        self.ig = FakeIG(); self.dry = dry; self.days = days; self.book = ig_book.BookEquity(); self.start(disabled)
    def notional(self): return float(sum(p["size"] * p["level"] for p in self.ig.pos.values()))
    def start(self, disabled=False):
        """a runner (re)start: the engine is built again and reads its state file"""
        M.STATE = f"{self.d}/prefomc_state.json"; M.TRADES = f"{self.d}/prefomc_trades.csv"; ig_book.F = f"{self.d}/book_eq.json"
        self.rng = FakeRange(self.ig, disabled)
        with contextlib.redirect_stdout(io.StringIO()):
            self.e = M.PreFomcEngine(self.ig, "GBP", self.dry, self.rng, self.book, self.notional, "NQ")
        if self.days is not None: self.e.days = set(self.days)
    def bar(self, end_ny, epic=EPIC, quiet=True):
        """feed the bar that ENDS at end_ny (New York wall time); c['ts'] = bar START in UTC as the runner's on_tick builds it (a datetime, tz UTC)"""
        end = pd.Timestamp(end_ny); end = end.tz_localize(NY) if end.tzinfo is None else end.tz_convert(NY); ts = (end - pd.Timedelta(minutes=5)).tz_convert("UTC").to_pydatetime(); self.ig.now = end
        c = dict(ts=ts, open=25000.0, high=25010.0, low=24990.0, close=25000.0, vol=10, delta=0, spread_sum=10.0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): self.e.on_bar5(epic, c)
        return buf.getvalue()
    def run(self, a, b, skip=lambda t: False):
        """every 5-minute bar whose END is in (a, b] New York time, weekdays and Sunday evening included"""
        out = ""
        for end in pd.date_range(pd.Timestamp(a, tz=NY), pd.Timestamp(b, tz=NY), freq="5min")[1:]:
            if skip(end): continue
            out += self.bar(end)
        return out
    def opens(self): return [(str(t.tz_convert(NY))[:16], str(t.tz_convert("UTC"))[:16], d) for t, d, k in self.ig.opens]
    def closes(self): return [(str(t.tz_convert(NY))[:16], str(t.tz_convert("UTC"))[:16], d) for t, d in self.ig.closes]
    def trades(self): return open(M.TRADES).read().strip().splitlines()[1:] if os.path.exists(M.TRADES) else []

import exchange_calendars as xc
CAL = xc.get_calendar("XNYS")
D27 = ["2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17"]
PREV = {d: str(CAL.previous_session(pd.Timestamp(d)).date()) for d in D27}

print("=== engine under test:", sys.argv[1])
print("\n--- 3. dates parser")
got = M.fomc_days(); raw = [l.rstrip("\n") for l in open("runs/fomc_dates.txt")]
plain = [l.strip() for l in raw if l.strip() and not l.startswith("#") and "(U)" not in l]; unsched = [l for l in raw if "(U)" in l and not l.startswith("#")]; comments = [l for l in raw if l.startswith("#")]
check("parser returns every plain date line in the file and nothing else", got == set(plain), f"{len(got)} dates returned; file has {len(plain)} plain date lines, {len(unsched)} '(U)' unscheduled lines, {len(comments)} comment lines")
check("2027 decision days exactly the seven expected", sorted(d for d in got if d.startswith("2027")) == D27, str(sorted(d for d in got if d.startswith("2027"))))
check("unscheduled '(U)' lines are left out (scheduled meetings only)", not any(u[:10] in got for u in unsched), f"{len(unsched)} left out, e.g. {unsched[0]!r}")
bad = [d for d in got if pd.to_datetime(d, errors="coerce") is pd.NaT]; check("every returned string is a real calendar date", not bad, str(bad))
print("     calendar XNYS covers", CAL.first_session.date(), "to", CAL.last_session.date(), "(the library builds it to one year past the day it is run)")
nons = [d for d in got if d >= "2008" and not CAL.is_session(pd.Timestamp(d))]; print("     listed days that are not NYSE sessions:", nons or "none")
tf = os.path.join(TMP, "dates_test.txt")
open(tf, "w").write("# c\n2027-01-27\n 2027-03-17  \n2027-04-28 # note\n2027-06-09 (U)\n2027-7-28\n2027-09-15 tentative\n27/10/2027\n2027-13-45\nabcd-ef-gh\n\n#2027-12-08\n2027-11-17\t\n")
g = sorted(M.fomc_days(tf)); print("     malformed-line test file ->", g)
check("parser: comment lines, inline comments, blanks and stray spaces handled", all(x in g for x in ["2027-01-27", "2027-03-17", "2027-04-28", "2027-11-17"]) and "2027-12-08" not in g)
print("     NOTE: '2027-7-28' and '2027-09-15 tentative' are dropped SILENTLY (a missed meeting, no warning); '2027-13-45' and 'abcd-ef-gh' are kept but can never match a day (harmless)")
print("     previous NYSE session of each 2027 decision day:", PREV)
check("each 2027 decision day is a Wednesday NYSE session whose previous session is the Tuesday before, a full day", all(pd.Timestamp(d).weekday() == 2 and CAL.is_session(pd.Timestamp(d)) and (pd.Timestamp(d) - pd.Timestamp(PREV[d])).days == 1 and M.session_info(pd.Timestamp(PREV[d]).date())[0] == 960 for d in D27))

print("\n--- 2a. the whole of 2027, every 5-minute bar, runner never down (real orders to the fake IG)")
w = World("year"); w.run("2026-12-31 00:00", "2027-12-30 23:55")   # 31 Dec 2027 is the last session the calendar library knows when run on 2 Jan 2027 (it always reaches one year ahead of the real date)
for o, c in zip(w.opens(), w.closes()): print(f"     BUY at bar ending {o[0]} NY ({o[1]} UTC)   SELL at bar ending {c[0]} NY ({c[1]} UTC)")
check("seven entries, each on the bar ending 14:00 NY on the session before a decision day", [o[0] for o in w.opens()] == [PREV[d] + " 14:00" for d in D27], f"{len(w.opens())} entries")
check("seven exits, each on the bar ending 13:55 NY on the decision day", [c[0] for c in w.closes()] == [d + " 13:55" for d in D27], f"{len(w.closes())} exits")
check("winter time: 26 Jan entry 19:00 UTC, 27 Jan exit 18:55 UTC", w.opens()[0][1] == "2027-01-26 19:00" and w.closes()[0][1] == "2027-01-27 18:55")
check("after the 14 Mar clock change: 16 Mar entry 18:00 UTC, 17 Mar exit 17:55 UTC", w.opens()[1][1] == "2027-03-16 18:00" and w.closes()[1][1] == "2027-03-17 17:55")
check("summer time: 8 Jun entry 18:00 UTC, 9 Jun exit 17:55 UTC", w.opens()[3][1] == "2027-06-08 18:00" and w.closes()[3][1] == "2027-06-09 17:55")
check("after the 7 Nov clock change: 16 Nov entry 19:00 UTC, 17 Nov exit 18:55 UTC", w.opens()[6][1] == "2027-11-16 19:00" and w.closes()[6][1] == "2027-11-17 18:55")
check("no entry on any other day of 2027; flat at the end", len(w.ig.opens) == 7 and not w.ig.pos and w.e.st["pos"] is None)
k = w.ig.opens[0][2]; print("     order sent:", {x: k[x] for x in ("direction", "epic", "size", "stop_level", "order_type", "force_open", "expiry")})
check("order is a BUY of 0.02/pt (book 500 / price 25000) with a stop 3% below", k["direction"] == "BUY" and abs(k["size"] - 0.02) < 1e-9 and abs(k["stop_level"] - 24250.0) < 0.11)
check("seven trades written and added to the book under 'prefomc'", len(w.trades()) == 7 and sum(1 for r in w.book.s["log"] if r[1] == "prefomc") == 7 and abs(w.book.eq - 507.0) < 1e-6, f"book equity {w.book.eq}")
check("bars of another market (US 500 epic) never trade", World("other").bar("2027-01-26 14:00", epic="IX.D.SPTRD.DAILY.IP") == "" )

print("\n--- 2b. late start")
for t, want in (("14:05", 1), ("14:35", 1), ("15:00", 1), ("15:05", 0), ("15:55", 0)):
    w = World("late" + t.replace(":", "")); w.run(f"2027-01-26 {t}", "2027-01-26 23:55", skip=lambda e: False) if False else None
    out = w.bar(f"2027-01-26 {t}"); w.run(f"2027-01-26 {t}", "2027-01-27 13:50")
    check(f"runner first sees the bar ending {t} NY on 26 Jan -> {'late entry' if want else 'no entry'}", len(w.ig.opens) == want, (out.strip()[9:90] if out else "no order"))

print("\n--- 2c. never two entries for one meeting")
w = World("restart"); w.bar("2027-01-26 14:00")
for t in ("14:05", "14:30", "15:00"): w.start(); w.bar(f"2027-01-26 {t}")
check("restart inside the entry window (state reloaded from file): no second entry", len(w.ig.opens) == 1)
w.start(); w.run("2027-01-26 15:00", "2027-01-27 13:50"); w.start(); w.bar("2027-01-27 13:55"); w.start(); w.run("2027-01-27 13:55", "2027-01-28 23:55")
check("restarts overnight, just before the exit and after it: one entry, one exit at 13:55", len(w.ig.opens) == 1 and [c[0] for c in w.closes()] == ["2027-01-27 13:55"])
w = World("stop"); w.bar("2027-01-26 14:00"); w.ig.stop_out("DEAL1"); w.bar("2027-01-26 14:05"); w.start(); w.run("2027-01-26 14:05", "2027-01-26 15:00")
check("3% stop closes the position at 14:02, then restart inside the window: no second entry", len(w.ig.opens) == 1)
w.run("2027-01-26 15:00", "2027-01-27 13:55"); tr = w.trades()
check("the stopped position is booked at the exit bar as an IG stop at the stop level, loss added to the book", len(tr) == 1 and "IG disaster stop" in tr[0] and abs(w.book.eq - (500 - 750 * 0.02)) < 1e-6 and w.e.st["pos"] is None, tr[0] if tr else "")
w.run("2027-01-27 13:55", "2027-01-29 23:55"); check("no re-entry afterwards", len(w.ig.opens) == 1)
w = World("lost"); w.bar("2027-01-26 14:00"); os.remove(M.STATE); w.start(); w.bar("2027-01-26 14:05")
print(f"     NOTE (same for every engine in this runner): if the state FILE is lost between sessions (job killed before its commit) inside the entry window, entries = {len(w.ig.opens)}")

print("\n--- 2d. exit")
w = World("miss1"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 13:50"); w.start(); w.bar("2027-01-27 14:30")
check("13:55 bar missed (runner down), first bar seen ends 14:30 on the decision day: closed then", [c[0] for c in w.closes()] == ["2027-01-27 14:30"] and "late close" in w.trades()[0])
w = World("miss2"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 13:50"); w.start(); w.bar("2027-01-28 03:05")
check("runner down for the rest of the decision day: closed on the first bar of the next day", [c[0] for c in w.closes()] == ["2027-01-28 03:05"])
w = World("raise"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 13:50"); w.ig.raise_close = 1; o1 = w.bar("2027-01-27 13:55"); o2 = w.bar("2027-01-27 14:00")
check("close call raises once at 13:55: position kept in state, closed on the next bar", [c[0] for c in w.closes()] == ["2027-01-27 14:00"] and w.e.st["pos"] is None, o1.strip()[9:])
w = World("fetchraise"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 13:50"); w.ig.raise_fetch = 1; w.bar("2027-01-27 13:55"); w.bar("2027-01-27 14:00")
check("IG positions unreadable once at 13:55: closed on the next bar", [c[0] for c in w.closes()] == ["2027-01-27 14:00"])
w = World("reject"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 13:50"); w.ig.reject_close = 1; o1 = w.bar("2027-01-27 13:55"); w.run("2027-01-27 13:55", "2027-01-27 16:00")
check("close order REJECTED by IG at 13:55: the engine must keep the position and try again", not w.ig.pos and len(w.ig.closes) == 1,
      f"position still open at IG: {bool(w.ig.pos)}; engine state pos: {w.e.st['pos'] is not None}; trades file: {w.trades()}")
w = World("disabled"); w.bar("2027-01-26 14:00"); w.run("2027-01-26 14:00", "2027-01-27 12:00"); w.start(disabled=True); w.run("2027-01-27 12:00", "2027-01-27 17:00")
check("session covering the exit starts with US Tech 100 'DISABLED for this session' (range engine's history check failed): the exit must still happen at 13:55", [c[0] for c in w.closes()] == ["2027-01-27 13:55"],
      f"closes {w.closes()}; position still open at IG at 17:00 NY: {bool(w.ig.pos)}")
w = World("disabled_entry"); w.start(disabled=True); w.run("2027-01-26 13:00", "2027-01-26 16:00"); check("US Tech 100 disabled for the session: no ENTRY", len(w.ig.opens) == 0)

print("\n--- 2e. order call fails after IG filled it (time-out), inside the late-entry window")
w = World("openraise"); w.ig.raise_open_after_fill = 1
try: o = w.bar("2027-01-26 14:00"); exc = "no exception"
except Exception as ex: exc = f"{type(ex).__name__}: {ex} (the runner catches and logs this)"
w.run("2027-01-26 14:00", "2027-01-26 15:00"); n_open = len(w.ig.opens); w.run("2027-01-26 15:00", "2027-01-27 16:00")
check("order call raises but IG filled it: still only ONE position for the meeting, and it is closed on the decision day", n_open == 1 and not w.ig.pos, f"{exc}; orders sent {n_open}; positions left open at IG after the decision day: {list(w.ig.pos)}")
w = World("opennofill"); w.ig.raise_open_no_fill = 1
try: w.bar("2027-01-26 14:00")
except Exception: pass
w.run("2027-01-26 14:00", "2027-01-27 16:00")
check("order call raises and IG did NOT fill it: never more than one position, nothing left open after the decision day", len([o for o in w.ig.opens if o[1]]) <= 1 and not w.ig.pos, f"order calls {len(w.ig.opens)}, positions opened {len([o for o in w.ig.opens if o[1]])} (0 = this meeting skipped, 1 = entered late)")
w = World("openraise2"); w.ig.raise_fetch = 1; o = w.bar("2027-01-26 14:00"); w.bar("2027-01-26 14:05")
print(f"     IG unreadable once at 14:00: orders sent {len(w.ig.opens)} (entry at the next bar is the late start)")

print("\n--- 2f. calendar edge cases (own dates, not the file)")
w = World("half", days=["2027-11-29"]); w.run("2027-11-24 00:00", "2027-11-30 23:55")
check("session before the decision day is a half day (Fri 26 Nov 2027, 13:00 close): no entry", len(w.ig.opens) == 0, f"close minute that day {M.session_info(dt.date(2027, 11, 26))[0]}")
w = World("hol", days=["2027-01-19"]); w.run("2027-01-13 00:00", "2027-01-20 23:55")
check("decision day after a holiday weekend (Tue 19 Jan 2027, Mon 18 Jan closed): entry Fri 15 Jan 14:00, exit Tue 13:55", [o[0] for o in w.opens()] == ["2027-01-15 14:00"] and [c[0] for c in w.closes()] == ["2027-01-19 13:55"], f"{w.opens()} {w.closes()}")
w = World("sat", days=["2027-01-23", "2027-01-18"]); w.run("2027-01-13 00:00", "2027-01-26 23:55"); check("a listed day that is not a session (Saturday, holiday): no entry", len(w.ig.opens) == 0)
w = World("two", days=["2027-01-27", "2027-01-28"]); w.run("2027-01-25 00:00", "2027-01-29 23:55")
print(f"     two decision days on consecutive sessions: entries {[o[0] for o in w.opens()]} exits {[c[0] for c in w.closes()]} (the second entry is made 5 minutes after the first exit, at the first announcement itself; not a 2027 case)")

print("\n--- 4. shared objects")
w = World("dry", dry=True); w.run("2027-01-26 00:00", "2027-01-27 23:55"); check("dry run: no orders, one paper trade entered and closed", len(w.ig.opens) == 0 and len(w.trades()) == 1)
w = World("daystop"); w.book._roll(); w.book.s["eq"] = 470.0; o = w.bar("2027-01-26 14:00"); check("book day stop (-4% today): entry skipped", len(w.ig.opens) == 0, o.strip()[9:])
w = World("cap"); ig_book.MAX_LEV = 5.0; w.ig.pos["X"] = dict(dealId="X", size=0.1, level=24900.0, direction="BUY", stopLevel=None, epic=EPIC); o = w.bar("2027-01-26 14:00")
check("5x cap: 2,490 of 2,500 already open -> entry refused", len(w.ig.opens) == 0, o.strip()[9:])
w = World("cap2"); w.ig.pos["OVN"] = dict(dealId="OVN", size=0.02, level=25000.0, direction="BUY", stopLevel=24250.0, epic=EPIC); w.ig.pos["Y"] = dict(dealId="Y", size=0.07, level=25000.0, direction="BUY", stopLevel=None, epic=EPIC)
o = w.bar("2027-01-26 14:00"); check("5x cap: 2,250 open, room 250 = 0.01/pt (half size, at the minimum) -> scaled entry of 0.01", len(w.ig.opens) == 1 and abs(w.ig.opens[0][2]["size"] - 0.01) < 1e-9, o.strip()[9:])
w = World("ovn"); w.bar("2027-01-26 14:00"); w.ig.pos["OVN"] = dict(dealId="OVN", size=0.02, level=25060.0, direction="BUY", stopLevel=24308.0, epic=EPIC); w.run("2027-01-26 14:00", "2027-01-27 13:55")
check("held beside the overnight engine's own long on the same market: only its own deal is closed", [c[2] for c in w.closes()] == ["DEAL1"] and list(w.ig.pos) == ["OVN"], f"exposure counted while both open: {0.02*25000+0.02*25060:.0f} = {(0.02*25000+0.02*25060)/500:.1f}x the 500 book")
sys.path.insert(0, os.path.join(ROOT, "src"))
try:
    import types
    for m in ("trading_ig", "lightstreamer", "lightstreamer.client"):
        if m not in sys.modules: sys.modules[m] = types.ModuleType(m)
    import ig_range_engine as R
    sig = {n: str(inspect.signature(f)) for n, f in (("BookEquity.day_ok", ig_book.BookEquity.day_ok), ("BookEquity.cap", ig_book.BookEquity.cap), ("BookEquity.add", ig_book.BookEquity.add), ("RangeEngine.exit_levels", R.RangeEngine.exit_levels))}
    print("     real signatures:", sig); src = inspect.getsource(R.RangeEngine.__init__)
    check("real RangeEngine sets mkt, disabled, bars5, epic2name; exit_levels(name, lots) exists", all(a in src for a in ("self.mkt", "self.disabled", "self.bars5", "self.epic2name")) and sig["RangeEngine.exit_levels"] == "(self, name, lots)")
except Exception as ex: print("     could not import the real range engine here:", type(ex).__name__, ex)

print(f"\n=== {sum(RES)} passed, {len(RES) - sum(RES)} FAILED  ({sys.argv[1]})")
