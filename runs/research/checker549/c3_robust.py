"""Robustness of gex_negative(): the function text is cut out of each file and run on crafted files under a fixed clock."""
import os, sys, re, math, types, tempfile, shutil, warnings
import pandas as pd
warnings.simplefilter("ignore")
def load(path):
    src = open(path).read(); i = src.index("_GEX = None\ndef gex_negative"); j = src.index("DIP_BOOKS = ", i); return src[i:j]
NOW = {"t": pd.Timestamp("2027-01-04 14:35", tz="UTC")}
class FakeTS:
    def __new__(cls, *a, **k): return pd.Timestamp(*a, **k)
    @staticmethod
    def utcnow(): return NOW["t"]
fake = types.ModuleType("pandas")
for n in dir(pd):
    if not n.startswith("__"):
        try: setattr(fake, n, getattr(pd, n))
        except Exception: pass
fake.__version__ = pd.__version__; fake.__path__ = pd.__path__; fake.__file__ = pd.__file__; fake.__spec__ = pd.__spec__
fake.Timestamp = FakeTS
def run(code, root):
    logs = []; ns = {"__file__": "/nonexistent/src/x.py", "os": os, "math": math, "log": lambda *a: logs.append(" ".join(str(x) for x in a))}
    os.environ["QLAB_ROOT"] = root; real = sys.modules["pandas"]; sys.modules["pandas"] = fake
    try: exec(code, ns); r = ns["gex_negative"](); r2 = ns["gex_negative"]()
    finally: sys.modules["pandas"] = real
    assert r == r2; return r, logs
OWNH = "date,sym,src,spot,net_gex_bn,regime,gamma_flip,call_wall,put_wall,top_abs_strike\n"
def own(sign, date="2027-01-04"): return OWNH + f"{date},_SPX,yahoo,7300,{sign*20.0},x,,7400,7000,7000\n"
SMH = "date,price,dix,gex\n"
def sm(rows): return SMH + "".join(f"{d},7300,0.43,{g}\n" for d, g in rows)
P, N = 2.5e9, -1.1e9
CASES = [  # name, SM file text (None = missing), own file text (None = missing), expected (correct) answer, note
 ("SM fresh negative, own positive", sm([("2026-12-30", P), ("2026-12-31", N)]), own(+1), True, "SM decides"),
 ("SM fresh positive, own negative", sm([("2026-12-30", N), ("2026-12-31", P)]), own(-1), False, "SM decides"),
 ("SM 5 days old (Wed 30 Dec -> Mon 4 Jan), own opposite", sm([("2026-12-30", N)]), own(+1), True, "5 days still counts"),
 ("SM 6 days old, own negative", sm([("2026-12-29", P)]), own(-1), True, "falls to own"),
 ("SM 6 days old, own positive", sm([("2026-12-29", N)]), own(+1), False, "falls to own"),
 ("SM missing, own negative", None, own(-1), True, "falls to own"),
 ("SM empty file (0 bytes), own negative", "", own(-1), True, "falls to own"),
 ("SM header only, own negative", SMH, own(-1), True, "falls to own"),
 ("SM last row blank gex, own negative", SMH + "2026-12-30,7300,0.43,2.5e9\n2026-12-31,7300,0.43,\n", own(-1), True, "falls to own"),
 ("SM last row non-numeric gex, own negative", SMH + "2026-12-31,7300,0.43,n/a\n", own(-1), True, "falls to own"),
 ("SM is an HTML error page, own negative", "<html><body>503</body></html>\n", own(-1), True, "falls to own"),
 ("SM no gex column, own negative", "date,price,dix\n2026-12-31,7300,0.43\n", own(-1), True, "falls to own"),
 ("SM bad date in last row, own negative", SMH + "2026-12-31,7300,0.43,2.5e9\nnot-a-date,7300,0.43,2.5e9\n", own(-1), False, "bad row ignored, 31 Dec SM positive decides"),
 ("SM dates unsorted (latest row first), own positive", sm([("2026-12-31", N), ("2026-12-29", P), ("2026-12-30", P)]), own(+1), True, "latest DATE (31 Dec, negative) decides"),
 ("SM duplicate last date (+ then -), own positive", sm([("2026-12-31", P), ("2026-12-31", N)]), own(+1), True, "last duplicate decides"),
 ("SM future-dated last row negative, real last positive, own positive", sm([("2026-12-31", P), ("2027-02-01", N)]), own(+1), False, "future row ignored"),
 ("SM truncated last line '2026-12-31,73', own negative", SMH + "2026-12-30,7300,0.43,2.5e9\n2026-12-31,73\n", own(-1), True, "blank gex -> own"),
 ("SM fresh, own missing", sm([("2026-12-31", N)]), None, True, "SM decides"),
 ("both missing", None, None, False, "no rule"),
 ("SM stale, own stale", sm([("2026-12-01", N)]), own(-1, "2026-12-01"), False, "no rule"),
 ("SM stale, own only junk (|x|<1)", sm([("2026-12-01", N)]), OWNH + "2027-01-04,_SPX,yahoo,7300,-0.02,x,,1,1,1\n", False, "no rule"),
 ("SM gex exactly 0", sm([("2026-12-31", 0.0)]), own(-1), False, "zero is not negative"),
]
files = {"PROPOSAL": "proposal/ig_daily_books_patched.py", "AMENDED": "ig_daily_books_amended.py", "CURRENT src": "/home/claude/qlab/src/ig_daily_books.py"}
res = {}
for lab, f in files.items():
    code = load(f)
    for name, smt, ownt, exp, note in CASES:
        root = tempfile.mkdtemp(prefix="c549_"); os.makedirs(root + "/runs/gex")
        if smt is not None: open(root + "/runs/gex/squeezemetrics_dix.csv", "w").write(smt)
        if ownt is not None: open(root + "/runs/gex/gex_daily.csv", "w").write(ownt)
        try: r, logs = run(code, root)
        except Exception as e: r, logs = f"RAISED {type(e).__name__}", []
        res[(lab, name)] = (r, logs); shutil.rmtree(root)
print(f"clock {NOW['t']}  (expected = what a correct SqueezeMetrics-first gate with own-recorder fallback should answer)\n")
print(f"{'case':72s} {'expect':7s} {'PROPOSAL':9s} {'AMENDED':8s} {'CURRENT':8s}")
bad = {k: 0 for k in files}
for name, smt, ownt, exp, note in CASES:
    row = [res[(lab, name)][0] for lab in files]
    for lab, r in zip(files, row): bad[lab] += (r != exp)
    print(f"{name:72s} {str(exp):7s} {str(row[0]) + ('' if row[0] == exp else ' X'):9s} {str(row[1]) + ('' if row[1] == exp else ' X'):8s} {str(row[2]):8s}  {note}")
print("\nwrong answers against 'expect':", {k: v for k, v in bad.items() if k != "CURRENT src"}, "(CURRENT src is own-first by design, shown for reference)")
print("\nlog lines from the AMENDED version:")
for name, *_ in CASES: print("  ", name[:50].ljust(50), "|", "; ".join(res[("AMENDED", name)][1])[:170])
print("\nlog lines from the PROPOSAL version where it answered wrongly:")
for name, smt, ownt, exp, note in CASES:
    r, logs = res[("PROPOSAL", name)]
    if r != exp: print("  ", name[:60].ljust(60), "|", "; ".join(logs)[:200])
