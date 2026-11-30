"""Doc 296: new book - noise momentum (the live rule, unchanged: 5-min, TWAP, band+VWAP stop, 100% notional, 3% brake) run during New York
cash hours on all 19 IG markets with Dukascopy 1-min data (2020 - Nov 2026). Intraday momentum is documented across asset classes
(Gao et al. 2018; Zarattini et al. 2024). Markets are chosen on TRAIN 2020-2023 only (monthly t > 0.5); the book (equal weight) is
judged on 2020-2026 by the pass marks, variant count = 19 (the market selection)."""
import sys, os, glob, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies"), os.path.join(os.path.dirname(here), "research")]
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; import gates, register, retest_intraday as RI, overnight_xasset as OX
def load(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, index_col=0) for f in fs]); x.index = pd.to_datetime(x.index, format="ISO8601", utc=True)
    x = x[~x.index.duplicated(keep="last")].sort_index()[["open", "high", "low", "close"]].assign(vol=1.0); return x
rows = []; daily = {}
for instr, spec in OX.M.items():
    lab, spr = spec[0], spec[4]
    try: x = load(instr)
    except Exception as e: print("skip", instr, e); continue
    P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    R = Engine(x5, Instrument(instr, "XNYS", spread_bp=spr), NoiseMomo(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run()
    r = RI.daily_ret(R); daily[lab] = r; tr = r[r.index < "2024-01-01"]; ttr = RI.mt(tr); g = gates.evaluate(r, len(R["trades"]), 1)
    rows.append(dict(market=lab, spread=spr, train_t=round(ttr, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"],
                     windows_pos=g["windows_pos"], t_month=g["t_month"], trades=len(R["trades"]), alone="PASS" if g["passed"] else "FAIL"))
    print(rows[-1], flush=True)
    register.log(idea="noise momentum all markets", variant="live rule", market=lab, data="Dukascopy 1m->5m NY hours", period="2020-2026", costs=f"IG {spr}bp", trades=len(R["trades"]), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["alone"], doc="296", script="src/engine/nm_all_markets.py")
O = pd.DataFrame(rows); D = pd.DataFrame(daily).fillna(0); D.to_csv("runs/research/nm_all_markets_daily.csv")
pick = O[O.train_t > 0.5].market.tolist(); print("chosen on train:", pick)
for name, cols in (("NM book (train-chosen)", pick), ("NM book (train-chosen, ex US Tech 100)", [m for m in pick if m != "US Tech 100"])):
    if not cols: continue
    b = D[cols].mean(axis=1); g = gates.evaluate(b, int(O[O.market.isin(cols)].trades.sum()), 19); eq = (1 + b).cumprod()
    print(f"{name} ({len(cols)}): {g['annual']:+.1%}/yr Sharpe {g['sharpe']:.2f} in {g['sharpe_in']:.2f} out {g['sharpe_out']:.2f} windows {g['windows_pos']:.0%} t {g['t_month']:.2f}/{g['t_needed']:.2f} DD {(eq/eq.cummax()-1).min():.1%} -> {'PASS' if g['passed'] else 'FAIL'}")
    print("   by year %:", (b.groupby(b.index.year).sum() * 100).round(1).to_dict())
    register.log(idea=name, variant=f"{len(cols)} markets equal weight", market="portfolio", period="2020-2026", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", doc="296", script="src/engine/nm_all_markets.py")
pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/nm_all_markets.csv", index=False)
