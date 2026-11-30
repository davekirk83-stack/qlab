"""Doc 299 (new idea): MONTH-END PENSION REBALANCING. Balanced funds hold fixed equity/bond weights; after a big equity month they must SELL
equities into the month-end close (after a big fall, BUY). Trade the last NYSE session of the month AGAINST the month-to-date move
(MTD measured to the prior close) when |MTD| > threshold. Window: open->close or 15:00->16:00 (the rebalancing hour).
Variants: threshold {2%, 4%} x window {day, last hour} = 4 per market (US500, US Tech 100: 8). Alpaca SIP 1m 2016-2026, IG spreads.
Few trades (~5/yr) -> evidence by per-trade t. Choice on train 2016-2022."""
import sys, os, itertools, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import gates, register
rows = []
for sym, lab, spr in (("SPY", "US500", 1.2), ("QQQ", "US Tech 100", 0.87)):
    x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); ny = x.tz_convert("America/New_York")
    ny = ny.between_time("09:30", "15:59"); g_ = ny.groupby(ny.index.date)
    O = g_.open.first(); C = g_.close.last(); H = ny[ny.index.time == pd.Timestamp("15:00").time()].open; H.index = H.index.date
    D = pd.DataFrame({"o": O, "c": C, "h15": H}); D.index = pd.DatetimeIndex(D.index)
    D["mon"] = D.index.to_period("M"); D["last"] = D.mon != D.mon.shift(-1)
    pm = D.groupby("mon").c.last().shift(1)                  # previous month's last close
    D["mtd"] = D.c.shift(1) / D.mon.map(pm) - 1               # to the prior close (known before today's open)
    E = D[D["last"]].dropna(subset=["mtd"])
    res = []
    for th, win in itertools.product((0.02, 0.04), ("day", "hour")):
        side = -np.sign(E.mtd) * (E.mtd.abs() > th); ret = (E.c / E.o - 1) if win == "day" else (E.c / E.h15 - 1)
        tr = (side * ret - (side != 0) * spr / 1e4)[side != 0]
        trn = tr[tr.index < "2023-01-01"]; t = trn.mean() / trn.std() * math.sqrt(len(trn)) if len(trn) > 2 else 0
        res.append((t, th, win, tr))
        register.log(idea="month-end rebalancing fade", variant=f"th={th} win={win}", market=lab, data="Alpaca SIP 1m", period="train 2016-2022", costs=f"IG {spr}bp", trades=len(trn), t_month=round(t, 2), verdict="TRAIN", doc="299", script="src/engine/month_end_rebalance.py")
        print(lab, th, win, "n", len(tr), "avg bp", round(tr.mean() * 1e4, 1), "hit", round((tr > 0).mean(), 2), "train t", round(t, 2), "all t", round(tr.mean() / tr.std() * math.sqrt(len(tr)), 2), flush=True)
    t, th, win, tr = max(res, key=lambda z: z[0])
    daily = tr.reindex(D.index).fillna(0); g = gates.evaluate(daily, len(tr), 8, trade_returns=tr)
    rows.append(dict(market=lab, best=f"th={th} {win}", train_t=round(t, 2), trades=len(tr), avg_bp=round(tr.mean() * 1e4, 1), hit=round((tr > 0).mean(), 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_trade=g.get("t_trade", g["t_month"]), t_needed=g["t_needed"], verdict="PASS" if g["passed"] else "FAIL",
                     failed=";".join(k for k in ("G1_profit", "G2_holdout", "G3_stability", "G4_evidence", "G5_sample") if not g[k])))
    register.log(idea="month-end rebalancing fade", variant=f"best th={th} win={win}", market=lab, period="2016-2026", trades=len(tr), annual=g["annual"], sharpe=g["sharpe"], verdict=rows[-1]["verdict"], reason=rows[-1]["failed"] or "all gates", doc="299", script="src/engine/month_end_rebalance.py")
    tr.to_csv(f"runs/research/month_end_{sym}.csv")
O = pd.DataFrame(rows); pd.set_option("display.width", 260); print(O.to_string(index=False)); O.to_csv("runs/research/month_end_rebalance.csv", index=False)
