import sys, os, types, importlib, shutil
sys.dont_write_bytecode = True; here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "out", "ll"); os.makedirs(OUT, exist_ok=True)
sys.modules["ig_mode"] = types.SimpleNamespace(OUT=OUT, LIVE=True, MIN_ONLY=False, FLOOR=0.85); sys.path.insert(0, here); sys.path.insert(1, os.path.abspath(os.path.join(here, "..", "..", "..", "..", "src")))
import json
for mod in ("orig_engine", "amended_engine"):
    E = importlib.import_module(mod); e = E.ScoreEngine.__new__(E.ScoreEngine); e.loss_limit = 15.0
    e.beq = types.SimpleNamespace(s=json.load(open(os.path.join(here, "..", "..", "..", "ig_live", "book_eq.json"))))
    if os.path.exists(E.TRADES): os.remove(E.TRADES)
    a = e.live_lost(); shutil.copy(os.path.join(here, "..", "..", "..", "ig_live", "score_trades.csv"), E.TRADES); b = e.live_lost()
    open(E.TRADES, "a").write("2026-12-30T15:00:00+00:00,2026-12-30T15:10:00+00:00,1,27900.0,27905.0,+5.0,1.30,70,nan,0.01,nan,nan,IG stop/target\n"); c = e.live_lost()
    full = dict(e.beq.s); full["log"] = (full["log"] + [["t", "coil", -0.5, 0]] * 480)[-500:]; e.beq = types.SimpleNamespace(s=full); os.remove(E.TRADES); d = e.live_lost(); shutil.copy(os.path.join(here, "..", "..", "..", "ig_live", "score_trades.csv"), E.TRADES); f = e.live_lost()
    print(f"{mod}: real book log only {a:+.2f} | with real score_trades.csv {b:+.2f} | plus a NaN-exit row {c:+.2f} | after 480 more entries by other books (log keeps 500): log only {d:+.2f}, with csv {f:+.2f}")
    os.remove(E.TRADES)
shutil.rmtree(OUT, ignore_errors=True)
