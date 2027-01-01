"""Checker 543 harness: run the REAL step()/open() of the original and the patched Score engine against identical stubs and compare
IG calls, book calls, state, state file, console log and the signal rows. Run: python3 -B harness.py   (writes only under ./tmp_h, removed at the end)."""
import sys, os, io, json, types, shutil, importlib.util, contextlib, datetime as dt
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + "/../../..")
ORIG = REPO + "/src/ig_score_engine.py"; PATCHED = HERE + "/proposal/ig_score_engine_patched.py"
EXTRA = sys.argv[1] if len(sys.argv) > 1 else None          # optional third engine file (the reviewer's amended line) to run as well
TMP = HERE + "/tmp_h"
FIXED = dt.datetime(2026, 12, 30, 15, 0, 7, tzinfo=dt.timezone.utc)
TS = pd.Timestamp("2026-12-30 14:55:00", tz="UTC")           # a 09:55 New York bar, Wednesday


def load(path, tag, live=False):
    out = f"{TMP}/{tag}"; os.makedirs(out, exist_ok=True)
    sys.modules["ig_mode"] = types.SimpleNamespace(OUT=out, LIVE=live)
    spec = importlib.util.spec_from_file_location("eng_" + tag, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.utcnow = lambda: FIXED
    return m, out


class IG:
    def __init__(s, sc): s.sc = sc; s.calls = []; s.nfetch = 0
    def fetch_open_positions(s):
        s.nfetch += 1; s.calls.append(("fetch_open_positions",))
        if s.sc.get("fetch_raise_at") and s.nfetch in s.sc["fetch_raise_at"]: raise RuntimeError("IG read failed")
        pos = [dict(position=dict(dealId="OLD1", direction="BUY", size=1.0, level=100.0), market=dict(epic="X"))]
        if s.sc.get("appears_after") and s.nfetch >= s.sc["appears_after"]:
            pos.append(dict(position=dict(dealId="NEW9", direction="BUY", size=0.2, level=25010.5), market=dict(epic="E")))
        return dict(positions=pos)
    def create_open_position(s, **kw):
        s.calls.append(("create_open_position", tuple(sorted(kw.items()))))
        r = s.sc.get("create")
        if isinstance(r, Exception): raise r
        return r
    def update_open_position(s, **kw): s.calls.append(("update_open_position", tuple(sorted(kw.items())))); return dict(dealStatus="ACCEPTED")
    def close_open_position(s, **kw): s.calls.append(("close_open_position", tuple(sorted(kw.items())))); return dict(dealStatus="ACCEPTED", level=25000.0)


class Beq:
    def __init__(s, sc): s.sc = sc; s.calls = []; s.s = dict(log=sc.get("beqlog", []))
    def day_ok(s): s.calls.append(("day_ok",)); return s.sc.get("day_ok", True)
    def cap(s, size, price, notional, mn):
        s.calls.append(("cap", size, price, notional, mn))
        if s.sc.get("cap_raise"): raise ValueError("cap blew up")
        return s.sc.get("cap", size)
    def add(s, gbp, src): s.calls.append(("add", gbp, src))


class Eng:
    mkt = {"NQ": dict(min=0.2, epic="E", expiry="DFB")}; disabled = set(); epic2name = {"E": "NQ"}
    def exit_levels(s, name, lst): return {}


def buf():
    idx = pd.date_range(end=TS, periods=900, freq="5min"); n = len(idx)
    return pd.DataFrame(dict(open=25000.0, high=25010.0, low=24990.0, close=25003.3, vol=100.0, delta=10.0, spread=1.37), index=idx)


def run(path, tag, name, sc):
    m, out = load(path, f"{tag}_{name}", live=sc.get("live", False))
    if sc.get("live"):   # live construction reads config through live_limits: stub it
        sys.modules["live_limits"] = types.SimpleNamespace(engines=lambda k: ["score"], paused=lambda k: (False, ""), C=dict(book_loss_limits_gbp=dict(score=sc.get("limit", 0))))
    m.load_logged = lambda *a, **k: buf()
    row = dict(atr=20.0, htf=1.0, side=float(sc.get("side", 1)), setup=41.26, trigger=72.44, agree=True)
    m.scores = lambda b: pd.DataFrame([row, row])
    import time as _time
    sleeps = []; real_sleep = _time.sleep; _time.sleep = lambda x: sleeps.append(x)
    ig = IG(sc); beq = None if sc.get("no_beq") else Beq(sc); nf_calls = []
    def notional():
        nf_calls.append(1)
        if sc.get("notional_raise"): raise RuntimeError("notional read failed")
        return 1234.5
    so = io.StringIO(); exc = None
    try:
        with contextlib.redirect_stdout(so):
            e = m.ScoreEngine(ig, "GBP", bool(sc.get("dry")), Eng(), beq, notional, "NQ")
            if sc.get("pos"): e.st["pos"] = dict(sc["pos"])
            if sc.get("save_raise"):
                def bad(): raise OSError("disk full on save")
                e.save = bad
            if sc.get("sig_dir"): os.makedirs(out + "/score_signals.csv")   # the signal log cannot be opened for writing (a folder sits at its path)
            if sc.get("siglog_raise"):
                def badlog(*a, **k): raise OSError("cannot write the signal log")
                e.sig_log = badlog
            if sc.get("via_on_bar5"):
                e.on_bar5("E", dict(ts=TS.isoformat(), open=25000.0, high=25010.0, low=24990.0, close=25003.3, vol=100, delta=10, spread_sum=137.0))
            else:
                try: e.step(TS)
                except BaseException as ex: exc = f"{type(ex).__name__}: {ex}"
    finally: _time.sleep = real_sleep
    rd = lambda f: open(f).read() if os.path.isfile(f) else None
    sig = rd(out + "/score_signals.csv"); rows = [x.split(",") for x in sig.strip().split("\n")[1:]] if sig else []
    # the console log with traceback lines reduced to the exception line (file paths and line numbers differ between the two files by design)
    logl = [l for l in so.getvalue().split("\n") if l and not l.startswith("  ") and not l.startswith("Traceback") and "During handling" not in l]
    return dict(ig=ig.calls, beq=(beq.calls if beq else None), notional_calls=len(nf_calls), sleeps=sleeps, st=json.loads(json.dumps(e.st)), state_file=rd(out + "/score_state.json"),
                trades=rd(out + "/score_trades.csv"), log=logl, exc=exc, sig_rows_wo_what=[r[:6] + r[7:] for r in rows], what=[r[6] for r in rows], ncols=[len(r) for r in rows], header=(sig.split("\n")[0] if sig else None))


ACC = dict(dealStatus="ACCEPTED", level=25004.1, dealId="D1")
POS = dict(deal_id="D0", side=1, px=25000.0, sz=0.2, sig_ts=(TS - pd.Timedelta(minutes=10)).isoformat(), sig_close=24999.0, atr=20.0, spread=1.4, best=25000.0, be=False, stop=24955.0, tgt=25180.0, trigger=70.0, t="2026-12-30T14:50:01+00:00")
SC = {
    "01 accepted order (buy)": dict(create=ACC),
    "02 accepted order (sell)": dict(create=ACC, side=-1),
    "03 accepted, no book object": dict(create=ACC, no_beq=True),
    "04 cap refusal": dict(cap=0.0, create=ACC),
    "05 cap scales the size down": dict(cap=0.1, create=ACC),
    "06 cannot read positions": dict(fetch_raise_at=[1], create=ACC),
    "07 rejected order": dict(create=dict(dealStatus="REJECTED", reason="MARKET_CLOSED")),
    "08 unconfirmed (call raised), found": dict(create=TimeoutError("timed out"), appears_after=3),
    "09 unconfirmed (no status), found": dict(create=dict(dealStatus=None), appears_after=2),
    "10 unconfirmed, not found": dict(create=TimeoutError("timed out")),
    "11 unconfirmed, resolve reads fail": dict(create=None, fetch_raise_at=[2, 3, 4]),
    "12 accepted but level missing, found": dict(create=dict(dealStatus="ACCEPTED", level=None, dealId="D1"), appears_after=2),
    "13 dry mode": dict(dry=True, create=ACC),
    "14 dry mode, cap refusal": dict(dry=True, cap=0.0),
    "15 open() raises BEFORE the order (cap)": dict(cap_raise=True, create=ACC),
    "16 open() raises BEFORE the order (notional)": dict(notional_raise=True, create=ACC),
    "17 open() raises AFTER an accepted order (no dealId)": dict(create=dict(dealStatus="ACCEPTED", level=25004.1)),
    "18 open() raises AFTER the position is recorded (save)": dict(create=ACC, save_raise=True),
    "19 same as 17 through on_bar5 (runner path)": dict(create=dict(dealStatus="ACCEPTED", level=25004.1), via_on_bar5=True),
    "20 accepted through on_bar5 (runner path)": dict(create=ACC, via_on_bar5=True),
    "21 book day stop": dict(day_ok=False, create=ACC),
    "22 live loss limit reached": dict(live=True, limit=50, beqlog=[["d", "score", -60.0]], create=ACC),
    "23 live, limit not reached, accepted": dict(live=True, limit=50, beqlog=[["d", "score", -10.0]], create=ACC),
    "24 position already open (managed, no signal)": dict(pos=POS, create=ACC),
    "25 signal log cannot be OPENED (folder missing/not writable)": dict(create=ACC, sig_dir=True),
    "26 signal log opens but the WRITE fails (disk full)": dict(create=ACC, siglog_raise=True),
    "27 position stays open (managed, no signal)": dict(pos=dict(POS, deal_id="OLD1"), create=ACC),
}
INTENDED = {"04 cap refusal": "skipped: 5x exposure cap", "14 dry mode, cap refusal": "skipped: 5x exposure cap", "06 cannot read positions": "no trade: cannot read open positions",
            "07 rejected order": "no trade: order rejected", "10 unconfirmed, not found": "no trade: order unconfirmed", "11 unconfirmed, resolve reads fail": "no trade: order unconfirmed"}
KEYS = ["ig", "beq", "notional_calls", "sleeps", "st", "state_file", "trades", "log", "exc", "sig_rows_wo_what", "ncols", "header"]

if os.path.exists(TMP): shutil.rmtree(TMP)
bad = 0
variants = [("patched", PATCHED)] + ([("amended", EXTRA)] if EXTRA else [])
for name, sc in SC.items():
    key = name.split()[0]
    a = run(ORIG, "orig", key, sc)
    for tag, path in variants:
        b = run(path, tag, key, sc)
        diffs = [k for k in KEYS if a[k] != b[k]]
        opened = bool(a["st"].get("pos")) and not sc.get("pos")
        order = sum(1 for c in a["ig"] if c[0] == "create_open_position")
        verdict = "IDENTICAL" if not diffs else "DIFFERENT in " + ",".join(diffs)
        if diffs: bad += 1
        print(f"{name} [{tag}]\n    IG calls {len(a['ig'])} (orders sent {order}) | position recorded {opened} | exception {a['exc']}\n    behaviour/state/log/CSV shape: {verdict}\n    'what' original {a['what']} -> {tag} {b['what']}" +
              (f"   [intended: {INTENDED[name]}]" if name in INTENDED else ""))
        if name in INTENDED and b["what"] != [INTENDED[name]]: bad += 1; print("    !! 'what' is not the intended text")
        if name not in INTENDED and a["what"] != b["what"]: print("    ** 'what' changed on a path not listed as intended")
        for k in diffs: print(f"      {k}: original {a[k]!r}\n      {k}: {tag} {b[k]!r}")
print("\nscenarios with any difference other than the 'what' cell:", bad)
shutil.rmtree(TMP)
