"""Doc 293 batch B: daily ideas on the 19 IG markets (Dukascopy 1-min -> daily bars), engine in daily-bar mode, IG spread + funding.
Per strategy x market: grid (filt x side x exits) on TRAIN 2020-2023; best by monthly t (> 0) -> full 2020 - Nov 2026, pass marks.
Plus a diversified BOOK per strategy (equal-weight daily returns of its best variant on every market where it was positive on train),
because trend following is meant to be judged as a portfolio."""
import sys, os, glob, math, itertools, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
sys.path.insert(0, os.path.join(os.path.dirname(here), "research"))
from core import Engine, Instrument; import daily_set as DS, gates, register, overnight_xasset as OX
def daily_bars(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); x = x[~x.index.duplicated(keep="last")].sort_index()
    lab, tz, cl, op, spr, fund = OX.M[instr]
    if "IDX" in instr: S = OX.sessions(x, tz, cl, op)
    else:
        y = x.copy(); y.index = pd.to_datetime(y.index).tz_localize("UTC").tz_convert("America/New_York")
        S = y.groupby(y.index.normalize()).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
        S = S[(S.n >= 600) & (S.index.dayofweek < 5 if instr != "BTCUSD" else True)]; S.index = S.index.tz_localize(None)
    D = S.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})[["open", "high", "low", "close"]]
    return lab, D, spr, fund
# 2016-26 daily proxies (Alpaca SIP 1Day) for the IG markets: ETF -> (IG market label, IG spread bp, funding bp/night)
ETF = {"SPY": ("US500", 0.7, 1.9), "QQQ": ("US Tech 100", 0.5, 1.9), "DIA": ("Wall St", 0.6, 1.9), "IWM": ("Russell 2000", 1.3, 1.9),
       "EWG": ("Germany 40", 0.7, 1.9), "EWU": ("FTSE 100", 1.2, 1.9), "EWQ": ("France 40", 1.3, 1.9), "EWJ": ("Japan 225", 1.8, 1.9),
       "EWA": ("Australia 200", 1.3, 1.9), "EWH": ("Hong Kong HS50", 3.2, 1.9), "GLD": ("Gold", 1.1, 1.9), "SLV": ("Silver", 6.5, 1.9),
       "USO": ("US crude", 4.0, 1.9), "BNO": ("Brent", 4.0, 1.9), "FXE": ("EUR/USD", 0.6, 1.0), "FXB": ("GBP/USD", 0.7, 1.0),
       "FXY": ("USD/JPY (inverse)", 0.5, 1.0), "FXA": ("AUD/USD", 0.9, 1.0), "TLT": ("US T-bond", 2.0, 1.0), "IEF": ("US 10-yr note", 2.0, 1.0)}
def alpaca_daily(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1day.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    return x[["open", "high", "low", "close"]]
def run(D, inst, cls, **kw):
    X = DS.ctx(D); R = Engine(D, inst, cls(X, **kw), 100000, 5.0, flatten_eod=False).run()
    d = R["curve"]; d.index = d.index.tz_localize(None); return d.pct_change().dropna(), len(R["trades"])
def mt(r):
    mo = r.groupby(r.index.to_period("M")).sum(); return mo.mean() / mo.std() * math.sqrt(len(mo)) if mo.std() > 0 else 0.0
if __name__ == "__main__":
    names = [n for n in (sys.argv[1:] or list(DS.DSTRATS))]; rows = []; books = {n: {} for n in names}
    SRC = os.environ.get("SOURCE", "dukas"); CUT = "2024-01-01" if SRC == "dukas" else "2023-01-01"
    for instr in (OX.M if SRC == "dukas" else ETF):
        try: lab, D, spr, fund = daily_bars(instr) if SRC == "dukas" else ((ETF[instr][0], alpaca_daily(instr)) + ETF[instr][1:])
        except Exception as ex: print("skip", instr, ex); continue
        inst = Instrument(instr, "24/7", spread_bp=spr, funding_bp_night=fund); tr = D[D.index < CUT]
        for name in names:
            cls = DS.DSTRATS[name]; grid = list(itertools.product(("none", "trend", "calm"), ("both", "long"), cls.exits)); res = []
            for f, sd, ex in grid:
                r, n = run(tr, inst, cls, filt=f, side=sd, exit=ex); t = mt(r); res.append((t, f, sd, ex, n))
                register.log(idea=f"daily {name}", variant=f"filt={f} side={sd} exit={ex}", market=lab, data=("Dukascopy 1m->daily" if SRC == "dukas" else "Alpaca 1Day ETF proxy"), period=f"train to {CUT}",
                             costs=f"IG {spr}bp + {fund}bp/night", trades=n, t_month=round(t, 2), verdict="TRAIN", doc="293", script="src/engine/retest_daily.py")
            res.sort(reverse=True); t, f, sd, ex, n = res[0]
            if t <= 0:
                rows.append(dict(strategy=name, market=lab, best="-", train_t=round(t, 2), verdict="FAIL (nothing positive on train)")); print(rows[-1], flush=True)
                register.log(idea=f"daily {name}", variant="best of grid", market=lab, verdict="FAIL", reason="no variant positive on train", doc="293"); continue
            r, n = run(D, inst, cls, filt=f, side=sd, exit=ex); g = gates.evaluate(r, n, len(grid) * 2); books[name][lab] = r
            rows.append(dict(strategy=name, market=lab, best=f"{f}/{sd}/{ex}", train_t=round(t, 2), verdict="PASS" if g["passed"] else "FAIL",
                             **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "trades")},
                             failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
            print(rows[-1], flush=True)
            register.log(idea=f"daily {name}", variant=f"best: filt={f} side={sd} exit={ex}", market=lab, data=("Dukascopy 1m->daily" if SRC == "dukas" else "Alpaca 1Day ETF proxy"), period="full", costs=f"IG {spr}bp + {fund}bp/night",
                         trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL", reason=rows[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_daily.py")
    for name, bk in books.items():
        if len(bk) < 3: continue
        B = pd.concat(bk, axis=1).fillna(0).mean(axis=1); n_tr = 100 * len(bk)
        g = gates.evaluate(B, n_tr, 36)
        rows.append(dict(strategy=f"{name} BOOK ({len(bk)} mkts, equal weight)", market="portfolio", best="per-market best", verdict="PASS" if g["passed"] else "FAIL",
                         **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed")},
                         failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence") if not g[k])))
        print(rows[-1], flush=True); B.to_frame(name).to_csv(f"runs/research/retest_daily_book_{name}_{SRC}.csv")
        register.log(idea=f"daily {name} book", variant=f"{len(bk)} markets equal weight", market="portfolio", period="2020-2026", annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"],
                     verdict="PASS" if g["passed"] else "FAIL", reason=rows[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_daily.py")
    pd.set_option("display.width", 280); O = pd.DataFrame(rows); O.to_csv(f"runs/research/retest_daily_{os.environ.get('TAG', 'all')}.csv", index=False); print(O.to_string(index=False))
