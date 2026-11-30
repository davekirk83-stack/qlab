"""Doc 298: improve noise momentum on Germany 40 (own Xetra session). Grid on TRAIN 2020-2023: band vm {1.0,1.25,1.5} x stop {vwap, band}
(6 variants); best by train monthly t -> 2020-2026 pass marks (variants 6 x 8 markets screened = 48)."""
import sys, os, itertools, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies"), os.path.join(os.path.dirname(here), "research")]
from core import Engine, Instrument; from noise_local import precompute_local, NoiseLocal; import gates, register, retest_intraday as RI
import importlib.util; spec = importlib.util.spec_from_file_location("nl", os.path.join(here, "nm_local.py"))
src = open(os.path.join(here, "nm_local.py")).read().split("rows = []")[0]; ns = {"__file__": os.path.join(here, "nm_local.py")}; exec(src, ns); load = ns["load"]
x = load("DEUIDXEUR"); P = precompute_local(x, "XETR"); inst = Instrument("DEUIDXEUR", "XETR", spread_bp=0.7)
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
res = []
for vm, st in itertools.product((1.0, 1.25, 1.5), ("vwap", "band")):
    R = Engine(x5[x5.index < "2024-01-01"], inst, NoiseLocal(P, vm=vm, stop=st, sizing="base", brake=True), 100000, 4.0).run(); r = RI.daily_ret(R)
    res.append((RI.mt(r), vm, st)); print("train", vm, st, round(res[-1][0], 2), len(R["trades"]), flush=True)
    register.log(idea="noise momentum Germany 40", variant=f"vm={vm} stop={st}", market="Germany 40", period="train 2020-2023", t_month=round(res[-1][0], 2), verdict="TRAIN", doc="298", script="src/engine/nm_dax.py")
res.sort(reverse=True); t, vm, st = res[0]
R = Engine(x5, inst, NoiseLocal(P, vm=vm, stop=st, sizing="base", brake=True), 100000, 4.0).run(); r = RI.daily_ret(R); g = gates.evaluate(r, len(R["trades"]), 48); eq = (1 + r).cumprod()
print(f"BEST vm={vm} stop={st}: {g['annual']:+.1%}/yr Sharpe {g['sharpe']:.2f} in {g['sharpe_in']:.2f} out {g['sharpe_out']:.2f} windows {g['windows_pos']:.0%} t {g['t_month']:.2f}/{g['t_needed']:.2f} DD {(eq/eq.cummax()-1).min():.1%} trades {len(R['trades'])} -> {'PASS' if g['passed'] else 'FAIL'}")
print("   by year %:", (r.groupby(r.index.year).sum() * 100).round(1).to_dict())
r.to_frame("NM Germany 40").to_csv("runs/research/nm_dax_daily.csv")
register.log(idea="noise momentum Germany 40", variant=f"best: vm={vm} stop={st}", market="Germany 40", period="2020-2026", trades=len(R["trades"]), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="298", script="src/engine/nm_dax.py")
