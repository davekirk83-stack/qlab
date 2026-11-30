"""Doc 296: NOISE FADE - the mirror of noise momentum. Same decision times and band as the live rule, but the trade is the opposite of what
momentum would hold (momentum long -> fade short, and vice versa), entering and exiting at the same moments. Markets: those where noise
momentum lost on TRAIN 2020-2023 (monthly t < -1) - chosen before looking at 2024-26. Book equal weight, pass marks with 19 variants."""
import sys, os, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies"), os.path.join(os.path.dirname(here), "research")]
from core import Engine, Instrument, Order; from noise_momo import NoiseMomo, precompute; import gates, register, retest_intraday as RI, overnight_xasset as OX, glob
def load(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, index_col=0) for f in fs]); x.index = pd.to_datetime(x.index, format="ISO8601", utc=True)
    return x[~x.index.duplicated(keep="last")].sort_index()[["open", "high", "low", "close"]].assign(vol=1.0)
class NoiseFade(NoiseMomo):
    """Runs the momentum logic on a virtual position and holds the opposite real position."""
    def on_session_start(self, c): super().on_session_start(c); self.vside = 0
    def on_bar(self, c):
        o, h, l, cl = c.bar(); tny = c.t.tz_convert("America/New_York"); m = tny.hour * 60 + tny.minute - 570 + c.e.bm - 1
        if self.o is None: self.o = o
        self.pv += (h + l + cl) / 3; self.v += 1
        if not self.ok or m < 29 or (m + 1) % 30 != 0 or m >= 389 or c.last_bar_of_session: return
        s = self.sig[m]; ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s); vwap = self.pv / self.v
        cur = self.vside; sig = 1 if cl > ub else -1 if cl < lb else 0; stopped = 0
        if cur > 0 and cl < max(ub, vwap): stopped, cur = 1, 0
        elif cur < 0 and cl > min(lb, vwap): stopped, cur = -1, 0
        if sig != 0 and sig != cur and sig != stopped: cur = sig
        if cur != self.vside:
            self.vside = cur; p = c.position
            if p is not None: c.flatten("fade exit")
            if cur != 0: c.cancel_all(); c.place(Order(-cur, "market", size=c.equity / self.o, tag="FADE"))
O = pd.read_csv("runs/research/nm_all_markets.csv"); pick = O[O.train_t < -1].market.tolist(); print("fade markets chosen on train:", pick, flush=True)
lab2 = {v[0]: k for k, v in OX.M.items()}; rows = []; daily = {}
for lab in pick:
    instr = lab2[lab]; spr = OX.M[instr][4]; x = load(instr); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    R = Engine(x5, Instrument(instr, "XNYS", spread_bp=spr), NoiseFade(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run()
    r = RI.daily_ret(R); daily[lab] = r; g = gates.evaluate(r, len(R["trades"]), 1)
    rows.append(dict(market=lab, annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], trades=len(R["trades"])))
    print(rows[-1], flush=True)
    register.log(idea="noise fade", variant="mirror of live NM rule", market=lab, data="Dukascopy 1m->5m NY hours", period="2020-2026", costs=f"IG {spr}bp", trades=len(R["trades"]), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="296", script="src/engine/nm_fade.py")
D = pd.DataFrame(daily).fillna(0); D.to_csv("runs/research/nm_fade_daily.csv"); b = D.mean(axis=1); n = sum(r["trades"] for r in rows)
g = gates.evaluate(b, n, 19); eq = (1 + b).cumprod()
print(f"FADE BOOK ({len(pick)}): {g['annual']:+.1%}/yr Sharpe {g['sharpe']:.2f} in {g['sharpe_in']:.2f} out {g['sharpe_out']:.2f} windows {g['windows_pos']:.0%} t {g['t_month']:.2f}/{g['t_needed']:.2f} DD {(eq/eq.cummax()-1).min():.1%} -> {'PASS' if g['passed'] else 'FAIL'}")
print("   by year %:", (b.groupby(b.index.year).sum() * 100).round(1).to_dict())
register.log(idea="noise fade book", variant=f"{len(pick)} markets equal weight", market="portfolio", period="2020-2026", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="296", script="src/engine/nm_fade.py")
pd.DataFrame(rows).to_csv("runs/research/nm_fade.csv", index=False); print(D.corr().round(2).to_string())
