"""Patch tests on COPIES (orig / proposal-patched / amended). Stub ig_mode (no live mode, no IG): OUT = ptest/out; fake IG client; real ig_book.BookEquity and live_limits with LIVE_POT_CFG = a config copy."""
import sys, os, types, importlib, json, shutil
sys.dont_write_bytecode = True
live = sys.argv[1] == "live"; mod = sys.argv[2]; scen = sys.argv[3]; arg = sys.argv[4:]
here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "out", f"{mod}_{'L' if live else 'D'}_{os.getpid()}"); os.makedirs(OUT, exist_ok=True)
sys.modules["ig_mode"] = types.SimpleNamespace(OUT=OUT, LIVE=live, MIN_ONLY=False, FLOOR=0.85)
sys.path.insert(0, here); sys.path.insert(1, os.path.abspath(os.path.join(here, "..", "..", "..", "..", "src")))
import pandas as pd, numpy as np
E = importlib.import_module(mod); msgs = []; E.log = lambda *a: msgs.append(" ".join(str(x) for x in a))
import ig_book
class Pot:
    def __init__(s, p): s.pot = p; s.s = {"acc": 1}
class IG:
    def __init__(s): s.pos = []; s.calls = []; s.mode = "ok"; s.n = 0
    def fetch_open_positions(s): return {"positions": list(s.pos)}
    def create_open_position(s, **k):
        s.calls.append(("open", k)); s.n += 1; lvl = 27905.0
        s.pos.append({"position": {"dealId": f"D{s.n}", "direction": k["direction"], "size": k["size"], "level": lvl}, "market": {"epic": k["epic"]}})
        if s.mode == "raise": raise TimeoutError("timeout")
        return {"dealStatus": "ACCEPTED", "level": lvl, "dealId": f"D{s.n}"}
    def update_open_position(s, **k): s.calls.append(("update", k)); return {"dealStatus": "ACCEPTED"}
    def close_open_position(s, **k): s.calls.append(("close", k)); s.pos = [x for x in s.pos if x["position"]["dealId"] != k["deal_id"]]; return {"dealStatus": "ACCEPTED", "level": 27950.0}
class Eng:
    def __init__(s, mn): s.mkt = {"NQ": dict(min=mn, epic="E", expiry="DFB")}; s.disabled = set(); s.epic2name = {"E": "NQ"}; s.lots = None
    def exit_levels(s, name, lots): s.lots = lots; return {lots[0]["deal_id"]: 27860.0}
def make(mn=0.01, notional=441.0, pot=401.7, result=5.69, atr=30.0, loss_limit=15.0):
    e = E.ScoreEngine.__new__(E.ScoreEngine); ig = IG(); e.ig = ig; e.ccy = "GBP"; e.dry = False; e.eng = Eng(mn); e.name = "NQ"; e.loss_limit = loss_limit if live else 0.0
    json.dump({"start": "2026-11-05", "eq": 433.512, "hi": 500.0, "day": None, "day_open": 433.512, "log": [["t", "score", result, 0], ["t", "coil", -2.57, 0]]}, open(os.path.join(OUT, "book_eq.json"), "w"))
    if os.path.exists(E.TRADES): os.remove(E.TRADES)
    b = ig_book.BookEquity(); b.pot = Pot(pot) if live else None; e.beq = b; e.notional_fn = lambda: notional; e.st = {"pos": None}
    idx = pd.date_range("2026-12-30 14:30", periods=3, freq="5min", tz="UTC"); e.buf = pd.DataFrame(dict(open=27890.0, high=27910.0, low=27880.0, close=27900.0, vol=1000.0, delta=100.0, spread=1.3), index=idx)
    r = types.SimpleNamespace(atr=atr, trigger=70.0, setup=50.0, side=1); return e, ig, r, idx
def size_of(**kw):
    e, ig, r, idx = make(**kw); msgs.clear()
    try: e.open(1, r, idx[-1])
    except Exception as ex: return f"ERR {type(ex).__name__}: {ex}"
    o = [c for c in ig.calls if c[0] == "open"]
    return (o[0][1]["size"] if o else 0.0), (o[0][1]["stop_level"] if o else None), (o[0][1]["limit_level"] if o else None), (e.st["pos"] or {}).get("sz"), (msgs[-1][:60] if msgs else "")
tag = f"{mod:15s} LIVE={live!s:5s} cfg={os.path.basename(os.environ.get('LIVE_POT_CFG', '(repo)')):16s}"
if scen == "size": print(tag, "->", size_of())
elif scen == "mins": print(tag, "min stake ->", {mn: size_of(mn=mn)[0] if not isinstance(size_of(mn=mn), str) else size_of(mn=mn) for mn in (0.01, 0.02, 0.04, 0.1, 0.25, 0.5, 1.0, 0.005, 0.015, 0.025)})
elif scen == "cap": print(tag, "open notional elsewhere ->", {n: size_of(notional=n)[0] for n in (441, 1300, 1450, 1500, 1590, 1600, 1720, 1869, 1870, 1900, 2100)})
elif scen == "floor": print(tag, "closed result ->", {res: size_of(result=res)[0] for res in (5.69, 8.0, 7.99, 2.0, 0.0, -0.01, -5.0, -14.9)})
elif scen == "risk": print(tag, "atr (stop = max(45, 1.5 atr)) ->", {a: size_of(atr=a)[0] for a in (30, 100, 178, 260, 267, 268, 300, 600)}, "| pot 300:", {a: size_of(atr=a, pot=300.0)[0] for a in (100, 199, 201)})
elif scen == "nolimit": print(tag, "no loss limit configured ->", size_of(loss_limit=0.0)[0])
elif scen == "life":
    e, ig, r, idx = make(); e.open(1, r, idx[-1]); p = dict(e.st["pos"]); o = ig.calls[0][1]
    # one bar later: +30 -> breakeven/trail update
    t2 = idx[-1] + pd.Timedelta(minutes=5); e.buf.loc[t2] = dict(open=27905.0, high=27945.0, low=27903.0, close=27940.0, vol=1000.0, delta=50.0, spread=1.3); e.manage(t2); up = [c for c in ig.calls if c[0] == "update"]
    ig.pos = []                                   # IG stop closed it
    t3 = t2 + pd.Timedelta(minutes=5); e.buf.loc[t3] = dict(open=27940.0, high=27941.0, low=27850.0, close=27860.0, vol=1000.0, delta=-50.0, spread=1.3); e.manage(t3)
    row = open(E.TRADES).read().strip().split("\n")[-1]; lg = e.beq.s["log"][-1]
    print(tag, f"\n   open size {o['size']} stop {o['stop_level']} limit {o['limit_level']} | state sz {p['sz']} | stop update {up[0][1]['stop_level'] if up else None} | exit_levels asked with sz {e.eng.lots[0]['sz']} | trade row: {row} | book log: {lg[1]} {lg[2]} | live_lost now {e.live_lost():+.2f}")
    e2, ig2, r2, idx2 = make(); e2.open(1, r2, idx2[-1]); e2.close("cap (3h)"); c = [x for x in ig2.calls if x[0] == "close"][0][1]; print("   market close (3h cap): size sent", c["size"], "| trade row:", open(E.TRADES).read().strip().split("\n")[-1])
    e3, ig3, r3, idx3 = make(); ig3.mode = "raise"; msgs.clear(); E.__dict__.setdefault("_t", None)
    import time; _s = time.sleep; time.sleep = lambda x: None; e3.open(1, r3, idx3[-1]); time.sleep = _s
    print("   order call times out but IG filled it:", (e3.st["pos"] or {}).get("deal_id"), "sz", (e3.st["pos"] or {}).get("sz"), "|", [m for m in msgs if "adopt" in m or "UNCONF" in m][:1])
shutil.rmtree(OUT, ignore_errors=True)
