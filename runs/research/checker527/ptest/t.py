import sys, os, types, importlib
sys.dont_write_bytecode = True
live = sys.argv[1] == "live"; mod = sys.argv[2]
sys.modules["ig_mode"] = types.SimpleNamespace(OUT="/tmp/ck527x", LIVE=live)
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(1, os.path.join(here, "..", "..", "..", "..", "src"))
N = importlib.import_module(mod)
class Beq:
    pot = None
    def __init__(s, eq): s._eq = eq
    @property
    def eq(s): return s._eq
    def cap(s, size, px, on, mn, floor=0.25): return size
class Eng: mkt = {"NQ": dict(min=0.01, epic="E", expiry="DFB")}
out = []
for eq in (300, 374, 375, 395, 401.7, 433.512, 560, 562, 800, 1000):
    e = N.NoiseEngine.__new__(N.NoiseEngine); e.eng = Eng(); e.name = "NQ"; e.beq = Beq(eq); e.notional_fn = None; e.dry = True; e.st = {}; e.save = lambda: None
    N.log = lambda *a: None
    try: e.open(1, dict(close=28100.0), "2026-12-30"); out.append(f"{eq}:{e.st['pos']['sz']}")
    except Exception as ex: out.append(f"{eq}:ERR {type(ex).__name__}")
print(f"{mod:16s} LIVE={live!s:5s} cfg={os.path.basename(os.environ.get('LIVE_POT_CFG','(repo)')):14s} NOISE_X={os.environ.get('NOISE_X','-'):4s} ->", "  ".join(out))
