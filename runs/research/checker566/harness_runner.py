"""Checker 566: runner-side checks. Stubs the broker libraries (trading_ig, lightstreamer are not even installed here); nothing is contacted.
Usage: python3 -B harness_runner.py demo|live [engine file]"""
import os, sys, json, types, shutil, io, contextlib, importlib.util, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..")); MODE = sys.argv[1]
ENGF = os.path.join(HERE, sys.argv[2] if len(sys.argv) > 2 else "ig_prefomc_engine_amended.py")
TMP = os.path.join(HERE, "tmp", "runner_" + MODE + "_" + os.path.basename(ENGF)[:-3]); shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP + "/mod")
shutil.copy(ENGF, TMP + "/mod/ig_prefomc_engine.py")
os.environ["IG_OUT"] = TMP; os.environ["IG_MODE"] = MODE; os.environ["QLAB_ROOT"] = ROOT
if MODE == "live": os.environ["IG_LIVE_CONFIRMED"] = "CAP021-AMENDED-2026-11-09-IG-WIDER-500"
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, TMP + "/mod")
RES = []
def check(name, ok, detail=""): RES.append(ok); print(("PASS " if ok else "FAIL ") + name + (("  | " + detail) if detail else ""))
PROP = os.path.join(HERE, "proposal", "ig_runner.py"); CUR = os.path.join(ROOT, "src", "ig_runner.py")
src = open(PROP).read(); cur = open(CUR).read()
import difflib
d = [l for l in difflib.unified_diff(cur.splitlines(), src.splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
check("runner diff: only added lines, none removed or changed", all(l.startswith("+") for l in d) and len(d) == 10, f"{len([l for l in d if l.startswith('+')])} added, {len([l for l in d if l.startswith('-')])} removed")
check("every added line belongs to the pre-Fed engine (its start block, its on_bar5 call, its state file in the never-adopt list)", all(("prefomc" in l.lower() or "pre-Fed" in l or l[1:].strip() == "try:") for l in d), "")
yd = [l for l in difflib.unified_diff(open(os.path.join(ROOT, ".github/workflows/ig-demo.yml")).read().splitlines(), open(os.path.join(HERE, "proposal/ig-demo.yml")).read().splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
check("ig-demo.yml diff: one added env line IG_PREFOMC", len(yd) == 1 and yd[0].strip().startswith('+          IG_PREFOMC: "1"'.strip()), yd[0][:60])
live_yml = open(os.path.join(ROOT, ".github/workflows/ig-live.yml")).read(); dl = open(os.path.join(ROOT, ".github/workflows/ig-daily-live.yml")).read()
check("ig-live.yml and ig-daily-live.yml do not set IG_PREFOMC", "PREFOMC" not in live_yml and "PREFOMC" not in dl)
cfg = json.load(open(os.path.join(ROOT, "config/live_pot.json"))); allnames = [e.lower() for b in cfg["books"].values() for e in b["engines"]]
check("'prefomc' is in no live book of config/live_pot.json", "prefomc" not in allnames, str(cfg["books"]["intraday"]["engines"]))

# the start-up block, exactly as written in the proposal, run against a stand-in runner object
m = re.search(r"        self\.prefomc = None\n.*?self\.prefomc = None\n", src, re.S); block = "\n".join(l[8:] for l in m.group(0).splitlines())
logs = []
class Eng: mkt = {"NQ": dict(epic="IX.D.NASDAQ.CASH.IP", expiry="DFB", min=0.01)}; disabled = set(); epic2name = {"IX.D.NASDAQ.CASH.IP": "NQ"}; bars5 = {}
class IGNever:
    def __getattr__(self, k): raise AssertionError("broker call attempted: " + k)
def start(env, engine=Eng()):
    import traceback
    os.environ.pop("IG_PREFOMC", None)
    if env is not None: os.environ["IG_PREFOMC"] = env
    sys.modules.pop("ig_prefomc_engine", None); logs.clear()
    self = types.SimpleNamespace(ig=IGNever(), ccy="GBP", engine=engine, beq=None, open_notional=lambda: 0.0); dry = False
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): exec(block, dict(os=os, traceback=traceback, log=lambda *a: logs.append(" ".join(map(str, a))), self=self, dry=dry))
    return self.prefomc, "ig_prefomc_engine" in sys.modules, buf.getvalue()

if MODE == "live":
    import ig_mode; check("this process is in LIVE mode (ig_mode.LIVE True, OUT is the temp folder)", ig_mode.LIVE and ig_mode.OUT == TMP)
    e, imported, _ = start(None); check("LIVE, ig-live.yml env as it stands (no IG_PREFOMC): engine not started, its module not even imported", e is None and not imported)
    e, imported, _ = start("1"); check("LIVE, even if IG_PREFOMC=1 were set by mistake: engine refuses (SystemExit) and the runner carries on with prefomc = None", e is None and logs and "not in the live intraday engines" in logs[0], logs[0].splitlines()[-1] if logs else "")
    check("no state or trades file created on the live side", not any(f.startswith("prefomc") for f in os.listdir(TMP)), str(os.listdir(TMP)))
    c2 = json.loads(json.dumps(cfg)); c2["manual_pause"]["prefomc"] = "test"; c2["books"]["intraday"]["engines"].append("prefomc"); open(TMP + "/pot.json", "w").write(json.dumps(c2))
    print("     (for information: the ONLY two switches that would let it trade live are IG_PREFOMC=1 in ig-live.yml AND 'prefomc' in config/live_pot.json books.intraday.engines - both DK-controlled files, neither touched by the proposal)")
else:
    e, imported, out = start("1"); check("DEMO with IG_PREFOMC=1: engine starts", e is not None, out.strip()[9:150])
    e, imported, _ = start(None); check("DEMO without IG_PREFOMC: not started", e is None and not imported)
    e, imported, _ = start("1", engine=None); check("DEMO, range engine failed to start (self.engine None): pre-Fed engine not started, no error", e is None)
    os.rename(os.path.join(ROOT, "runs/fomc_dates.txt"), os.path.join(ROOT, "runs/fomc_dates.txt.chk566"))
    try: e, imported, _ = start("1")
    finally: os.rename(os.path.join(ROOT, "runs/fomc_dates.txt.chk566"), os.path.join(ROOT, "runs/fomc_dates.txt"))
    check("start-up with the dates file missing: error caught and logged, runner carries on", e is None and logs and "FileNotFoundError" in logs[0], logs[0].splitlines()[-1] if logs else "")
    open(TMP + "/prefomc_state.json", "w").write("{not json"); e, imported, _ = start("1"); os.remove(TMP + "/prefomc_state.json")
    check("start-up with a corrupt state file: error caught and logged, runner carries on", e is None and logs and "JSONDecodeError" in logs[0], logs[0].splitlines()[-1] if logs else "")
    # runner methods on a stand-in object: import both runner files with the broker libraries stubbed
    for mname in ("trading_ig", "lightstreamer", "lightstreamer.client"):
        mod = types.ModuleType(mname); sys.modules[mname] = mod
    for n in ("IGService", "IGStreamService"): setattr(sys.modules["trading_ig"], n, object)
    for n in ("Subscription", "SubscriptionListener", "LightstreamerClient", "ClientListener"): setattr(sys.modules["lightstreamer.client"], n, object)
    def load(path, name):
        sp = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(sp)
        with contextlib.redirect_stdout(io.StringIO()): sp.loader.exec_module(mod)
        return mod
    RP = load(PROP, "runner_prop"); RC = load(CUR, "runner_cur")
    class Boom:
        def on_bar5(self, epic, c): raise RuntimeError("boom inside on_bar5")
    class Count:
        n = 0
        def on_bar5(self, epic, c): Count.n += 1
    r = object.__new__(RP.Runner); r.cur = {"OTHER.EPIC": dict(ts=None)}; r.engine = None; r.prefomc = Boom(); r.flush = Count(); r.overnight = Count()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): r.close_bar("OTHER.EPIC")
    check("exception inside the pre-Fed on_bar5 is caught by the runner and logged; the engines before it had their bar", "pre-Fed engine error" in buf.getvalue() and "boom inside on_bar5" in buf.getvalue() and Count.n == 2, buf.getvalue().splitlines()[0][9:])
    r = object.__new__(RP.Runner); r.cur = {"OTHER.EPIC": dict(ts=None)}; r.engine = None   # attribute not set yet (a bar closing before __init__ has reached that line)
    try: r.close_bar("OTHER.EPIC"); ok = True
    except Exception as ex: ok = False
    check("a bar closing before the runner has set self.prefomc does not raise (getattr guard)", ok)
    # position adoption by the Ignition side of the runner at start-up
    class IG:
        def fetch_open_positions(self): return {"positions": [dict(market=dict(epic=RP.EPIC), position=dict(dealId="PREFOMC1", direction="BUY", level=25000.0, stopLevel=24250.0, size=0.02, createdDateUTC="x"))]}
    json.dump(dict(pos=dict(deal_id="PREFOMC1", px=25000.0, sz=0.02, day="2027-01-26", exit_day="2027-01-27", t="x"), done="2027-01-27"), open(TMP + "/prefomc_state.json", "w"))
    out = {}
    for tag, R in (("proposal", RP), ("current", RC)):
        r = object.__new__(R.Runner); r.ig = IG(); r.state = {}; r.pos = None
        with contextlib.redirect_stdout(io.StringIO()): r.recover_position()
        out[tag] = r.pos
    check("restart while the pre-Fed position is open: the PROPOSED runner does not adopt it as an Ignition position", out["proposal"] is None)
    print("     (for comparison, the CURRENT runner without the added never-adopt line would adopt it and close it at session end:", out["current"] is not None, ")")
    json.dump(dict(pos=None, done="2027-01-27"), open(TMP + "/prefomc_state.json", "w"))
    r = object.__new__(RP.Runner); r.ig = IG(); r.state = {}; r.pos = None
    with contextlib.redirect_stdout(io.StringIO()): r.recover_position()
    print("     NOTE: a position the engine has lost track of (state pos = None while IG still holds it) IS adopted by Ignition at the next start and closed at that session's end:", r.pos is not None)
print(f"=== {MODE}: {sum(RES)} passed, {len(RES) - sum(RES)} FAILED")
