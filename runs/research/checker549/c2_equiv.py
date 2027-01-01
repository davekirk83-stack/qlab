"""Does the amended gex_negative(), given the SqueezeMetrics file as it stands on the morning of T (rows before T), answer the same as the replay's _neg() ("LIVE" mode of replay537)?
Also the T-2 case (file not refreshed since the evening before last) and the real files under the real clock."""
import os, sys, math, types, tempfile, shutil, warnings, datetime as dt
import pandas as pd
warnings.simplefilter("ignore")
ROOT = "/home/claude/qlab"
def load(path):
    src = open(path).read(); i = src.index("_GEX = None\ndef gex_negative"); j = src.index("DIP_BOOKS = ", i); return src[i:j]
NOW = {"t": None}
class FakeTS:
    def __new__(cls, *a, **k): return pd.Timestamp(*a, **k)
    @staticmethod
    def utcnow(): return NOW["t"]
fake = types.ModuleType("pandas")
for n in dir(pd):
    if not n.startswith("__"): setattr(fake, n, getattr(pd, n))
fake.__version__ = pd.__version__; fake.__path__ = pd.__path__; fake.__file__ = pd.__file__; fake.__spec__ = pd.__spec__; fake.Timestamp = FakeTS
def run(code, root, fakeclock=True):
    logs = []; ns = {"__file__": "/nonexistent/src/x.py", "os": os, "math": math, "log": lambda *a: logs.append(" ".join(str(x) for x in a))}
    os.environ["QLAB_ROOT"] = root; real = sys.modules["pandas"]
    if fakeclock: sys.modules["pandas"] = fake
    try: exec(code, ns); return ns["gex_negative"](), logs
    finally: sys.modules["pandas"] = real
raw = open(ROOT + "/runs/gex/squeezemetrics_dix.csv").read().splitlines(); hdr, rows = raw[0], raw[1:]
gx = pd.read_csv(ROOT + "/runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date").gex
def neg(T):
    x = gx[gx.index < T]; return bool(len(x) and (T - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
for lab, f in (("AMENDED", "ig_daily_books_amended.py"), ("PROPOSAL", "proposal/ig_daily_books_patched.py")):
    code = load(f); root = tempfile.mkdtemp(prefix="c549e_"); os.makedirs(root + "/runs/gex"); n = same = 0; diff = []
    # own recorder file present and always saying the opposite would show any leak to the fallback: give it a fresh NEGATIVE reading every day
    days = [d for d in pd.bdate_range("2020-01-01", "2026-12-31")]
    for T in days:
        k = sum(1 for r in rows if r[:10] < str(T.date()))
        open(root + "/runs/gex/squeezemetrics_dix.csv", "w").write("\n".join([hdr] + rows[:k]) + "\n")
        open(root + "/runs/gex/gex_daily.csv", "w").write("date,sym,src,spot,net_gex_bn,regime,gamma_flip,call_wall,put_wall,top_abs_strike\n" + f"{T.date()},_SPX,yahoo,1,-20.0,x,,1,1,1\n")
        for hh in ("08:05", "14:35"):
            NOW["t"] = pd.Timestamp(f"{T.date()} {hh}", tz="UTC"); r, _ = run(code, root); n += 1
            stale = (T - gx[gx.index < T].index[-1]).days > 5
            exp = True if stale else neg(T)   # when SqueezeMetrics is stale the (always-negative) own file must decide
            same += (r == exp); diff.append((T.date(), hh, r, exp)) if r != exp else None
    print(f"{lab}: weekdays 2020-26 x 2 jobs = {n} checks; equal to the replay's _neg() (or to the own recorder when SqueezeMetrics is over 5 days old): {same}; different: {len(diff)} {diff[:5]}")
    shutil.rmtree(root)
# real files, real clock, three versions
for lab, f in (("CURRENT src", ROOT + "/src/ig_daily_books.py"), ("PROPOSAL", "proposal/ig_daily_books_patched.py"), ("AMENDED", "ig_daily_books_amended.py")):
    r, logs = run(load(f), ROOT, fakeclock=False); print(f"real files, real clock ({dt.datetime.utcnow():%d %b %H:%M} UTC) {lab:12s}: gex_negative() = {r}  {logs}")
