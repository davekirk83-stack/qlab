import os, sys, types
sys.path.insert(0, "src"); os.environ.update(IG_MODE="live", IG_LIVE_CONFIRMED="CAP021-AMENDED-2026-11-09-IG-WIDER-500", IG_OUT=sys.argv[1], QLAB_ROOT=os.getcwd())
import numpy as np, pandas as pd, ig_mode
assert ig_mode.LIVE and ig_mode.OUT == sys.argv[1]
import ig_coil_engine as C, ig_score_engine as S, live_limits as L
print("intraday engines:", L.engines("intraday"), "| limits:", {k: v for k, v in L.C["book_loss_limits_gbp"].items() if k != "_note"})
class Eng:
    mkt = {"NQ": {"epic": "E.NQ", "expiry": "DFB", "min": 0.01}}; disabled = set(); epic2name = {"E.NQ": "NQ"}; bars5 = {}
    def exit_levels(self, name, lots): return {}
class Beq:
    def __init__(self, log=()): self.s = {"log": list(log)}; self.eq = 391.0
    def day_ok(self): return True
    def cap(self, size, px, on, mn): return size
    def add(self, g, src): self.s["log"].append(["t", src, g, 0])
class IG:
    def __init__(self, mode): self.mode = mode; self.pos = []; self.calls = []
    def fetch_open_positions(self): return {"positions": list(self.pos)}
    def create_open_position(self, **k):
        self.calls.append(("open", k["direction"], k["size"], k["stop_level"], k["limit_level"]))
        if self.mode == "reject": return {"dealStatus": "REJECTED", "reason": "X"}
        self.pos.append({"position": {"dealId": "D1", "direction": k["direction"], "size": k["size"], "level": 26000.5}, "market": {"epic": k["epic"]}})
        if self.mode == "timeout": raise TimeoutError("read timed out")
        return {"dealStatus": "ACCEPTED", "level": 26000.5, "dealId": "D1"}
    def close_open_position(self, **k):
        self.calls.append(("close", k["deal_id"]))
        if self.mode == "closefail": return {"dealStatus": "REJECTED", "reason": "MARKET_CLOSED"}
        self.pos = []; return {"dealStatus": "ACCEPTED", "level": 26010.0}
    def update_open_position(self, **k): return {"dealStatus": "ACCEPTED"}
c = C.CoilEngine(IG("ok"), "GBP", True, Eng(), Beq([["t", "coil", -26.0, 0]]), lambda: 0.0, "NQ"); print("coil live: limit", c.loss_limit, "lost", c.live_lost(), "-> blocked", c.live_lost() <= -c.loss_limit < 0)
c2 = C.CoilEngine(IG("ok"), "GBP", True, Eng(), Beq([["t", "coil", -3.0, 0], ["t", "noise", -40, 0]]), lambda: 0.0, "NQ"); print("coil -3:", c2.live_lost(), "blocked", c2.live_lost() <= -c2.loss_limit < 0)
S.load_logged = lambda *a, **k: pd.DataFrame(columns=S.COLS)
r = types.SimpleNamespace(atr=30.0, trigger=70.0, setup=50.0, side=1)
for mode in ("ok", "timeout", "reject", "closefail"):
    ig = IG(mode); e = S.ScoreEngine(ig, "GBP", False, Eng(), Beq(), lambda: 0.0, "NQ")
    ts = pd.Timestamp("2026-12-15 15:00", tz="UTC"); e.buf = pd.DataFrame([dict(open=26000, high=26005, low=25995, close=26000.0, vol=100, delta=10, spread=1.2)], index=[ts])
    e.st["pos"] = None; e.open(1, r, ts); p = e.st.get("pos"); out = f"{mode}: after open pos={p and (p['deal_id'], p['px'], round(p['stop'],1))}"
    if p: e.close("test"); out += f" | after close pos={'kept' if e.st.get('pos') else 'none'} log={[x[1:3] for x in e.beq.s['log']]}"
    print(out)
