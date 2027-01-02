"""Checker 557 harness. Loads src/ig_noise_engine.py (ORIG), proposal/ig_noise_engine.py (PROP) and, if present, ig_noise_engine_amended.py (AMEND)
with stubs (ig_mode, live_limits, range engine, IG, book) and drives on_bar5 bar by bar through scripted days, the way ig_runner.close_bar does
(range engine stores the bar first, then the noise engine is called). Run: python3 -B runs/research/checker557/harness.py"""
import sys, os, types, json, importlib.util, tempfile, shutil, datetime as dt, traceback
import numpy as np, pandas as pd, exchange_calendars as xc
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FILES = {"ORIG": os.path.join(ROOT, "src", "ig_noise_engine.py"), "PROP": os.path.join(HERE, "proposal", "ig_noise_engine.py")}
if os.path.exists(os.path.join(HERE, "ig_noise_engine_amended.py")): FILES["AMEND"] = os.path.join(HERE, "ig_noise_engine_amended.py")
NY = "America/New_York"; CAL = xc.get_calendar("XNYS"); EPIC = "IX.D.NASDAQ.IFE.IP"
NORMAL = dt.date(2026, 12, 9); HALF = dt.date(2026, 12, 24)
_n = [0]

def load(which, live, env):
    """fresh import of one engine file with its own OUT dir; env = dict of IG_NOISE_* values (None = unset)"""
    out = tempfile.mkdtemp(prefix="chk557_")
    im = types.ModuleType("ig_mode"); im.OUT = out; im.LIVE = live; sys.modules["ig_mode"] = im
    ll = types.ModuleType("live_limits"); ll.engines = lambda k: ["noise"]; ll.paused = lambda k: (False, ""); sys.modules["live_limits"] = ll
    for k in ("IG_NOISE_EXIT_WAIT", "IG_NOISE_CLOSE_EARLY", "IG_NOISE_BRAKE"): os.environ.pop(k, None)
    for k, v in env.items():
        if v is not None: os.environ[k] = v
    _n[0] += 1; spec = importlib.util.spec_from_file_location(f"noise_{which}_{_n[0]}", FILES[which]); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod._clock = [dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)]; mod._logs = []
    mod.utcnow = lambda: mod._clock[0]
    mod.log = lambda *a: mod._logs.append(" ".join(str(x) for x in a))
    mod._out = out
    return mod

def ts_of(day, minute):   # UTC timestamp of NY wall-clock minute-of-day
    return (pd.Timestamp(day).tz_localize(NY) + pd.Timedelta(minutes=minute)).tz_convert("UTC")

def history(day, n=20):
    sess = [s.date() for s in CAL.sessions_window(pd.Timestamp(day), -(n + 1))][:-1]; rows = []
    for d in sess:
        cm = CAL.schedule.loc[pd.Timestamp(d), "close"].tz_convert(NY); cm = cm.hour * 60 + cm.minute
        for st in range(570, cm, 5):
            first = st == 570; rows.append((ts_of(d, st), 20000.0 if first else 20040.0, 20040.0, 20000.0 if first else 20040.0, 20040.0))
    return pd.DataFrame([r[1:] for r in rows], index=[r[0] for r in rows], columns=["open", "high", "low", "close"])

class Rng:   # the part of ig_range_engine the noise engine uses
    def __init__(self, b5): self.bars5 = {"NQ": b5}; self.mkt = {"NQ": dict(epic=EPIC, expiry="DFB", min=0.2)}; self.disabled = set(); self.epic2name = {EPIC: "NQ"}; self.exit_px = 19800.0; self.calls = []
    def on_bar5(self, epic, c):   # same two lines as ig_range_engine.on_bar5
        name = self.epic2name.get(epic)
        row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"])], index=[pd.Timestamp(c["ts"])])
        self.bars5[name] = pd.concat([self.bars5[name], row]); self.bars5[name] = self.bars5[name][~self.bars5[name].index.duplicated(keep="last")].tail(6000)
    def exit_levels(self, name, lots): self.calls.append(("exit_levels", lots[0]["deal_id"])); return {l["deal_id"]: self.exit_px for l in lots}

class IG:
    def __init__(self): self.calls = []; self.open = set(); self.n = 0; self.px = 0.0; self.fail_close = 0; self.fail_fetch = 0
    def create_open_position(self, **k):
        self.n += 1; d = f"DEAL{self.n}"; self.open.add(d); self.calls.append(("OPEN", k["direction"], k["size"], k["stop_level"], k["epic"])); return dict(dealStatus="ACCEPTED", dealId=d, level=self.px)
    def close_open_position(self, **k):
        self.calls.append(("CLOSE", k["deal_id"], k["direction"], k["size"]))
        if self.fail_close: self.fail_close -= 1; raise RuntimeError("IG 500 on close (scripted)")
        self.open.discard(k["deal_id"]); return dict(level=self.px)
    def fetch_open_positions(self):
        self.calls.append(("FETCH",))
        if self.fail_fetch: self.fail_fetch -= 1; raise RuntimeError("IG fetch error (scripted)")
        return dict(positions=[dict(position=dict(dealId=d)) for d in sorted(self.open)])

class Book:
    def __init__(self): self.eq = 10000.0; self.adds = []
    def day_ok(self): return True
    def cap(self, size, px, notional, mn): return size
    def add(self, gbp, who): self.adds.append((round(gbp, 2), who))

class Run:
    def __init__(self, which, live=False, env=None, day=NORMAL, dry=False, state=None, clock0=None):
        self.mod = load(which, live, env or {}); self.day = day; self.dry = dry
        if state is not None: json.dump(state, open(f"{self.mod._out}/noise_state.json", "w"), indent=1)
        self.rng = Rng(history(day)); self.ig = IG(); self.book = Book(); self.ig.px = 20040.0
        if state and state.get("pos") and state["pos"]["deal_id"] != "dry": self.ig.open.add(state["pos"]["deal_id"])
        self.mod._clock[0] = (clock0 or ts_of(day, 540)).to_pydatetime()
        self.snaps = []; self.events = []; self.ntr = 0; self.crash = None; self.prev = 20040.0
        self.new_engine()
    def new_engine(self):
        self.eng = self.mod.NoiseEngine(self.ig, "GBP", self.dry, None, self.rng, self.book, lambda: 0.0, "NQ")
    def trades(self):
        p = f"{self.mod._out}/noise_trades.csv"; return open(p).read() if os.path.exists(p) else ""
    def state(self):
        p = f"{self.mod._out}/noise_state.json"; return open(p).read() if os.path.exists(p) else ""
    def note(self, m):
        rows = self.trades().strip().split("\n")[1:] if self.trades() else []
        for r in rows[self.ntr:]: self.events.append((m, "closed: " + r.split(",")[-1]))
        self.ntr = len(rows)
    def bar(self, m, close, deliver=True, store=True):
        """the 5-minute bar ENDING at NY minute m closes: the runner stores it in the range engine, then calls the noise engine"""
        ts = ts_of(self.day, m - 5); c = dict(ts=ts.to_pydatetime(), open=self.prev, high=max(self.prev, close), low=min(self.prev, close), close=close, vol=10, delta=0, spread_sum=10.0)
        self.prev = close; self.ig.px = close; self.mod._clock[0] = (ts_of(self.day, m) + pd.Timedelta(seconds=2)).to_pydatetime()
        if store: self.rng.on_bar5(EPIC, c)
        n0 = len(self.ig.calls)
        if deliver:
            try: self.eng.on_bar5(EPIC, c)
            except BaseException: self.crash = traceback.format_exc()
        self.note(m)
        for k in self.ig.calls[n0:]:
            if k[0] == "OPEN": self.events.append((m, f"opened {k[1]}"))
        self.snaps.append((m, self.state()))
    def play(self, script, start=565, end=970, hooks=None, skip=(), seed_only=()):
        px = 20040.0
        for m in range(start, end + 1, 5):
            px = script.get(m, px)
            if hooks and m in hooks: hooks[m](self)
            if m in skip: self.prev = px; continue                       # no bar at all (no ticks / runner down and not in the seed)
            self.bar(m, px, deliver=m not in seed_only)                 # seed_only: the bar is in bars5 but the noise engine never saw it (runner was down)
        return self
    def result(self): return dict(ig=self.ig.calls, rng=self.rng.calls, snaps=self.snaps, trades=self.trades(), logs=self.mod._logs, adds=self.book.adds)
    def close_events(self): return [f"{m//60:02d}:{m%60:02d} {e}" for m, e in self.events]
    def done(self): shutil.rmtree(self.mod._out, ignore_errors=True)

def hm(m): return f"{m//60:02d}:{m%60:02d}"
# ---- scripted days: {end-minute NY: close}; price holds between entries. Bands today: UB 20080.08, LB 19999.92 (sigma 0.2%, open = prior close = 20040)
FLAT = 20050.0
S = {
 "long stop 10:30, favourable bar at +5":           ({600: 20100, 630: 20070, 635: 20075, 640: FLAT}, {}),
 "long stop 10:30, favourable bar at +10":          ({600: 20100, 630: 20070, 635: 20065, 640: 20068, 645: FLAT}, {}),
 "long stop 10:30, favourable bar at +15":          ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20062, 650: FLAT}, {}),
 "long stop 10:30, none favourable":                ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055, 650: FLAT}, {}),
 "long stop 10:30, unchanged closes (not favourable)": ({600: 20100, 630: 20070, 650: FLAT}, {}),
 "short stop 10:30, favourable (lower) bar at +10": ({600: 19980, 630: 20010, 635: 20015, 640: 20012, 645: FLAT}, {}),
 "short stop 10:30, none favourable":               ({600: 19980, 630: 20010, 635: 20015, 640: 20020, 645: 20025, 650: FLAT}, {}),
 "reversal long->short at 10:30, short stopped 11:30, fav +5": ({600: 20100, 630: 19990, 690: 20010, 695: 20005, 700: FLAT}, {}),
 "stop 10:30 no fav, price back above band at 11:00 (re-entry)": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055, 660: 20100}, {}),
 "stop at 15:30, none favourable (early close 15:55 / cash close after)": ({600: 20100, 930: 20070, 935: 20065, 940: 20060, 945: 20055}, {}),
 "stop at 15:30, bars 15:35-15:50 missing":         ({600: 20100, 930: 20070}, dict(skip=(935, 940, 945, 950))),
 "no stop all day (end-of-day exit only)":          ({600: 20100}, {}),
 "HALF DAY: stop 12:30, favourable at +10":         ({600: 20100, 750: 20070, 755: 20065, 760: 20068, 765: FLAT}, dict(day=HALF)),
 "HALF DAY: stop 12:30, none favourable":           ({600: 20100, 750: 20070, 755: 20065, 760: 20060, 765: 20055}, dict(day=HALF)),
 "HALF DAY: stop 12:30, bars 12:35-12:50 missing":  ({600: 20100, 750: 20070}, dict(day=HALF, skip=(755, 760, 765, 770))),
 "position gone at IG (disaster stop) at +5 of the wait": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055, 650: FLAT}, dict(hooks={635: lambda r: r.ig.open.clear()})),
 "IG fetch error during the wait (+5)":             ({600: 20100, 630: 20070, 635: 20065, 640: 20068, 645: FLAT}, dict(hooks={635: lambda r: setattr(r.ig, "fail_fetch", 1)})),
 "IG error on the close at wait expiry (10:45), price stays below band": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055}, dict(hooks={645: lambda r: setattr(r.ig, "fail_close", 1)})),
 "IG's next close call fails, armed at 10:30 (ORIG column shows the current file's own recovery: 30 min)":         ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055}, dict(hooks={630: lambda r: setattr(r.ig, "fail_close", 1)})),
 "runner hand-over in the wait: down 10:31-10:47, bars in the seed": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055}, dict(seed_only=(635, 640, 645), hooks={650: lambda r: r.new_engine()})),
 "runner hand-over in the wait: down 10:31-10:38": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055, 650: 20050, 655: 20045}, dict(seed_only=(635,), hooks={640: lambda r: r.new_engine()})),
 "end_of_job called mid-wait (10:36), same engine goes on": ({600: 20100, 630: 20070, 635: 20065, 640: 20060, 645: 20055, 650: FLAT}, dict(hooks={640: lambda r: r.eng.end_of_job()})),
}
def run(which, name, live=False, env=None, dry=False):
    sc, o = S[name]; r = Run(which, live=live, env=env, day=o.get("day", NORMAL), dry=dry)
    r.play(sc, hooks=o.get("hooks"), skip=o.get("skip", ()), seed_only=o.get("seed_only", ())); return r

def same(a, b):
    ra, rb = a.result(), b.result(); return [k for k in ra if ra[k] != rb[k]]

OUTL = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUTL.append(s)

def main():
    cands = [k for k in FILES if k != "ORIG"]; fails = 0
    P("=" * 150); P("PART 1 - must be IDENTICAL to the current file (IG calls, state file after every bar, trades file, log text, book adds). 22 scripted days each.")
    ident = [("demo, flag unset, EARLY=5", False, {"IG_NOISE_CLOSE_EARLY": "5"}, {"IG_NOISE_CLOSE_EARLY": "5"}),
             ("demo, flag unset, EARLY unset", False, {}, {}),
             ("demo, flag '0', EARLY=5", False, {"IG_NOISE_CLOSE_EARLY": "5"}, {"IG_NOISE_CLOSE_EARLY": "5", "IG_NOISE_EXIT_WAIT": "0"}),
             ("LIVE, flag=15, EARLY=5", True, {"IG_NOISE_CLOSE_EARLY": "5"}, {"IG_NOISE_CLOSE_EARLY": "5", "IG_NOISE_EXIT_WAIT": "15"}),
             ("LIVE, flag=15, EARLY unset", True, {}, {"IG_NOISE_EXIT_WAIT": "15"}),
             ("demo dry-run, flag unset, EARLY=5", False, {"IG_NOISE_CLOSE_EARLY": "5"}, {"IG_NOISE_CLOSE_EARLY": "5"})]
    for bad in ("abc", "7", "-5", "", "15.0", "30", "1e1", "20", "015x", "None", "true", "3"):
        ident.append((f"demo, BAD flag {bad!r}, EARLY=5", False, {"IG_NOISE_CLOSE_EARLY": "5"}, {"IG_NOISE_CLOSE_EARLY": "5", "IG_NOISE_EXIT_WAIT": bad}))
    for lab, live, env_o, env_p in ident:
        for w in cands:
            diffs = []; crash = 0; wv = None
            for name in S:
                dry = "dry-run" in lab
                a = run("ORIG", name, live, env_o, dry); b = run(w, name, live, env_p, dry); wv = b.mod.WAIT
                d = same(a, b); crash += bool(a.crash or b.crash)
                if d: diffs.append((name, d))
                if "exit_wait" in "".join(s for _, s in b.snaps): diffs.append((name, ["exit_wait key in state"]))
                a.done(); b.done()
            ok = not diffs and not crash and wv == 0; fails += not ok
            P(f"  {'PASS' if ok else 'FAIL'}  {w:5s} vs ORIG  {lab:38s} WAIT={wv}  scenarios identical {len(S) - len(diffs)}/{len(S)}" + (f"  DIFF: {diffs[:3]}" if diffs else ""))
    P("  accepted values:", {v: run(cands[0], "no stop all day (end-of-day exit only)", False, {"IG_NOISE_EXIT_WAIT": v}).mod.WAIT for v in ("5", "10", "15", " 15 ", "+15", "15\n")})

    P("=" * 150); P("PART 2 - demo, IG_NOISE_EXIT_WAIT=15, IG_NOISE_CLOSE_EARLY=5 (the planned demo setting): what each file does, bar by bar")
    env = {"IG_NOISE_CLOSE_EARLY": "5", "IG_NOISE_EXIT_WAIT": "15"}
    EXP = {   # expected closes under the stated rule: (time, reason) for the stop exit(s)
     "long stop 10:30, favourable bar at +5": ["10:35 closed: stop (band/TWAP) after exit wait"],
     "long stop 10:30, favourable bar at +10": ["10:40 closed: stop (band/TWAP) after exit wait"],
     "long stop 10:30, favourable bar at +15": ["10:45 closed: stop (band/TWAP) after exit wait"],
     "long stop 10:30, none favourable": ["10:45 closed: stop (band/TWAP) exit wait expired"],
     "long stop 10:30, unchanged closes (not favourable)": ["10:45 closed: stop (band/TWAP) exit wait expired"],
     "short stop 10:30, favourable (lower) bar at +10": ["10:40 closed: stop (band/TWAP) after exit wait"],
     "short stop 10:30, none favourable": ["10:45 closed: stop (band/TWAP) exit wait expired"],
     "reversal long->short at 10:30, short stopped 11:30, fav +5": ["10:30 closed: reverse", "10:30 opened SELL", "11:35 closed: stop (band/TWAP) after exit wait"],
     "stop 10:30 no fav, price back above band at 11:00 (re-entry)": ["10:45 closed: stop (band/TWAP) exit wait expired", "11:00 opened BUY", "15:55 closed: early close 5 min before the cash close (demo test S7)"],
     "stop at 15:30, none favourable (early close 15:55 / cash close after)": ["15:45 closed: stop (band/TWAP) exit wait expired"],
     "stop at 15:30, bars 15:35-15:50 missing": ["15:55 closed: early close 5 min before the cash close (demo test S7)"],
     "no stop all day (end-of-day exit only)": ["15:55 closed: early close 5 min before the cash close (demo test S7)"],
     "HALF DAY: stop 12:30, favourable at +10": ["12:40 closed: stop (band/TWAP) after exit wait"],
     "HALF DAY: stop 12:30, none favourable": ["12:45 closed: stop (band/TWAP) exit wait expired"],
     "HALF DAY: stop 12:30, bars 12:35-12:50 missing": ["12:55 closed: early close 5 min before the cash close (demo test S7)"],
     "position gone at IG (disaster stop) at +5 of the wait": ["10:35 closed: IG disaster stop"],
     "IG fetch error during the wait (+5)": ["10:40 closed: stop (band/TWAP) after exit wait"],
     "IG error on the close at wait expiry (10:45), price stays below band": ["10:50 closed: stop (band/TWAP) exit wait expired"],   # sensible = retried on the next bar
     "runner hand-over in the wait: down 10:31-10:47, bars in the seed": ["10:50 closed: stop (band/TWAP) exit wait expired"],     # sensible = 15 minutes are over, close on the first bar seen
     "runner hand-over in the wait: down 10:31-10:38": ["10:45 closed: stop (band/TWAP) exit wait expired"],
     "end_of_job called mid-wait (10:36), same engine goes on": ["10:45 closed: stop (band/TWAP) exit wait expired"],
    }
    EXP["IG's next close call fails, armed at 10:30 (ORIG column shows the current file's own recovery: 30 min)"] = ["10:50 closed: stop (band/TWAP) exit wait expired"]
    P(f"  {'scenario':75s} | {'ORIG (current file)':40s} | candidate")
    for name in S:
        a = run("ORIG", name, False, {"IG_NOISE_CLOSE_EARLY": "5"}); ev_a = [e for e in a.close_events() if not e.endswith("opened BUY") or "11:00" in e]
        stop_a = "; ".join(e.replace("closed: ", "") for e in a.close_events() if "closed" in e)
        for w in cands:
            b = run(w, name, False, env); ev = b.close_events(); first_open = ev[0] if ev and "opened" in ev[0] else None
            got = ev[1:] if first_open and ("10:00" in first_open) else ev
            exp = EXP[name]; ncl = sum("closed" in e for e in ev); nop = sum("opened" in e for e in ev)
            closes_ig = [k for k in b.ig.calls if k[0] == "CLOSE"]; dbl = len(closes_ig) != len(set(k[1] for k in closes_ig)) and "IG error" not in name and "fails" not in name
            flat_end = json.loads(b.state()).get("pos") is None; resid = "exit_wait" in json.loads(b.state())
            ok = got == exp and not b.crash and not dbl and flat_end and not resid and ncl == nop; fails += not ok
            P(f"  {'PASS' if ok else 'FAIL'} {name[:70]:70s} | {stop_a[:40]:40s} | {w}: " + "; ".join(e.replace("closed: ", "") for e in got) + ("" if ok else f"   <-- expected {'; '.join(e.replace('closed: ', '') for e in exp)}" + (" CRASH" if b.crash else "") + (" DOUBLE CLOSE" if dbl else "") + ("" if flat_end else " NOT FLAT AT END") + (" exit_wait left in state" if resid else "")))
            b.done()
        a.done()
    P("  cap 5 and cap 10 on 'none favourable':", {(w, v): [e for e in run(w, "long stop 10:30, none favourable", False, {"IG_NOISE_EXIT_WAIT": v}).close_events() if "closed" in e] for w in cands for v in ("5", "10")})

    P("=" * 150); P("PART 3 - special states (demo, flag=15, EARLY=5)")
    for w in cands:
        # (a) no entry/close at the decision minute itself; state during the wait; IG calls in the wait
        b = run(w, "long stop 10:30, favourable bar at +10", False, env); st = {m: json.loads(s or '{}') for m, s in b.snaps}
        ok = st[630]["pos"] is not None and "exit_wait" in st[630] and st[635]["exit_wait"]["left"] == 2 and "exit_wait" not in st[640] and st[640]["pos"] is None
        calls_630_640 = [k for k in b.ig.calls if k[0] != "FETCH"]; P(f"  {'PASS' if ok else 'FAIL'} {w}: state 10:30 {st[630].get('exit_wait')} -> 10:35 {st[635].get('exit_wait')} -> 10:40 pos {st[640]['pos']}, non-fetch IG calls all day {calls_630_640}"); fails += not ok; b.done()
        # (b) dry-run mode
        b = run(w, "long stop 10:30, none favourable", False, env, dry=True); ev = [e for e in b.close_events() if "closed" in e]; ok = ev == ["10:45 closed: stop (band/TWAP) exit wait expired"] and not b.ig.calls and not b.crash
        P(f"  {'PASS' if ok else 'FAIL'} {w}: dry-run: {ev}, IG calls {len(b.ig.calls)}, trade row {b.trades().strip().splitlines()[-1]}"); fails += not ok; b.done()
        # (c) stale wait from yesterday + yesterday's position: stale_check closes it at start, the wait is dropped on the first bar
        yday = str(CAL.previous_session(pd.Timestamp(NORMAL)).date())
        st0 = dict(pos=dict(deal_id="OLD1", side=1, px=20100.0, sz=0.5, day=yday, t="x"), exit_wait=dict(left=2, day=yday, m=930))
        r = Run(w, False, env, NORMAL, state=st0); r.play({600: 20100, 630: 20070, 635: 20075}); ev = r.close_events(); sj = {m: json.loads(s or '{}') for m, s in r.snaps}
        ok = r.trades().count("stale (past cash close)") == 1 and "exit_wait" not in sj[565] and "10:35 closed: stop (band/TWAP) after exit wait" in ev and not r.crash
        P(f"  {'PASS' if ok else 'FAIL'} {w}: yesterday's position + wait in the state file at start: stale_check closed it ({r.trades().count('stale (past cash close)')}x), wait dropped on first bar {'exit_wait' not in sj[565]}, today then: {ev}"); fails += not ok; r.done()
        # (d) wait left in state with NO position (e.g. closed by the cash close) -> dropped, and a new position today is not touched by it
        r = Run(w, False, env, NORMAL, state=dict(pos=None, exit_wait=dict(left=1, day=str(NORMAL), m=600))); r.play({600: 20100}); ev = r.close_events(); sj = {m: json.loads(s or '{}') for m, s in r.snaps}
        ok = "exit_wait" not in sj[565] and ev == ["10:00 opened BUY", "15:55 closed: early close 5 min before the cash close (demo test S7)"]; P(f"  {'PASS' if ok else 'FAIL'} {w}: orphan wait without a position: dropped on first bar {'exit_wait' not in sj[565]}; day then {ev}"); fails += not ok; r.done()
        # (e) today's position with a wait dated yesterday -> dropped, position kept, decided afresh at the next check
        r = Run(w, False, env, NORMAL, state=dict(pos=dict(deal_id="OLD2", side=1, px=20100.0, sz=0.5, day=str(NORMAL), t="x"), exit_wait=dict(left=1, day="2026-12-08", m=930)), clock0=ts_of(NORMAL, 590))
        r.play({595: 20100, 600: 20100}, start=595); ev = r.close_events(); sj = {m: json.loads(s or '{}') for m, s in r.snaps}; ok = "exit_wait" not in sj[595] and sj[595]["pos"] is not None and ev == ["15:55 closed: early close 5 min before the cash close (demo test S7)"]
        P(f"  {'PASS' if ok else 'FAIL'} {w}: position of today + wait dated yesterday: wait dropped {'exit_wait' not in sj[595]}, position kept, {ev}"); fails += not ok; r.done()
        # (f) garbage in the wait record -> no crash, position still closed the same day
        r = Run(w, False, env, NORMAL, state=dict(pos=dict(deal_id="OLD3", side=1, px=20100.0, sz=0.5, day=str(NORMAL), t="x"), exit_wait=dict(left="x", day=str(NORMAL))), clock0=ts_of(NORMAL, 601))
        r.play({605: 20070}, start=605); ev = r.close_events(); ok = not r.crash and json.loads(r.state())["pos"] is None; nerr = sum("step error" in l for l in r.mod._logs)
        P(f"  {'PASS' if ok else 'FAIL'} {w}: corrupt wait record (left='x', no m): crash {bool(r.crash)}, 'step error' log lines {nerr}, closes {ev}"); fails += not ok; r.done()
        # (g) bars5 with a single row / decision bar missing -> no crash
        r = Run(w, False, env, NORMAL, state=dict(pos=dict(deal_id="OLD4", side=1, px=20100.0, sz=0.5, day=str(NORMAL), t="x"), exit_wait=dict(left=3, day=str(NORMAL), m=630)), clock0=ts_of(NORMAL, 631))
        r.rng.bars5["NQ"] = r.rng.bars5["NQ"].iloc[0:0]; r.play({635: 20070}, start=635, end=650); ev = r.close_events(); ok = not r.crash and any("closed" in e for e in ev)
        P(f"  {'PASS' if ok else 'FAIL'} {w}: bars5 emptied during a wait (1 row at the first wait bar): crash {bool(r.crash)}, {ev}"); fails += not ok; r.done()
    P("=" * 150); P(f"HARNESS FAILS: {fails}")
    open(os.path.join(HERE, "harness_out.txt"), "w").write("\n".join(OUTL) + "\n")

if __name__ == "__main__": main()
