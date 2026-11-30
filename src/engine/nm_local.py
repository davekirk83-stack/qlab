"""Doc 298: noise momentum (live rule, unchanged: band 1.0, band+TWAP stop, 100% notional, 3% brake) in each index's own cash session.
Dukascopy 1-min 2020-2026, IG spreads. Train 2020-2023 picks the markets (monthly t > 0.5); book judged 2020-2026, variants = 8."""
import sys, os, glob, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies"), os.path.join(os.path.dirname(here), "research")]
from core import Engine, Instrument; from noise_local import precompute_local, NoiseLocal; import gates, register, retest_intraday as RI, overnight_xasset as OX
MK = {"DEUIDXEUR": "XETR", "GBRIDXGBP": "XLON", "FRAIDXEUR": "XPAR", "AUSIDXAUD": "XASX", "USATECHIDXUSD": "XNYS", "USA500IDXUSD": "XNYS", "USA30IDXUSD": "XNYS", "USSC2000IDXUSD": "XNYS"}
def load(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, index_col=0) for f in fs]); x.index = pd.to_datetime(x.index, format="ISO8601", utc=True)
    return x[~x.index.duplicated(keep="last")].sort_index()[["open", "high", "low", "close"]].assign(vol=1.0)
rows = []; daily = {}
for instr, cal in MK.items():
    lab, spr = OX.M[instr][0], OX.M[instr][4]; x = load(instr); P = precompute_local(x, cal)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    R = Engine(x5, Instrument(instr, cal, spread_bp=spr), NoiseLocal(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run()
    r = RI.daily_ret(R); daily[lab] = r; ttr = RI.mt(r[r.index < "2024-01-01"]); g = gates.evaluate(r, len(R["trades"]), 1)
    rows.append(dict(market=lab, session=cal, train_t=round(ttr, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], trades=len(R["trades"]), alone="PASS" if g["passed"] else "FAIL"))
    print(rows[-1], flush=True)
    register.log(idea="noise momentum own session", variant="live rule", market=lab, data=f"Dukascopy 1m->5m {cal} session", period="2020-2026", costs=f"IG {spr}bp", trades=len(R["trades"]), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["alone"], doc="298", script="src/engine/nm_local.py")
O = pd.DataFrame(rows); D = pd.DataFrame(daily).fillna(0); D.to_csv("runs/research/nm_local_daily.csv"); O.to_csv("runs/research/nm_local.csv", index=False)
pick = O[O.train_t > 0.5].market.tolist(); print("chosen on train:", pick)
for name, cols in (("own-session book", pick), ("own-session book ex US Tech 100", [m for m in pick if m != "US Tech 100"])):
    if not cols: continue
    b = D[cols].mean(axis=1); g = gates.evaluate(b, int(O[O.market.isin(cols)].trades.sum()), 8); eq = (1 + b).cumprod()
    print(f"{name} {cols}: {g['annual']:+.1%}/yr Sharpe {g['sharpe']:.2f} in {g['sharpe_in']:.2f} out {g['sharpe_out']:.2f} windows {g['windows_pos']:.0%} t {g['t_month']:.2f}/{g['t_needed']:.2f} DD {(eq/eq.cummax()-1).min():.1%} -> {'PASS' if g['passed'] else 'FAIL'}")
    print("   by year %:", (b.groupby(b.index.year).sum() * 100).round(1).to_dict())
    register.log(idea=f"noise momentum {name}", variant=f"{len(cols)} markets", market="portfolio", period="2020-2026", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="298", script="src/engine/nm_local.py")
pd.set_option("display.width", 250); print(O.to_string(index=False)); print(D.corr().round(2).to_string())
