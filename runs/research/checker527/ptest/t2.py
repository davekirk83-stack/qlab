import sys, os, types, importlib
sys.dont_write_bytecode = True
live = sys.argv[1] == "live"; mod = sys.argv[2]; gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
sys.modules["ig_mode"] = types.SimpleNamespace(OUT="/tmp/ck527x", LIVE=live)
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(1, os.path.join(here, "..", "..", "..", "..", "src"))
N = importlib.import_module(mod); msgs = []
N.log = lambda *a: msgs.append(" ".join(str(x) for x in a))
class Pot:
    def __init__(s, p): s.pot = p; s.s = {"acc": 1}
class Beq:
    def __init__(s, eq, pot): s._eq = eq; s.pot = Pot(pot) if pot else None
    @property
    def eq(s): return s._eq
    def cap(s, size, px, on, mn, floor=0.25): return size
class Eng: mkt = {"NQ": dict(min=0.01, epic="E", expiry="DFB")}
out = []
for eq in (300, 374, 375, 395, 433.512, 560, 562, 800, 1000):
    e = N.NoiseEngine.__new__(N.NoiseEngine); e.eng = Eng(); e.name = "NQ"; e.beq = Beq(eq, eq - gap if live else None); e.notional_fn = None; e.dry = True; e.st = {}; e.save = lambda: None; msgs.clear()
    try:
        e.open(1, dict(close=28100.0), "2026-12-30"); sz = e.st['pos']['sz']; stop = float(msgs[-1].split("disaster stop ")[1].rstrip(")")); out.append(f"{eq:g}:{sz} stop {28100 - stop:.0f}pt=GBP{(28100 - stop) * sz:.2f}({(28100 - stop) * sz / (eq - gap):.2%})")
    except Exception as ex: out.append(f"{eq}:ERR {type(ex).__name__} {ex}")
print(f"{mod:15s} LIVE={live!s:5s} cfg={os.path.basename(os.environ.get('LIVE_POT_CFG','(repo)')):13s} NOISE_X={os.environ.get('NOISE_X','-'):3s} eq-pot gap {gap:g} ->\n    ", " | ".join(out))
