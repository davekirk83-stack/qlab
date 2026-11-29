"""Doc 293 batch E: (1) volume profile (VAFill, VABreak) on QQQ/SPY 5-min, menu, train 2016-22 -> full -> pass marks;
(2) pairs trading on 2016-26 daily ETF proxies: z-score of the log price ratio (60-day), enter at |z| > 2 (long the cheap leg, short the rich),
exit at z = 0, stop at |z| > 4 or 20 days; both legs pay IG spread + funding; decided at the close, applied from the next close."""
import sys, os, math, itertools, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; import intraday_set as S, volprofile as VP, gates, register, retest_intraday as RI, retest_daily as RD
def vp_bars(sym):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
    return x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(subset=["open"])
rows = []
if "vp" in sys.argv[1:] or len(sys.argv) == 1:
    for sym, (mkt, sp) in RI.COST.items():
        x5 = vp_bars(sym); e0 = Engine(x5, Instrument(sym, "XNYS", spread_bp=sp), S.Base(None)); xc = e0.b[["open", "high", "low", "close", "vol"]]
        C = S.daily_context(xc); P = VP.profiles(xc); tr = xc[xc.index < "2023-01-01"]
        for name, cls in (("VAFill", VP.VAFill), ("VABreak", VP.VABreak)):
            grid = list(itertools.product(("none", "trend", "brake", "calm"), ("both", "long"), cls.exits)); res = []
            for f, sd, ex in grid:
                R = Engine(tr, Instrument(sym, "XNYS", spread_bp=sp), cls(C, P, filt=f, side=sd, exit=ex), 100000, 4.0).run(); r = RI.daily_ret(R); t = RI.mt(r); res.append((t, f, sd, ex))
                register.log(idea=name, variant=f"filt={f} side={sd} exit={ex}", market=mkt, data="Alpaca SIP 1m->5m with volume", period="train 2016-2022", costs=f"IG {sp}bp", trades=len(R["trades"]), t_month=round(t, 2), verdict="TRAIN", doc="293", script="src/engine/retest_batchE.py")
            res.sort(reverse=True); t, f, sd, ex = res[0]
            if t <= 0:
                rows.append(dict(strategy=name, market=mkt, best="-", train_t=round(t, 2), verdict="FAIL (nothing positive on train)")); print(rows[-1], flush=True); continue
            R = Engine(xc, Instrument(sym, "XNYS", spread_bp=sp), cls(C, P, filt=f, side=sd, exit=ex), 100000, 4.0).run(); r = RI.daily_ret(R); g = gates.evaluate(r, len(R["trades"]), len(grid) * 2)
            rows.append(dict(strategy=name, market=mkt, best=f"{f}/{sd}/{ex}", train_t=round(t, 2), verdict="PASS" if g["passed"] else "FAIL", **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "trades")},
                             failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k]))); print(rows[-1], flush=True)
            register.log(idea=name, variant=f"best: filt={f} side={sd} exit={ex}", market=mkt, period="2016-2026", trades=g["trades"], annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], reason=rows[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_batchE.py")
if "pairs" in sys.argv[1:] or len(sys.argv) == 1:
    PAIRS = [("SPY", "QQQ"), ("DIA", "SPY"), ("IWM", "SPY"), ("GLD", "SLV"), ("EWG", "EWQ"), ("EWU", "EWG"), ("BNO", "USO"), ("FXE", "FXB"), ("TLT", "IEF"), ("EWJ", "EWA")]
    def pair_ret(a, b, look=60, zin=2.0, zout=0.0, zstop=4.0, cap=20):
        A_ = RD.alpaca_daily(a).close; B_ = RD.alpaca_daily(b).close; J = pd.concat([A_, B_], axis=1, keys=["a", "b"]).dropna()
        lr = np.log(J.a / J.b); z = (lr - lr.rolling(look).mean()) / lr.rolling(look).std()
        ra, rb = J.a.pct_change(), J.b.pct_change(); ca = (RD.ETF[a][1] + 0) / 1e4; cb = RD.ETF[b][1] / 1e4; fa, fb = RD.ETF[a][2] / 1e4, RD.ETF[b][2] / 1e4
        pos = np.zeros(len(J)); held = 0; cur = 0; zz = z.values
        for i in range(len(J)):
            if cur != 0:
                held += 1
                if (cur > 0 and zz[i] >= -zout) or (cur < 0 and zz[i] <= zout) or abs(zz[i]) > zstop or held >= cap: cur = 0
            elif not np.isnan(zz[i]) and abs(zz[i]) > zin: cur = -int(np.sign(zz[i])); held = 0     # z high -> a rich -> short a, long b (cur = -1)
            pos[i] = cur
        p = pd.Series(pos, index=J.index).shift(1).fillna(0)          # decided at close t, held from close t+1
        r = 0.5 * p * (ra - rb) - 0.5 * p.diff().abs().fillna(0) * (ca + cb) / 2 * 2 - 0.5 * (p != 0) * (fa + fb)
        return r.fillna(0), int((p.diff().abs() > 0).sum() / 2)
    grid = list(itertools.product((20, 60), (1.5, 2.0, 2.5)))
    for a, b in PAIRS:
        res = []
        for look, zin in grid:
            r, n = pair_ret(a, b, look, zin); tr = r[r.index < "2023-01-01"]; t = RI.mt(tr); res.append((t, look, zin))
            register.log(idea="pairs z-score", variant=f"look={look} zin={zin}", market=f"{a}/{b}", data="Alpaca 1Day", period="train 2016-2022", costs="IG spreads both legs + funding", trades=n, t_month=round(t, 2), verdict="TRAIN", doc="293", script="src/engine/retest_batchE.py")
        res.sort(reverse=True); t, look, zin = res[0]; r, n = pair_ret(a, b, look, zin); g = gates.evaluate(r, n, len(grid))
        rows.append(dict(strategy="pairs", market=f"{RD.ETF[a][0]} / {RD.ETF[b][0]}", best=f"look {look} z {zin}", train_t=round(t, 2), verdict="PASS" if g["passed"] else "FAIL",
                         **{k: g[k] for k in ("annual", "sharpe", "sharpe_in", "sharpe_out", "windows_pos", "t_month", "t_needed", "trades")}, failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
        print(rows[-1], flush=True)
        register.log(idea="pairs z-score", variant=f"best: look={look} zin={zin}", market=f"{a}/{b}", period="2016-2026", trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], reason=rows[-1]["failed"] or "all gates", doc="293", script="src/engine/retest_batchE.py")
pd.set_option("display.width", 280); O = pd.DataFrame(rows); O.to_csv(f"runs/research/retest_batchE_{'_'.join(sys.argv[1:]) or 'all'}.csv", index=False); print(O.to_string(index=False))
