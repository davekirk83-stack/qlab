"""Checker 546 harness. Runs the REAL CoilEngine (on_bar5/step/open/close/sync/worker/on_tick/book) of the ORIGINAL, the PATCHED and the AMENDED engine file against the
same stubs (IG client, range engine with bars5, book) over scripted 5-minute bars, and compares every IG call, book call, state, state file, signals, trades, hold log and console line.
Run from anywhere: python3 -B harness.py   (works only under ./tmp_h, removed at the end). The worker thread is replaced by a synchronous single pass after every bar/tick
and the clock is scripted, so runs are exactly repeatable."""
import sys, os, io, json, types, shutil, importlib.util, contextlib, threading, datetime as dt
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + "/../../..")
FILES = dict(orig=REPO + "/src/ig_coil_engine.py", patched=HERE + "/proposal/ig_coil_engine_patched.py", amended=HERE + "/ig_coil_engine_amended.py")
TMP = HERE + "/tmp_h"; CLOCK = [None]; FLAGS = ("IG_COIL_ENTRY", "IG_COIL_TRACK", "IG_COIL_SKIP_UTC", "IG_COIL_GATES")


class FakeEvent:
    def __init__(s): s.seq = []
    def wait(s, t=None): return s.seq.pop(0) if s.seq else True
    def set(s): pass
class FakeThread:
    def __init__(s, *a, **k): pass
    def start(s): pass


def load(path, tag, live, env):
    out = f"{TMP}/{tag}"; os.makedirs(out, exist_ok=True)
    for k in FLAGS: os.environ.pop(k, None)
    os.environ.update(env)
    sys.modules["ig_mode"] = types.SimpleNamespace(OUT=out, LIVE=live)
    sys.modules["live_limits"] = types.SimpleNamespace(engines=lambda k: ["coil"], paused=lambda k: (False, ""), C=dict(book_loss_limits_gbp=dict(coil=50)))
    spec = importlib.util.spec_from_file_location("eng_" + tag.replace("/", "_"), path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.utcnow = lambda: CLOCK[0]
    m.threading = types.SimpleNamespace(RLock=threading.RLock, Event=FakeEvent, Thread=FakeThread)
    m.time = types.SimpleNamespace(sleep=lambda x: None, time=lambda: CLOCK[0].timestamp())
    for k in FLAGS: os.environ.pop(k, None)
    return m, out


class IG:
    def __init__(s): s.calls = []; s.pos = {}; s.tx = []; s.n = 0; s.px = 0.0; s.create = "accept"; s.fetch_fail = False; s.slip = 1.5
    def fetch_open_positions(s):
        s.calls.append(("fetch_open_positions",))
        if s.fetch_fail: raise RuntimeError("IG read failed")
        return dict(positions=[dict(v) for v in s.pos.values()])
    def _add(s, kw):
        s.n += 1; d = f"D{s.n}"; side = 1 if kw["direction"] == "BUY" else -1; lvl = round(s.px + side * s.slip, 1)
        s.pos[d] = dict(position=dict(dealId=d, direction=kw["direction"], size=kw["size"], level=lvl), market=dict(epic=kw["epic"])); return d, lvl
    def create_open_position(s, **kw):
        s.calls.append(("create_open_position", tuple(sorted((k, repr(v)) for k, v in kw.items()))))
        mode = s.create; s.create = "accept"
        if mode == "reject": return dict(dealStatus="REJECTED", reason="MARKET_CLOSED")
        if mode == "raise_unreadable": s.fetch_fail = True; s._add(kw); raise TimeoutError("timed out")
        d, lvl = s._add(kw); return dict(dealStatus="ACCEPTED", dealId=d, level=lvl)
    def update_open_position(s, **kw): s.calls.append(("update_open_position", tuple(sorted((k, repr(v)) for k, v in kw.items())))); return dict(dealStatus="ACCEPTED")
    def close_open_position(s, **kw):
        s.calls.append(("close_open_position", tuple(sorted((k, repr(v)) for k, v in kw.items())))); s.pos.pop(kw["deal_id"], None); return dict(dealStatus="ACCEPTED", level=round(s.px - 0.8, 1))
    def fetch_transaction_history(s, **kw): s.calls.append(("fetch_transaction_history", tuple(sorted(kw.items())))); return dict(transactions=list(s.tx))
    def stopout(s, post=True):
        for d, v in list(s.pos.items()):
            p = v["position"]; side = 1 if p["direction"] == "BUY" else -1; s.pos.pop(d)
            t = dict(transactionType="DEAL", openLevel=str(p["level"]), closeLevel=str(round(p["level"] - side * 50.3, 1)), size=("+" if side == 1 else "-") + str(p["size"]))
            if post: s.tx.append(t)
            else: s.held = t


class Beq:
    def __init__(s): s.calls = []; s.ok = True; s.s = dict(log=[["d", "coil", -10.0], ["d", "score", -500.0]])
    def day_ok(s): s.calls.append(("day_ok",)); return s.ok
    def cap(s, size, price, notional, mn): s.calls.append(("cap", size, round(price, 2), notional, mn)); return size
    def add(s, gbp, src): s.calls.append(("add", round(gbp, 4), src)); s.s["log"].append(["d", src, gbp])


class Eng:
    def __init__(s, hist): s.mkt = {"NQ": dict(min=0.2, epic="E", expiry="DFB")}; s.disabled = set(); s.epic2name = {"E": "NQ"}; s.bars5 = {"NQ": hist.copy()}


def bar(kind, p):
    """(open, high, low, close) from the previous close p. q quiet (+1), L long ignition (+30), S short ignition (-30), or ('c', dHigh, dLow, dClose) measured from p."""
    if kind == "q": return p, p + 5.5, p - 4.5, p + 1.0
    if kind == "L": return p, p + 32.0, p - 1.0, p + 30.0
    if kind == "S": return p, p + 1.0, p - 32.0, p - 30.0
    return p, p + kind[1], p + kind[2], p + kind[3]


def history(start, n=200, base=27000.0):
    idx = pd.date_range(end=start - pd.Timedelta(minutes=5), periods=n, freq="5min"); p = base; rows = []
    for _ in idx: o, h, l, c = bar("q", p); rows.append(dict(open=o, high=h, low=l, close=c)); p = c
    return pd.DataFrame(rows, index=idx), p


def run(tag, sc, name):
    """One scenario on one engine file. sc: start (UTC), bars [(kind, actions)], env, live, dry, state (initial state file)."""
    path = FILES[tag]; start = pd.Timestamp(sc["start"], tz="UTC"); CLOCK[0] = (start - pd.Timedelta(seconds=30)).to_pydatetime()
    m, out = load(path, f"{tag}/{name}", sc.get("live", False), sc.get("env", {}))
    if sc.get("state") is not None: json.dump(sc["state"], open(out + "/coil_state.json", "w"), indent=1)
    hist, p = history(start); ig = IG(); beq = Beq(); eng = Eng(hist); so = io.StringIO(); whats = []; n_sig = 0
    rd = lambda f: open(out + "/" + f).read() if os.path.isfile(out + "/" + f) else None
    def pump(e):
        if sc.get("dry"): return
        for _ in range(3): e.stop_evt.seq = [False, True]; e.worker()
    with contextlib.redirect_stdout(so):
        mk = lambda: m.CoilEngine(ig, "GBP", bool(sc.get("dry")), eng, beq, lambda: 1234.5, "NQ")
        e = mk(); ts = start
        for i, (kind, act) in enumerate(sc["bars"]):
            act = act or {}; o, h, l, c = bar(kind, p); p = c; ig.px = c
            CLOCK[0] = (ts + pd.Timedelta(minutes=5, seconds=2)).to_pydatetime()
            if act.get("restart"): e.end_of_job(); e = mk()
            if "create" in act: ig.create = act["create"]
            if "day_ok" in act: beq.ok = act["day_ok"]
            if "fetch_fail" in act: ig.fetch_fail = act["fetch_fail"]
            if act.get("stopout"): ig.stopout(post=act["stopout"] != "unposted")
            if act.get("post"): ig.tx.append(ig.held)
            if act.get("inject"): act["inject"](e, ig)
            if not act.get("missing"):
                row = pd.DataFrame([dict(open=o, high=h, low=l, close=c)], index=[ts]); eng.bars5["NQ"] = pd.concat([eng.bars5["NQ"], row])
                tk = act.get("ticks", 100)
                if not act.get("undelivered"): e.on_bar5("E", dict(ts=ts, open=o, high=h, low=l, close=c, vol=tk, delta=3, spread_sum=1.5 * tk))
                pump(e)
                for (bid, ofr) in act.get("quotes", []):
                    if e.st.get("pos"): e.on_tick(c + bid, c + ofr)
                    pump(e)
            s = rd("coil_signals.csv"); rows = s.strip().split("\n")[1:] if s else []
            new = [r.split(",")[11] for r in rows[n_sig:]]; n_sig = len(rows)
            whats.append((i, ts.strftime("%H:%M"), kind if isinstance(kind, str) else "c", new[0] if new else ""))
            ts += pd.Timedelta(minutes=5)
        e.end_of_job()
    logl = [x for x in so.getvalue().split("\n") if x and not x.startswith("  ") and not x.startswith("Traceback")]
    return dict(ig=ig.calls, beq=beq.calls, st=json.loads(json.dumps(e.st)), state_file=rd("coil_state.json"), signals=rd("coil_signals.csv"), trades=rd("coil_trades.csv"),
                holdlog=rd("coil_hold_log.csv"), log=logl, whats=whats, files=sorted(os.listdir(out)))


KEYS = ["ig", "beq", "st", "state_file", "signals", "trades", "holdlog", "log", "files"]
Q = lambda n: [("q", None)] * n
def real_pos(e, ig):
    ig.pos["X9"] = dict(position=dict(dealId="X9", direction="BUY", size=0.2, level=27000.0), market=dict(epic="E"))
    e.st["pos"] = dict(side=1, sz=0.2, sig_ts="2026-12-30T13:00:00+00:00", sig_close=27000.0, atr=10.0, spread=1.5, armed=False, day=None, job="x", fails=0, miss=0, t="x", deal_id="X9", px=27000.0, best=27000.0, want=26950.0, ig_stop=26950.0)
    e.st["pos"]["day"] = e.st.get("_day") or "2026-12-30"

# ---------------------------------------------------------------- A. scenarios for the live-safety comparison (no hold10 anywhere)
DAY = ([("q", None), ("L", None),                                  # 1 taken (accepted, fill 1.5 away -> the worker moves the stop)
        ("q", dict(quotes=[(49.0, 51.0), (60.0, 62.0)]))] + Q(4) +   # 2 quotes arm the trail and ratchet it
       [("L", None),                                                  # 7 skipped: in position
        ("q", dict(stopout=True)), ("q", None)] + Q(3) +              # 8-9 IG stop fills: one empty read, then booked from the transaction history
       [("L", None)] + Q(5) +                                         # 13 skipped: cooloff
       [("S", None)] + Q(5) +                                         # 19 rejected: trend gate
       [("L", dict(create="reject"))] + Q(5) +                        # 25 order rejected by IG
       [("L", dict(create="raise_unreadable"))] + Q(5) +              # 31 order call raised and IG cannot be read -> UNCONFIRMED
       [("L", None),                                                  # 37 still unreadable: blocked (in position)
        ("q", dict(fetch_fail=False)),                                # 38 resolved: the position is at IG
        ("q", dict(stopout="unposted")), ("q", None)] + Q(2) +        # 39-40 closed at IG, exit price not posted -> pending
       [("L", None),                                                  # 43 skipped: last exit not settled
        ("q", dict(post=True))] + Q(5) +                              # 44 settled
       [("L", dict(day_ok=False))] + Q(5) +                           # 50 skipped: book day stop
       [("L", dict(day_ok=True, ticks=5))] + Q(5) +                   # 56 skipped: stalled-stream bar
       [("L", None), ("q", None)])                                    # 62 taken again; left open at the end of the job
A = {
    "A1 trading day: taken, in position, trail, stop-out, cooloff, rejected, IG reject, unconfirmed, pending, day stop, stalled": dict(start="2026-12-30 14:00", bars=DAY),
    "A2 5 trades today": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("L", None)], state=dict(pos=None, days={"2026-12-30": 5}, last_exit=None, pending=None)),
    "A3 day end: taken 15:35 NY, closed 15:55 NY, signal in the closed window": dict(start="2026-12-30 20:25", bars=[("q", None), ("q", None), ("L", None), ("q", None), ("q", None), ("L", None), ("L", None), ("q", None)]),
    "A4 dry job: taken dry, dry stop-out on the bar, cooloff": dict(start="2026-12-30 14:00", dry=True, bars=[("q", None), ("L", None), ("q", None), (("c", 1.0, -95.0, -60.0), None), ("L", None)] + Q(6) + [("L", None), ("q", None)]),
    "A5 short taken in a downtrend-free tape (gates off) and a missing bar": dict(start="2026-12-30 14:00", env=dict(IG_COIL_GATES="0"), bars=[("q", None), ("S", None), ("q", dict(missing=True)), ("q", None), ("L", None), ("q", None)]),
    "A6 state file already holding demo keys (wait, track)": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None)],
        state=dict(pos=None, days={}, last_exit=None, pending=None, wait=dict(bar="2026-12-30T13:55:00+00:00", side=1, close=27200.0, r=dict(side=1.0, atr=10.0)), track=[dict(bar="2026-12-30T13:55:00+00:00", side=1, close=27200.0, what="x")])),
}
MODES = [("LIVE, no flags", True, {}), ("LIVE, IG_COIL_ENTRY=hold10 + IG_COIL_TRACK=1 in the environment", True, dict(IG_COIL_ENTRY="hold10", IG_COIL_TRACK="1")), ("DEMO, neither flag", False, {}),
         ("DEMO, neither flag, IG_COIL_SKIP_UTC=7-13 (today's demo workflow)", False, dict(IG_COIL_SKIP_UTC="7-13"))]

if os.path.exists(TMP): shutil.rmtree(TMP)
print("=" * 30, "A. LIVE SAFETY: original against patched and amended", "=" * 30); bad = 0; k = 0
for name, sc0 in A.items():
    for mname, live, env in MODES:
        k += 1; sc = dict(sc0, live=live, env=dict(sc0.get("env", {}), **env)); a = run("orig", sc, f"a{k}")
        res = []
        for tag in ("patched", "amended"):
            b = run(tag, sc, f"a{k}"); d = [x for x in KEYS if a[x] != b[x]]; bad += bool(d); res.append(f"{tag} {'IDENTICAL' if not d else 'DIFFERENT in ' + ','.join(d)}")
            for x in d: print(f"      {x}: orig {a[x]!r}\n      {x}: {tag} {b[x]!r}")
        ord_ = sum(c[0] == "create_open_position" for c in a["ig"]); cl = sum(c[0] == "close_open_position" for c in a["ig"]); up = sum(c[0] == "update_open_position" for c in a["ig"])
        print(f"{name} | {mname}\n    original: IG calls {len(a['ig'])} (orders {ord_}, stop moves {up}, closes {cl}), book calls {len(a['beq'])}, log lines {len(a['log'])}, files {a['files']}\n    " + " | ".join(res))
        if mname == "LIVE, no flags":
            print("    what happened, bar by bar (original): " + "; ".join(f"{i} {t} {kd}:{w}" for i, t, kd, w in a["whats"] if w))
            for ln in a["log"]:
                if any(x in ln for x in ("OPEN", "CLOSED", "UNCONFIRMED", "resolved", "ARMED", "not posted", "rejected", "refused")): print("      log:", ln)
print(f"\nA. comparisons with ANY difference: {bad} of {k * 2}")

# ---------------------------------------------------------------- B. demo behaviour with the flags on
ON = dict(IG_COIL_ENTRY="hold10", IG_COIL_TRACK="1")
def inj_days(e, ig): e.st["days"]["2026-12-30"] = 5
def inj_pending(e, ig): e.st["pending"] = dict(side=1, sz=0.2, px=1.0, ig_stop=1.0, armed=False, tries=0, how="IG stop", sig_ts="x", sig_close=1.0, spread=1.0, atr=1.0, best=1.0, want=1.0, t="x", job="x")
B = {
    "a  signal, two quiet bars": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None), ("q", None), ("q", None), ("q", None)]),
    "b1 wait bar low exactly 30.0 against": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), (("c", 3.0, -30.0, 1.0), None), ("q", None), ("q", None)]),
    "b2 wait bar low 29.9 against": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), (("c", 3.0, -29.9, 1.0), None), ("q", None), ("q", None)]),
    "b3 second wait bar low 45 against": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), (("c", 3.0, -46.0, -20.0), None), ("q", None)]),
    "c1 price 25.1 beyond at the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), (("c", 13.0, -1.0, 12.0), None), (("c", 14.0, -1.0, 13.1), None), ("q", None)]),
    "c2 price exactly 25.0 beyond": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), (("c", 13.0, -1.0, 12.0), None), (("c", 14.0, -1.0, 13.0), None), ("q", None)]),
    "d1 first wait bar missing": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", dict(missing=True)), ("q", None), ("q", None)]),
    "d2 decision bar missing, next bar arrives (late)": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(missing=True)), ("q", None), ("q", None)]),
    "d3 decision bar stored but built from a stalled stream (5 ticks)": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(ticks=5)), ("q", None)]),
    "e1 second signal during the wait": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("L", None), ("q", None), ("q", None), ("q", None)]),
    "e2 first signal held out, fresh setup ON the decision bar": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), (("c", 3.0, -31.0, 1.0), None), ("L", None), ("q", None), ("q", None), ("q", None)]),
    "f1 real position appears before the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(inject=real_pos)), ("q", None)]),
    "f2 unsettled exit at the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(inject=inj_pending)), ("q", dict(inject=lambda e, ig: e.st.update(pending=None)))]),
    "f3 5 trades reached before the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(inject=inj_days)), ("q", None)]),
    "f4 book day stop at the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(day_ok=False)), ("q", None)]),
    "f5 IG rejects the order at the decision": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(create="reject")), ("q", None)]),
    "f6 order unconfirmed at the decision, resolved next bar": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(create="raise_unreadable")), ("q", dict(fetch_fail=False)), ("q", None)]),
    "g1 job restart between signal and decision, then stop-out": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(restart=True)), ("q", dict(stopout=True)), ("q", None), ("q", None)]),
    "g2 job restart, new job's first bar is after the decision bar": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", dict(undelivered=True)), ("q", dict(restart=True)), ("q", None)]),
    "h1 signal bar 15:40 NY: decision bar 15:50 is in the closed window": dict(start="2026-12-30 20:35", bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None)]),
    "h2 signal bar 15:35 NY: dealt 15:50, flattened 15:55": dict(start="2026-12-30 20:30", bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None), ("q", None)]),
    "h3 wait carried over the weekend (signal Fri 15:40 NY, next bar Sun 18:05 NY)": dict(start="2027-01-03 23:00", bars=[("q", None), ("q", None), ("q", None)], state=dict(pos=None, days={}, last_exit=None, pending=None, wait=dict(bar="2027-01-01T20:40:00+00:00", side=1, close=27100.0, r=dict(side=1, atr=10.0)))),
    "i1 stand-aside hours 07-13 UTC: signal bar 06:50, order would go at 07:05": dict(start="2026-12-30 06:45", env=dict(IG_COIL_SKIP_UTC="7-13"), bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None)]),
    "i2 stand-aside hours: signal bar 12:50 UTC (order would go 13:05)": dict(start="2026-12-30 12:45", env=dict(IG_COIL_SKIP_UTC="7-13"), bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None)]),
    "j1 dry job with the flags": dict(start="2026-12-30 14:00", dry=True, bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None), (("c", 1.0, -95.0, -60.0), None), ("q", None)]),
    "j2 dry job, flags on, a REAL position on the book": dict(start="2026-12-30 14:00", dry=True, bars=[("q", None), ("L", None), ("q", None), ("q", None)], state=dict(pos=dict(deal_id="REAL1", side=1, sz=0.2, px=27000.0, day="2026-12-30", armed=False, best=27000.0, want=26950.0, ig_stop=26950.0), days={}, last_exit=None, pending=None, wait=dict(bar="2026-12-30T13:50:00+00:00", side=1, close=27200.0, r=dict(side=1, atr=10.0)))),
    "k1 flag mistyped (IG_COIL_ENTRY=hold) with an old wait in the state file": dict(start="2026-12-30 14:00", env=dict(IG_COIL_ENTRY="hold", IG_COIL_TRACK="0"), bars=[("q", None), ("L", None), ("q", None), ("q", None), ("L", None), ("q", None)],
        state=dict(pos=None, days={}, last_exit=None, pending=None, wait=dict(bar="2026-12-29T13:55:00+00:00", side=1, close=27200.0, r=dict(side=1, atr=10.0)))),
    "k2 flags switched off with a wait stored": dict(start="2026-12-30 14:00", env=dict(IG_COIL_ENTRY="", IG_COIL_TRACK=""), bars=[("q", None), ("L", None), ("q", None), ("q", None)],
        state=dict(pos=None, days={}, last_exit=None, pending=None, wait=dict(bar="2026-12-30T13:55:00+00:00", side=1, close=27200.0, r=dict(side=1, atr=10.0)))),
    "k3 flag switched back on with an old wait stored": dict(start="2026-12-30 14:00", bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None)],
        state=dict(pos=None, days={}, last_exit=None, pending=None, wait=dict(bar="2026-12-29T13:55:00+00:00", side=1, close=27200.0, r=dict(side=1, atr=10.0)))),
    "l1 short signal (gates off), two quiet bars, stop-out": dict(start="2026-12-30 14:00", env=dict(IG_COIL_GATES="0"), bars=[("q", None), ("S", None), (("c", 4.5, -5.5, -1.0), None), (("c", 4.5, -5.5, -1.0), None), ("q", dict(stopout=True)), ("q", None), ("q", None)]),
    "m1 TRACK only (entry at market) ": dict(start="2026-12-30 14:00", env=dict(IG_COIL_ENTRY="", IG_COIL_TRACK="1"), bars=[("q", None), ("L", None), ("q", None), ("q", None), ("q", None), ("q", None), ("q", None)]),
}
print("\n" + "=" * 30, "B. DEMO, flags on (IG_COIL_ENTRY=hold10, IG_COIL_TRACK=1 unless the scenario says otherwise)", "=" * 30)
for name, sc0 in B.items():
    sc = dict(sc0, live=False, env=dict(ON, **sc0.get("env", {}))); print(f"\n--- {name}")
    out = {}
    for tag in ("patched", "amended"):
        try: r = out[tag] = run(tag, sc, "b_" + name.split()[0])
        except Exception as ex: print(f"  [{tag}] HARNESS RUN RAISED {type(ex).__name__}: {ex}"); continue
        orders = [dict(c[1]) for c in r["ig"] if c[0] == "create_open_position"]; p = r["st"].get("pos")
        print(f"  [{tag}] signals: " + "; ".join(f"{t} {kd}:{w}" for i, t, kd, w in r["whats"] if w))
        print(f"  [{tag}] orders sent {len(orders)}" + "".join(f" | {o['direction']} size {o['size']} stop_level {o['stop_level']}" for o in orders) + f" | closes {sum(c[0] == 'close_open_position' for c in r['ig'])} | days {r['st']['days']} | wait left {r['st'].get('wait')!r} | track left {len(r['st'].get('track') or [])}")
        if p: print(f"  [{tag}] position: side {p['side']!r} deal {p.get('deal_id')} px {p.get('px')} signal_bar {p.get('sig_ts')} signal_close {p.get('sig_close')} day {p.get('day')} ig_stop {p['ig_stop']}" + (" UNCONFIRMED" if p.get("unconfirmed") else ""))
        for ln in r["log"]:
            if any(x in ln for x in ("hold", "OPEN", "CLOSED", "error", "entry mode", "IG_COIL_ENTRY")): print(f"  [{tag}] log: {ln}")
        if r["holdlog"]: print("\n".join(f"  [{tag}] hold_log: {x}" for x in r["holdlog"].strip().split("\n")[1:]))
        if r["trades"]: print("\n".join(f"  [{tag}] trades: {x}" for x in r["trades"].strip().split("\n")[1:]))
    if len(out) == 2: print("  patched and amended: " + ("SAME" if all(out["patched"][x] == out["amended"][x] for x in KEYS) else "DIFFER in " + ",".join(x for x in KEYS if out["patched"][x] != out["amended"][x])))
r = run("amended", dict(B["a  signal, two quiet bars"], live=False, env=ON), "hdr")
print("\nhold log header:", r["holdlog"].split("\n")[0]); print("column counts per row:", sorted({len(x.split(",")) for x in r["holdlog"].strip().split("\n")}))
print("state file after a wait is stored parses as JSON:", bool(json.loads(r["state_file"])))
shutil.rmtree(TMP)
for root, ds, fs in os.walk(HERE):
    for d in ds:
        if d == "__pycache__": shutil.rmtree(os.path.join(root, d))
