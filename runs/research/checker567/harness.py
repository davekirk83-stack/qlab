"""Checker 567 harness (own code). Fake IG client, fake range engine, real BookEquity (src/ig_book.py) on a temp folder.
No broker, no network: yfinance is replaced by a stub, the engine's clock (utcnow) is the simulated bar time.
Usage: python3 -B harness.py [path of a third engine file to test as well, e.g. an amended one]"""
import os, sys, json, shutil, types, importlib.util, io, contextlib, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TMP = os.path.join(HERE, "tmp"); shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
os.environ["IG_MODE"] = "demo"; os.environ["IG_OUT"] = TMP; os.environ.pop("IG_LIVE_CONFIRMED", None)
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np, pandas as pd
import exchange_calendars as xc
import ig_book

YF = types.ModuleType("yfinance"); YF.mode = "fail"; YF.ma = 24000.0; YF.calls = 0
def _dl(*a, **k):
    YF.calls += 1
    if YF.mode == "fail": raise ConnectionError("stub: no network")
    idx = pd.bdate_range(end=pd.Timestamp(CLOCK["now"]).tz_localize(None).normalize() - pd.Timedelta(days=1), periods=300)
    return pd.DataFrame({"Close": YF.ma, "Open": YF.ma}, index=idx)
YF.download = _dl; sys.modules["yfinance"] = YF
CLOCK = {"now": dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)}
class _SimDT(dt.datetime):
    @classmethod
    def now(cls, tz=None): return CLOCK["now"]
ig_book.dt = types.SimpleNamespace(datetime=_SimDT, timezone=dt.timezone, date=dt.date)   # the book's day (for its -4% day stop) follows the simulated clock too

def load(path, tag):
    spec = importlib.util.spec_from_file_location("ovn_" + tag, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.utcnow = lambda: CLOCK["now"]; m.TAG = tag; return m
CUR = load(os.path.join(ROOT, "src", "ig_overnight_engine.py"), "current")
PRO = load(os.path.join(HERE, "proposal", "ig_overnight_engine.py"), "proposal")
MODS = [CUR, PRO] + ([load(os.path.abspath(sys.argv[1]), "extra")] if len(sys.argv) > 1 else [])

NY = "America/New_York"; EPIC = "IX.D.NASDAQ.CASH.IP"; CAL = xc.get_calendar("XNYS"); MA = 24000.0
RES = []
def check(name, ok, detail=""):
    RES.append((bool(ok), name)); print(("PASS " if ok else "FAIL ") + name + (("  | " + str(detail)) if detail != "" else ""))

class FakeIG:
    def __init__(self):
        self.pos = {}; self.n = 0; self.opens = []; self.closes = []; self.close_calls = []; self.tx = []; self.now = None; self.px = 25000.0; self.maxpos = 0
        self.reject_close = 0; self.raise_close = 0; self.reject_but_closed = 0; self.odd_reply = None; self.reject_open = 0
    def create_open_position(self, **k):
        if self.reject_open: self.reject_open -= 1; return dict(dealStatus="REJECTED", reason="INSUFFICIENT_FUNDS")
        self.n += 1; d = f"DEAL{self.n}"; self.pos[d] = dict(dealId=d, size=k["size"], level=self.px, direction=k["direction"], stopLevel=k["stop_level"], epic=k["epic"])
        self.opens.append((self.now, d, k["size"], self.px)); self.maxpos = max(self.maxpos, len(self.pos)); return dict(dealStatus="ACCEPTED", dealId=d, level=self.px)
    def fetch_open_positions(self):
        return {"positions": [dict(position=dict(dealId=d, size=p["size"], level=p["level"], direction=p["direction"]), market=dict(epic=p["epic"])) for d, p in self.pos.items()]}
    def close_open_position(self, **k):
        self.close_calls.append((self.now, k["deal_id"], k["direction"], k["size"]))
        if self.raise_close: self.raise_close -= 1; raise TimeoutError("close timed out (not closed)")
        if self.odd_reply is not None: r, self.odd_reply = self.odd_reply, None; return r[0]
        if self.reject_close: self.reject_close -= 1; return dict(dealStatus="REJECTED", reason="MARKET_CLOSED_WITH_EDITS", level=None)
        p = self.pos.pop(k["deal_id"]); self.closes.append((self.now, k["deal_id"], k["size"], self.px)); self.tx.append(dict(openLevel=p["level"], closeLevel=self.px, size=p["size"]))
        if self.reject_but_closed: self.reject_but_closed -= 1; return dict(dealStatus="REJECTED", reason="UNKNOWN", level=None)
        return dict(dealStatus="ACCEPTED", level=self.px)
    def stop_out(self, d): p = self.pos.pop(d); self.tx.append(dict(openLevel=p["level"], closeLevel=round(p["level"] * 0.97, 1), size=p["size"]))

class FakeRange:
    def __init__(self, ig, disabled=False):
        self.ig = ig; self.mkt = {"NQ": dict(epic=EPIC, expiry="DFB", min=0.01)}; self.disabled = {"NQ"} if disabled else set()
        self.epic2name = {EPIC: "NQ", "IX.D.SPTRD.DAILY.IP": "US500"}; self.bars5 = {"NQ": pd.DataFrame(dict(close=[25000.0]))}
    def exit_levels(self, name, lots):
        out = {}
        for l in lots:
            for t in self.ig.tx:
                if abs(t["openLevel"] - l["px"]) <= 0.5 and abs(t["size"] - l["sz"]) < 1e-6: out[l["deal_id"]] = t["closeLevel"]
        return out

class World:
    def __init__(self, M, tag, dry=False, disabled=False):
        self.M = M; self.d = os.path.join(TMP, M.TAG, tag); os.makedirs(self.d, exist_ok=True)
        self.ig = FakeIG(); self.dry = dry; self._paths(); self.book = ig_book.BookEquity(); self.log = ""; self.start(disabled)
    def _paths(self): self.M.STATE = f"{self.d}/overnight_state.json"; self.M.TRADES = f"{self.d}/overnight_trades.csv"; ig_book.F = f"{self.d}/book_eq.json"
    def notional(self): return float(sum(p["size"] * p["level"] for p in self.ig.pos.values()))
    def daily(self):
        idx = pd.date_range(end=pd.Timestamp(CLOCK["now"]).tz_convert(NY).normalize() - pd.Timedelta(days=1), periods=260, freq="D")
        return pd.DataFrame(dict(close=MA), index=idx)
    def start(self, disabled=False):
        """a runner (re)start: new range engine, new overnight engine reading its state file"""
        self._paths(); self.rng = FakeRange(self.ig, disabled)
        with contextlib.redirect_stdout(io.StringIO()):
            self.e = self.M.OvernightEngine(self.ig, "GBP", self.dry, self.rng, self.book, self.notional, self.daily, "NQ")
    def bar(self, end_ny, px=25000.0, epic=EPIC):
        """feed the bar ENDING at end_ny (New York wall time); c['ts'] = bar START in UTC, as the runner builds it"""
        self._paths()
        end = pd.Timestamp(end_ny); end = end.tz_localize(NY) if end.tzinfo is None else end.tz_convert(NY)
        ts = (end - pd.Timedelta(minutes=5)).tz_convert("UTC").to_pydatetime(); CLOCK["now"] = end.tz_convert("UTC").to_pydatetime(); self.ig.now = end; self.ig.px = px
        self.rng.bars5["NQ"] = pd.DataFrame(dict(close=[px]))
        c = dict(ts=ts, open=px, high=px + 5, low=px - 5, close=px, vol=10, delta=0, spread_sum=10.0); buf = io.StringIO()
        with contextlib.redirect_stdout(buf): self.e.on_bar5(epic, c)
        self.log += buf.getvalue(); return buf.getvalue()
    def run(self, a, b, px=25000.0, skip=lambda t: False):
        out = ""
        for end in pd.date_range(pd.Timestamp(a, tz=NY), pd.Timestamp(b, tz=NY), freq="5min")[1:]:
            if not skip(end): out += self.bar(end, px(end) if callable(px) else px)
        return out
    def ev(self):
        f = lambda t: str(t.tz_convert(NY))[:16]
        return sorted([(f(t), "BUY", d, s, p) for t, d, s, p in self.ig.opens] + [(f(t), "SELL", d, s, p) for t, d, s, p in self.ig.closes])
    def trades(self): return open(self.M.TRADES).read().strip().splitlines()[1:] if os.path.exists(self.M.TRADES) else []
    def state_pos(self): return json.load(open(self.M.STATE)).get("pos") if os.path.exists(self.M.STATE) else None

# ---------------------------------------------------------------- synthetic prices: one level per day plus a small walk, ~1/3 of days below the 200-day
RNG = np.random.default_rng(567); _lvl = {}
def price(end):
    d = end.date()
    if d not in _lvl: _lvl[d] = MA + RNG.choice([120.0, 200.0, -150.0])
    return round(_lvl[d] + 40 * np.sin(end.hour * 60 + end.minute), 1)
def bars(a, b, skip=lambda t: False):
    return [(e, price(e)) for e in pd.date_range(pd.Timestamp(a, tz=NY), pd.Timestamp(b, tz=NY), freq="5min")[1:] if not skip(e)]

def oracle(bl):
    """the rule as written in RULES.md, coded independently of the engine: returns [(time, BUY/SELL)]"""
    out = []; held = None
    for end, px in bl:
        d = pd.Timestamp(end.date()); m = end.hour * 60 + end.minute
        if end.weekday() >= 5 or not CAL.is_session(d): continue
        if held is not None and end.date() > held and m >= 9 * 60 + 35: out.append((str(end)[:16], "SELL")); held = None; continue
        close_ny = CAL.schedule.loc[d, "close"].tz_convert(NY)
        if held is None and end == close_ny - pd.Timedelta(minutes=5) and px > MA and CAL.next_session(d) == d + pd.Timedelta(days=1): out.append((str(end)[:16], "BUY")); held = end.date()
    return out

def replay(M, tag, bl, disabled=False, dry=False):
    w = World(M, tag, disabled=disabled, dry=dry)
    for end, px in bl:
        w.bar(end, px); assert len(w.ig.pos) <= 1
    return w

print("=== checker 567: current =", CUR.__file__, "\n                proposal =", PRO.__file__)
A, B = "2027-01-03 17:00", "2027-03-26 20:00"   # 12 weeks: MLK day, Presidents' day, the 14 Mar US clock change

for M in MODS:
    t = M.TAG; print(f"\n################ {t}")
    # ---------------- 1. F1
    w = World(M, "f1"); w.run("2027-01-05 09:00", "2027-01-05 17:00"); n1 = len(w.ig.opens)
    w.start(disabled=True); w.run("2027-01-05 17:00", "2027-01-06 15:50")
    f1_fault = n1 == 1 and len(w.ig.closes) == 0 and bool(w.ig.pos)
    print(f"  F1 [{t}]: bought {w.ev()[:1]}; next session starts DISABLED -> sells {[e for e in w.ev() if e[1]=='SELL']}; still open at IG 15:50 next day: {bool(w.ig.pos)}; close calls {len(w.ig.close_calls)}")
    if t == "current": check("F1 reproduced on current: position open, next session disabled -> NOT sold at the next open", f1_fault)
    else: check(f"F1 gone on {t}: sold on the first bar of the next session (09:35 NY) although disabled", [e[:2] for e in w.ev()] == [("2027-01-05 15:55", "BUY"), ("2027-01-06 09:35", "SELL")] and not w.ig.pos and w.state_pos() is None and len(w.trades()) == 1, w.trades())
    w.run("2027-01-06 15:50", "2027-01-08 20:00")
    if t != "current": check(f"F1 [{t}]: while still disabled no new BUY afterwards (6-8 Jan)", len(w.ig.opens) == 1)
    # F1 dry-run variant
    w = World(M, "f1dry", dry=True); w.run("2027-01-05 09:00", "2027-01-05 17:00"); w.start(disabled=True); w.run("2027-01-05 17:00", "2027-01-06 15:50")
    if t != "current": check(f"F1 [{t}] dry run: paper position closed at next open when disabled, no orders sent", len(w.trades()) == 1 and w.state_pos() is None and not w.ig.opens and not w.ig.close_calls, w.trades())
    # ---------------- 1. F2
    w = World(M, "f2"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.reject_close = 1; o1 = w.bar("2027-01-06 09:35", 25100.0)
    st1 = w.state_pos(); tr1 = w.trades(); open1 = bool(w.ig.pos); eq1 = w.book.eq
    print(f"  F2 [{t}]: after the REJECTED close at 09:35: open at IG {open1}; engine state pos {st1 is not None}; trades file {tr1}; log: {o1.strip()[9:]}")
    if t == "current": check("F2 reproduced on current: rejected close booked as closed with exit nan, state cleared, position still open at IG", open1 and st1 is None and len(tr1) == 1 and ",nan," in tr1[0])
    else:
        check(f"F2 gone on {t}: rejected close -> position kept in state, nothing written to the trades file, book unchanged", open1 and st1 is not None and not tr1 and eq1 == 500.0)
        o2 = w.bar("2027-01-06 09:40", 25110.0); tr = w.trades()
        check(f"F2 [{t}]: closed on the next bar (09:40) when IG accepts; one trade row with a real exit; P&L in the book", [e[:2] for e in w.ev()] == [("2027-01-05 15:55", "BUY"), ("2027-01-06 09:40", "SELL")] and len(tr) == 1 and "nan" not in tr[0] and w.state_pos() is None and abs(w.book.eq - (500 + 110 * 0.02)) < 1e-6, tr)
    if t == "current":
        w.run("2027-01-06 09:35", "2027-01-08 20:00")
        print(f"     consequence on current: orphan DEAL1 still open at IG on 8 Jan: {'DEAL1' in w.ig.pos}; further BUYs made on top of it: {len(w.ig.opens) - 1}; most positions open at once: {w.ig.maxpos}")
        continue
    # ---------------- 3. entries gated when disabled
    w = replay(M, "dis_entry", bars("2027-01-03 17:00", "2027-01-29 20:00"), disabled=True)
    check(f"3 [{t}]: market disabled for every session, 4 weeks of bars: NO position opened, no order calls", not w.ig.opens and not w.ig.close_calls and w.state_pos() is None and not w.trades())
    w = World(M, "dis_entry2", disabled=True); o = w.bar("2027-01-05 15:55", 25000.0)
    check(f"3 [{t}]: disabled at the 15:55 bar with the price above the 200-day: no BUY, 200-day not even fetched", not w.ig.opens and o == "", repr(o))
    # ---------------- 4. failure modes
    w = World(M, "rej_forever"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.reject_close = 10**6; exc = None
    try: out = w.run("2027-01-06 09:30", "2027-01-08 12:00")
    except Exception as ex: exc = ex; out = ""
    exp = [e for e, _ in bars("2027-01-06 09:30", "2027-01-08 12:00") if e.weekday() < 5 and CAL.is_session(pd.Timestamp(e.date())) and e.hour * 60 + e.minute >= 575]
    nlog = out.count("close not accepted by IG")
    check(f"4 [{t}]: IG rejects every close for 2.5 days: no exception, one close try per bar from 09:35 to midnight NY on each session day, one log line each, nothing booked",
          exc is None and len(w.ig.close_calls) == len(exp) == nlog and [c[0] for c in w.ig.close_calls] == exp and not w.trades() and w.state_pos() is not None, f"{len(w.ig.close_calls)} tries, {nlog} log lines, expected {len(exp)}; exception {exc}")
    check(f"4 [{t}]: during those rejections never a second BUY (15:55 bars on 6 and 7 Jan pass with the position held); one position at IG throughout", len(w.ig.opens) == 1 and w.ig.maxpos == 1 and all(c[1:] == ("DEAL1", "SELL", 0.02) for c in w.ig.close_calls))
    w.ig.reject_close = 0; w.bar("2027-01-08 12:05", 25050.0); w.run("2027-01-08 12:05", "2027-01-08 20:00")
    check(f"4 [{t}]: as soon as IG accepts: closed once, one trade row, then flat (8 Jan is a Friday: no new BUY)", len(w.ig.closes) == 1 and len(w.trades()) == 1 and not w.ig.pos and len(w.ig.opens) == 1, w.trades())
    w = World(M, "rej_then_1555"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.reject_close = 10**6; w.run("2027-01-06 09:30", "2027-01-06 15:50"); w.ig.reject_close = 0; w.run("2027-01-06 15:50", "2027-01-07 12:00")
    print(f"     rejected all day, accepted at the 15:55 bar: events {[e[:2] for e in w.ev()]}")
    check(f"4 [{t}]: close finally accepted on the 15:55 bar itself: sold there, no BUY on the same bar (no flip), at most one position", [e[:2] for e in w.ev()] == [("2027-01-05 15:55", "BUY"), ("2027-01-06 15:55", "SELL")] and w.ig.maxpos == 1)
    w = World(M, "rej_but_closed"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.reject_but_closed = 1; w.bar("2027-01-06 09:35", 25100.0); w.bar("2027-01-06 09:40", 25120.0); w.run("2027-01-06 09:40", "2027-01-06 15:50"); tr = w.trades()
    check(f"4 [{t}]: IG answers 'not accepted' but the position is in fact gone: NO second SELL order; booked once on the next bar from IG's history at the real exit", len(w.ig.close_calls) == 1 and len(tr) == 1 and ",25100.0," in tr[0] and w.state_pos() is None, tr)
    for nm, reply in (("reply without dealStatus", {}), ("reply is None", None), ("reply with dealStatus None", dict(dealStatus=None, reason=None))):
        w = World(M, "odd_" + nm.replace(" ", "_")); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.odd_reply = (reply,); exc = None
        try: o = w.bar("2027-01-06 09:35"); w.bar("2027-01-06 09:40")
        except Exception as ex: exc = ex
        check(f"4 [{t}]: {nm}: no exception, position kept, closed on the next bar", exc is None and len(w.ig.closes) == 1 and len(w.trades()) == 1 and "nan" not in w.trades()[0], f"{exc} | {o.strip()[9:]}")
    w = World(M, "raise"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.raise_close = 1; w.bar("2027-01-06 09:35"); w.bar("2027-01-06 09:40")
    check(f"4 [{t}]: close call raises once (unchanged path): kept, closed on the next bar", len(w.ig.closes) == 1 and len(w.trades()) == 1)
    w = World(M, "stop"); w.run("2027-01-05 09:00", "2027-01-05 17:00"); w.ig.stop_out("DEAL1"); w.start(disabled=True); w.run("2027-01-05 17:00", "2027-01-06 12:00"); tr = w.trades()
    check(f"4 [{t}]: 3% stop hit overnight and the next session is disabled: booked once as 'IG disaster stop' at the stop level, no order sent, loss in the book", len(tr) == 1 and "IG disaster stop" in tr[0] and not w.ig.close_calls and abs(w.book.eq - (500 - 750 * 0.02)) < 1e-6, tr)
    w = World(M, "restart"); w.run("2027-01-05 09:00", "2027-01-06 09:30"); w.ig.reject_close = 1; w.bar("2027-01-06 09:35"); w.start(); w.bar("2027-01-06 09:40"); w.start(disabled=True); w.run("2027-01-06 09:40", "2027-01-07 12:00")
    check(f"4 [{t}]: runner restarts right after a rejected close: state file still holds the position, closed once on the next bar, no re-entry while disabled", len(w.ig.closes) == 1 and len(w.ig.opens) == 1 and str(w.ig.closes[0][0])[:16] == "2027-01-06 09:40")
    w = World(M, "dis_weekend"); w.run("2027-01-07 09:00", "2027-01-07 17:00"); w.start(disabled=True); w.run("2027-01-07 17:00", "2027-01-08 09:30")
    check(f"4 [{t}]: disabled, position held: no sell before 09:35 NY (evening, night and pre-market bars do nothing)", len(w.ig.close_calls) == 0 and len(w.ig.pos) == 1)
    w = World(M, "other_epic"); w.run("2027-01-05 09:00", "2027-01-05 17:00"); w.start(disabled=True); o = w.bar("2027-01-06 09:35", epic="IX.D.SPTRD.DAILY.IP"); o += w.bar("2027-01-06 09:40", epic="SOME.OTHER.EPIC")
    check(f"4 [{t}]: bars of other markets never close (or open) the position", not w.ig.close_calls and o == "")
    w = World(M, "open_rej"); w.ig.reject_open = 1; w.run("2027-01-05 09:00", "2027-01-06 12:00")
    check(f"4 [{t}]: a rejected OPEN (unchanged path): no position, nothing to close", not w.ig.opens and not w.ig.close_calls and w.state_pos() is None)

# ---------------- 2. replay, market never disabled, closes always accepted
print("\n################ 2. replay", A, "to", B, "NY, every 5-minute bar, market never disabled, closes always accepted")
BL = bars(A, B); want = oracle(BL); out = {}
for M in MODS:
    w = replay(M, "replay", BL); out[M.TAG] = w
    check(f"2 [{M.TAG}]: entries and exits equal my own coding of the rule, bar for bar", [e[:2] for e in w.ev()] == want, f"{len(w.ig.opens)} buys, {len(w.ig.closes)} sells over {len(BL)} bars")
c, p = out["current"], out["proposal"]
check("2: current and proposal IDENTICAL: same orders (time, side, deal, size, price), same trades file, same final state, same book equity, same log text",
      c.ev() == p.ev() and c.trades() == p.trades() and c.state_pos() == p.state_pos() and c.book.eq == p.book.eq and c.log == p.log, f"book equity {c.book.eq} / {p.book.eq}; trades rows {len(c.trades())} / {len(p.trades())}")
ev = p.ev(); buys = [e for e in ev if e[1] == "BUY"]; sells = [e for e in ev if e[1] == "SELL"]
check("2: every BUY is on a bar ending 15:55 NY", all(e[0].endswith("15:55") for e in buys), f"{len(buys)} buys")
check("2: every SELL is on the bar ending 09:35 NY of the next calendar day", all(s[0].endswith("09:35") and pd.Timestamp(s[0][:10]) - pd.Timestamp(b[0][:10]) == pd.Timedelta(days=1) for b, s in zip(buys, sells)) and len(buys) == len(sells))
check("2: no BUY on a Friday or on the eve of a holiday (15 Jan before MLK is a Friday; 12 Feb likewise)", all(pd.Timestamp(b[0][:10]).weekday() < 4 for b in buys))
elig = [e for e, px in BL if e.hour == 15 and e.minute == 55 and e.weekday() < 4 and CAL.is_session(pd.Timestamp(e.date())) and CAL.is_session(pd.Timestamp(e.date()) + pd.Timedelta(days=1))]
above = [str(e)[:16] for e in elig if price(e) > MA]
check("2: a BUY on every eligible weeknight with the 15:55 price above the 200-day, none when below", [b[0] for b in buys] == above, f"{len(elig)} eligible nights, {len(above)} above the 200-day, {len(elig) - len(above)} below")
check("2: times in UTC move with the 14 Mar US clock change (buy 20:55 UTC before, 19:55 UTC after)", {str(t.tz_convert('UTC'))[11:16] for t, *_ in p.ig.opens if t < pd.Timestamp('2027-03-14', tz=NY)} == {"20:55"} and {str(t.tz_convert('UTC'))[11:16] for t, *_ in p.ig.opens if t > pd.Timestamp('2027-03-14', tz=NY)} == {"19:55"})
print("     first trades:", [e[:2] + e[3:] for e in ev[:6]])
# gaps: the runner misses bars around the open on some days
gap = lambda e: (e.day % 3 == 0 and 9 * 60 + 30 <= e.hour * 60 + e.minute <= 10 * 60 + 40) or (e.day % 5 == 0 and 15 * 60 + 50 <= e.hour * 60 + e.minute <= 16 * 60)
BG = bars(A, B, skip=gap); wantg = oracle(BG); og = {}
for M in MODS:
    og[M.TAG] = replay(M, "replay_gaps", BG); check(f"2 [{M.TAG}]: with bars missing (09:35-10:40 every third day, the 15:55 bar every fifth): equals my rule - sell on the first later bar seen, no buy if 15:55 is missed", [e[:2] for e in og[M.TAG].ev()] == wantg)
check("2: with gaps, current and proposal identical (orders, trades file, book, log)", og["current"].ev() == og["proposal"].ev() and og["current"].trades() == og["proposal"].trades() and og["current"].log == og["proposal"].log and og["current"].book.eq == og["proposal"].book.eq,
      f"late sells at {sorted({e[0][11:] for e in og['proposal'].ev() if e[1] == 'SELL'})}")
# 200-day from the Yahoo path (stub returns data) and dry run
YF.mode = "ok"; oy = {M.TAG: replay(M, "replay_yf", bars(A, "2027-01-29 20:00")) for M in MODS}; YF.mode = "fail"
check("2: 200-day taken from the (stubbed) Yahoo path instead of the IG fallback: current and proposal identical and equal to my rule", oy["current"].ev() == oy["proposal"].ev() and [e[:2] for e in oy["proposal"].ev()] == oracle(bars(A, "2027-01-29 20:00")) and oy["current"].log == oy["proposal"].log)
od = {M.TAG: replay(M, "replay_dry", bars(A, "2027-01-29 20:00"), dry=True) for M in MODS}
check("2: dry run: no orders in either; paper trades file and log identical", not od["current"].ig.opens and not od["proposal"].ig.opens and od["current"].trades() == od["proposal"].trades() and len(od["proposal"].trades()) > 0 and od["current"].log == od["proposal"].log)
oh = {M.TAG: replay(M, "replay_half", bars("2027-11-21 17:00", "2027-12-03 20:00")) for M in MODS}
check("2: Thanksgiving fortnight (holiday Thu 25 Nov, half day Fri 26 Nov 2027): current and proposal identical and equal to my rule; no buy on Wed 24 or Fri 26", oh["current"].ev() == oh["proposal"].ev() and oh["current"].log == oh["proposal"].log and [e[:2] for e in oh["proposal"].ev()] == oracle(bars("2027-11-21 17:00", "2027-12-03 20:00")) and not any(e[0][:10] in ("2027-11-24", "2027-11-26") and e[1] == "BUY" for e in oh["proposal"].ev()), [e[0] for e in oh["proposal"].ev() if e[1] == "BUY"])
if len(MODS) > 2:
    x = out["extra"]; check("2 [extra]: identical to the proposal over the replay", x.ev() == p.ev() and x.trades() == p.trades() and x.log == p.log)

# ---------------- 5. no path to live
print("\n################ 5. no path to a live trade")
cfg = json.load(open("config/live_pot.json")); eng = [e.lower() for e in cfg["books"]["intraday"]["engines"]]
check("5: 'overnight' is not in config/live_pot.json books.intraday.engines", "overnight" not in eng, eng)
check("5: 'overnight' is in no other book's engine list either", all("overnight" not in [e.lower() for e in b.get("engines", [])] for b in cfg["books"].values()))
wf = {f: open(os.path.join(".github/workflows", f)).read() for f in sorted(os.listdir(".github/workflows"))}
has = [f for f, s in wf.items() if "IG_OVERNIGHT" in s]; live = [f for f, s in wf.items() if "IG_MODE: live" in s]
check("5: .github/workflows/ig-live.yml does not mention IG_OVERNIGHT", "IG_OVERNIGHT" not in wf["ig-live.yml"])
check("5: the only workflow that sets IG_OVERNIGHT is ig-demo.yml, which does not set live mode", has == ["ig-demo.yml"] and "IG_MODE: live" not in wf["ig-demo.yml"] and "IG_LIVE_CONFIRMED" not in wf["ig-demo.yml"], f"IG_OVERNIGHT in {has}; live-mode workflows {live}")
check("5: no workflow writes IG_OVERNIGHT into the job environment another way (GITHUB_ENV / export)", not any(("GITHUB_ENV" in s or "export IG_OVERNIGHT" in s) and "IG_OVERNIGHT" in s and "IG_MODE: live" in s for s in wf.values()))
rs = open("src/ig_runner.py").read(); check("5: the runner builds the engine only when IG_OVERNIGHT == '1'", 'os.environ.get("IG_OVERNIGHT", "") == "1" and self.engine' in rs)
import live_limits as L
for M in MODS[1:]:
    M.LIVE = True; r = None
    try:
        with contextlib.redirect_stdout(io.StringIO()): M.OvernightEngine(FakeIG(), "GBP", False, FakeRange(FakeIG()), None, None, None, "NQ")
    except SystemExit as ex: r = str(ex)
    M.LIVE = False
    check(f"5 [{M.TAG}]: forced into live mode with today's config, the engine refuses to start (SystemExit; the runner catches it and runs without it)", r is not None and "not in the live intraday engines" in r, r)
src_p = open(PRO.__file__).read(); src_c = open(CUR.__file__).read()
import difflib
d = [l for l in difflib.unified_diff(src_c.splitlines(), src_p.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
check("diff: exactly 2 lines changed and 1 added, all inside on_bar5/close; the live guard in __init__ untouched", len([l for l in d if l[0] == "-"]) == 2 and len([l for l in d if l[0] == "+"]) == 3 and src_c.split("def ma200")[0] == src_p.split("def ma200")[0], f"{len(d)} diff lines")

bad = [n for ok, n in RES if not ok]
print(f"\n=== {len(RES) - len(bad)} passed, {len(bad)} FAILED"); [print("   FAILED:", n) for n in bad]
