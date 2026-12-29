import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "runs/research/checker527"); from sim import *
PX, ACC, POT, FLOOR_ACC = 28100.0, 395.38, 401.70, 292.83; rng = np.random.default_rng(527)
x = load("data_alpaca/QQQ_1m.csv.gz"); x = x[x.index >= "2015-12-01"]
# (a) disaster stop: none / 1.5% / 1.43% (2% of pot at 0.02) / lower, with and without the brake
print("(a) DISASTER STOP (QQQ live form). hits = trades closed by the stop before the band/TWAP stop or the close")
for br in (True, False):
    for ds in (0, 0.015, 0.0143, 0.0125, 0.010):
        D, T = run(x, brake=br, disaster=ds); D = D[D.index >= "2016-01-25"]; T = T[T.d >= "2016-01-25"]; s = stats(D.ret)
        print(f"  brake {br!s:5s} stop {ds:.2%}: hits {(T.how == 'disaster').sum():3d} of {len(T)}; CAGR 1x {s['cagr']:+.2%}; worst day 1x {s['worst_day']:+.2%}; worst trade {T.ret.min():+.2%}; max losing trades in a day {D.nloss.max()}")
        if br and ds == 0.015: DL, TL = D, T
        if (not br) and ds == 0.015: DN = D
# (b) worst day in pounds at each stake, live form; and theoretical
print("\n(b) WORST DAYS, live form (brake + 1.5% stop), fixed stake at 28,100, account 395.38")
for st in (0.01, 0.02, 0.03):
    g = DL.ret * st * PX; print(f"  {st:.2f}/pt: worst day GBP {g.min():+.2f} ({g.min() / ACC:+.2%}); 5 worst {g.nsmallest(5).round(2).tolist()}; days <= -4% of account: {(g <= -0.04 * ACC).sum()}; days <= -2%: {(g <= -0.02 * ACC).sum()} | no-brake worst day GBP {(DN.ret * st * PX).min():+.2f} ({(DN.ret * st * PX).min() / ACC:+.2%})")
    print(f"        one disaster stop = GBP {st * PX * 0.015:.2f} = {st * PX * 0.015 / POT:.2%} of pot {POT}; theoretical worst day (down just under 4%, then one more full stop) = {-(0.04 + st * PX * 0.015 / ACC):.1%}")
# (c) exposure: daily books' open notional vs pot, live-pot replay 2019-26
L = pd.read_csv("runs/research/daily_books_ledger_livepot_2019_2026.csv", parse_dates=["closed", "entered"]); L["notional"] = L["size"] * L.entry
days = pd.bdate_range("2019-01-02", "2026-12-24"); pnl = L.groupby("closed").pnl_gbp.sum().reindex(days).fillna(0); pot = 500 + pnl.cumsum().shift(1).fillna(0)
on = pd.Series(0.0, index=days)
for _, r in L.iterrows(): on[(days > r.entered) & (days <= r.closed)] += r.notional
ratio = on / pot; print(f"\n(c) DAILY BOOKS open notional during the US session / pot (live-pot replay 2019-26, pot = 500 + its own closed profit; pot ends {pot.iloc[-1]:.0f}):")
print(f"  mean {ratio.mean():.2f}x, median {ratio.median():.2f}x, 95th pct {ratio.quantile(.95):.2f}x, max {ratio.max():.2f}x; days with any daily position open {(on > 0).mean():.0%}")
for st in (0.01, 0.02, 0.03):
    need = st * PX / POT; other = 2 * 0.01 * PX / POT    # coil + score at 0.01 each when both open
    cut = (ratio > 5 - need).mean(); cut2 = (ratio > 5 - need - other).mean(); skip = (ratio > 5 - 0.5 * 0.01 * PX / POT).mean()
    print(f"  noise {st:.2f}/pt needs {need:.2f}x: daily books alone leave too little room on {cut:.1%} of days (max over = {max(0, ratio.max() - (5 - need)):.2f}x); with coil+score also open ({other:.2f}x) {cut2:.1%}")
# same at today's pot with a fixed-notional view: daily notional in GBP vs 5 x 401.7
print(f"  in pounds: daily books open notional median {on.median():.0f}, 95th {on.quantile(.95):.0f}, 99th {on.quantile(.99):.0f}, max {on.max():.0f}; room at pot {POT}: {5 * POT:.0f}; 0.02 needs {0.02 * PX:.0f} -> cut to 0.01 or refused when others > {5 * POT - 0.02 * PX:.0f}: {(on > 5 * POT - 0.02 * PX).mean():.1%} of days (sizes replayed at a growing pot, so the pound view overstates late years)")
last2 = on[on.index >= "2026-01-01"]; p2 = pot[pot.index >= "2026-01-01"]; print(f"  2026 only: daily notional median {last2.median():.0f}, max {last2.max():.0f}; replay pot then {p2.min():.0f}-{p2.max():.0f}")
# (d) joint fall
nm = DL.ret.copy(); nm.index = pd.to_datetime(nm.index); J = pd.DataFrame(dict(nm=nm, db=pnl)).dropna(); J = J[J.index >= "2019-01-02"]
T2 = TL.copy(); T2["d"] = pd.to_datetime(T2.d); ntr = T2.groupby("d").size().reindex(J.index).fillna(0)
mJ = pd.DataFrame(dict(nm=(J.nm * 0.02 * PX).resample("ME").sum(), db=J.db.resample("ME").sum()))
print(f"\n(d) JOINT, 2019-01..2026-11 ({len(J)} days): daily corr noise vs daily books {J.nm.corr(J.db):+.3f}; monthly corr {mJ.nm.corr(mJ.db):+.3f}; daily books GBP/yr {J.db.sum() / (len(J) / 252):+.0f}; daily-books own worst fall GBP {(J.db.cumsum() - J.db.cumsum().cummax()).min():.0f}")
print(f"  floor: books stop when the account is below about GBP {FLOOR_ACC} = GBP {ACC - FLOOR_ACC:.1f} ({(ACC - FLOOR_ACC) / ACC:.1%}) under today's {ACC}")
def boot(series, drop, n=20000, hor=252, blk=20):
    v = series.values; N = len(v); nb = hor // blk + 1; st = rng.integers(0, N - blk, size=(n, nb)); idx = (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(n, -1)[:, :hor]
    c = v[idx].cumsum(axis=1); return (c.min(axis=1) <= -drop).mean(), np.median(c[:, -1]), np.quantile(c.min(axis=1), 0.05)
for extra, lab in ((0.0, "costs as in the backtest (0.87bp)"), (2.0, "round trip 2.9bp"), (2.83, "round trip 3.7bp (measured live, 9 trades)"), (4.2, "round trip 5.1bp (6 matched trades)")):
    print(f"  -- {lab}")
    for st in (0.0, 0.01, 0.02, 0.03):
        g = (J.nm - ntr * extra / 1e4) * st * PX; tot = g + J.db; cum = tot.cumsum(); dd = (cum - cum.cummax()).min()
        p95, med, q5 = boot(tot, 95.0); p102, _, _ = boot(tot, ACC - FLOOR_ACC); p2y, _, _ = boot(tot, ACC - FLOOR_ACC, hor=504)
        print(f"     noise {st:.2f}/pt: noise GBP/yr {g.sum() / (len(J) / 252):+6.1f}; combined GBP/yr {tot.sum() / (len(J) / 252):+6.1f}; combined worst fall 2019-26 GBP {dd:6.1f}; worst day GBP {tot.min():6.1f}; P(fall of 95 within 1yr) {p95:5.1%}; P(reach the floor, -{ACC - FLOOR_ACC:.0f}) 1yr {p102:5.1%}, 2yr {p2y:5.1%}; 5th-pct low in a year GBP {q5:6.1f}")
