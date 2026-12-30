"""Check 2 (dealing time), 2020 - Nov 2026: re-price every non-stop trade in a replay ledger at the minute the live runner really deals
(Dukascopy mid: 08:05 / 16:10 London, 09:35 / 15:40 New York) instead of the daily file's open / close. Stop exits are left as booked.
Also checks the Dukascopy cash-close price against the daily file (sanity of the data and clock)."""
import json, io, sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
tod = pd.read_csv("tod_prices.csv", parse_dates=["date"]).set_index(["market", "date"])
OPENB = ("RSI4", "RSI4L", "TPS")
LOC = {"US500": "SPX", "NQ": "NDX", "WALLST": "DJI", "GOLD": "GOLD", "DAX": "DAX", "FTSE": "FTSE"}
def daily(n):
    d = pd.read_csv(f"/home/claude/qlab/data_daily/{LOC[n]}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); return d[~d.index.duplicated(keep="last")]
if len(sys.argv) == 1:
    for n in LOC:
        d = daily(n)["2020":"2026-11"]; t = tod.loc[n].reindex(d.index)
        e = (t.cash / d.close - 1).dropna() * 1e4; o = (t.open / d.open - 1).dropna() * 1e4; c = (t.close / d.close - 1).dropna() * 1e4
        print(f"{n:7s} days {len(e)}: Dukascopy cash-close v daily close: median {e.median():+.1f}bp, sd {e.std():.1f}bp | dealing-time price v daily OPEN: mean {o.mean():+.1f}bp sd {o.std():.1f}bp | v daily CLOSE: mean {c.mean():+.1f}bp sd {c.std():.1f}bp")
    sys.exit()
rows = []
for f in sys.argv[1:]:
    o = json.load(open(f)); T = pd.read_csv(io.StringIO(o["ledger"])); T["closed"] = pd.to_datetime(T.closed); T["entered"] = pd.to_datetime(T.entered)
    T = T[(T.entered >= "2020-01-03") & (T.closed <= "2026-11-25")].copy()
    mv = T.exit - T.entry; T["sz"] = np.where(mv.abs() > T.entry * 0.0005, (T.pnl_gbp / mv).abs(), T["size"])
    T["ob"] = T.book.isin(OPENB); T["stop"] = T.why.str.startswith("IG stop") | T.why.str.contains("TPS book stop")
    ein = [tod["open" if ob else "close"].get((m_, e), np.nan) for m_, e, ob in zip(T.market, T.entered, T.ob)]
    xout = [tod["open" if ob else "close"].get((m_, c), np.nan) for m_, c, ob in zip(T.market, T.closed, T.ob)]
    SPH = {"US500": 0.6, "NQ": 2.0, "WALLST": 4.0, "DAX": 2.0, "FTSE": 2.0, "GOLD": 0.6} if o.get("opts", {}).get("SPREAD") == "hi" else {}
    T["real"] = T.sz * (np.array(xout) - np.array(ein) - T.market.map(SPH).fillna(0).values); ok = ~T.stop & T.real.notna()   # a replay that charged the spread keeps paying it here
    T["adj"] = np.where(ok, T.real, T.pnl_gbp); T["d"] = T.adj - T.pnl_gbp
    # entry leg alone for stopped trades is not adjusted (the stop distance is what is lost either way)
    g = T[ok]
    print(f"\n{f.split('/')[-1]}: rows {len(T)}, re-priced {ok.sum()} ({T.stop.sum()} stop exits left, {(~T.stop & T.real.isna()).sum()} no minute data)")
    print(f"   booked {T.pnl_gbp.sum():.0f} -> at the real dealing minute {T.adj.sum():.0f}  (change {T.d.sum():+.0f} = {100*T.d.sum()/T.pnl_gbp.sum():+.0f}%)")
    print("   change by book:  ", T.groupby("book").d.sum().round(0).to_dict()); print("   booked by book:  ", T.groupby("book").pnl_gbp.sum().round(0).to_dict())
    print("   change by market:", T.groupby("market").d.sum().round(0).to_dict()); print("   booked by market:", T.groupby("market").pnl_gbp.sum().round(0).to_dict())
    bp = (g.d / (g.sz * g.entry) * 1e4); print("   per re-priced trade, bp of position: mean %+.1f, t %.1f; open books %+.1f (n %d), close books %+.1f (n %d)" % (bp.mean(), bp.mean() / bp.std() * np.sqrt(len(bp)), bp[g.ob].mean(), g.ob.sum(), bp[~g.ob].mean(), (~g.ob).sum()))
    print("   bp by market (open books):", {k: round(v, 1) for k, v in bp[g.ob].groupby(g.market[g.ob]).mean().items()}, "(close books):", {k: round(v, 1) for k, v in bp[~g.ob].groupby(g.market[~g.ob]).mean().items()})
