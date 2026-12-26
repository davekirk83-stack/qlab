"""Checker 474: own re-cost of the replay ledgers (runs/research/pot_size/out_*today_*.json) and of my FTSE-open-proxy reruns.
usage: python3 runs/research/checker474/recost_chk.py   (run from the repo root; prints, writes nothing)"""
import json, io, sys, os, pandas as pd, numpy as np
R = "runs/research/pot_size/"; O = "runs/research/checker474/"
LO = {"US500": 0.4, "NQ": 1.0, "WALLST": 2.4, "DAX": 1.4, "FTSE": 1.0, "GOLD": 0.3}
HI = {"US500": 0.6, "NQ": 2.0, "WALLST": 4.0, "DAX": 2.0, "FTSE": 2.0, "GOLD": 0.6}
ff = pd.read_csv("data_daily/FEDFUNDS.csv", comment="#"); ff["d"] = pd.to_datetime(ff.month); ff = ff.set_index("d").rate
# approximate annual-average overnight benchmarks, % (SONIA / EONIA-ESTR); 2025-26 are rough guesses
GBP = {2010: .5, 2011: .5, 2012: .5, 2013: .45, 2014: .45, 2015: .45, 2016: .35, 2017: .25, 2018: .55, 2019: .7, 2020: .2, 2021: .06, 2022: 1.4, 2023: 4.65, 2024: 5.1, 2025: 4.2, 2026: 3.75}
EUR = {2010: .44, 2011: .87, 2012: .23, 2013: .09, 2014: .1, 2015: -.11, 2016: -.32, 2017: -.36, 2018: -.36, 2019: -.4, 2020: -.55, 2021: -.57, 2022: 0., 2023: 3.2, 2024: 3.65, 2025: 2.2, 2026: 2.0}
DIV = {"a": {"US500": 1.9, "NQ": 1.0, "WALLST": 2.4, "FTSE": 3.8}, "b": {"US500": 1.4, "NQ": 0.7, "WALLST": 1.9, "FTSE": 3.8}}   # % a year; DAX is a total-return index, gold pays nothing

def load(path):
    j = json.load(open(path)); T = pd.read_csv(io.StringIO(j["ledger"]), parse_dates=["closed", "entered"])
    T["nights"] = (T.closed - T.entered).dt.days.clip(lower=0); T["notl"] = T.entry * T["size"]; T["y"] = T.closed.dt.year
    us = np.array([float(ff.asof(d)) for d in T.entered]); T["us"] = us
    own = np.where(T.market == "FTSE", T.entered.dt.year.map(GBP), np.where(T.market == "DAX", T.entered.dt.year.map(EUR), us)); T["own"] = own
    T["fin_claim"] = (us + 2.5) / 100 / 365 * T.nights * T.notl                       # the claim's formula, on the dealt size
    T["fin_ccy"] = (own + 2.5) / 100 / 365 * T.nights * T.notl                          # each market's own currency rate, 2.5% fee
    adm = np.where(T.market == "GOLD", 1.5, 3.4); div = np.where(T.market == "FTSE", 365, 360)
    T["fin_ig"] = (own + adm) / 100 / div * T.nights * T.notl                           # IG's page today: 3.4% on index bets (365 FTSE, 360 others); spot gold tom-next + 1.5%
    T["fin_fwd"] = np.where(T.market == "GOLD", 3.9 + 1.5, np.where(T.market == "FTSE", 3.75 + 3.4, np.where(T.market == "DAX", 2.0 + 3.4, 3.9 + 3.4))) / 100 / div * T.nights * T.notl   # today's rates in every year
    T["sp_lo"] = T.market.map(LO) * T["size"]; T["sp_hi"] = T.market.map(HI) * T["size"]
    return j, T
def dd(j):
    e = pd.Series({r[0]: r[1] for r in j["daylog"]}); return 100 * (e / e.cummax() - 1).min(), e
def cagr(n, pot, yrs): return 100 * ((1 + n / pot) ** (1 / yrs) - 1)

print("A. GROSS, reproduced from the ledgers (closed trades; 'end' = daylog pot at the last close incl. open positions)")
for per, tag, yrs in (("2010-18", "oos_today", 9), ("2019-26", "today", 8)):
    for pot in (400, 1000, 2000):
        j, T = load(f"{R}out_{tag}_{pot}.json"); d, e = dd(j); ce = pot + T.groupby("closed").pnl_gbp.sum().cumsum(); dc = 100 * (ce / ce.cummax() - 1).min()
        yr = T.groupby("y").pnl_gbp.sum(); mism = ((T.exit - T.entry) * T["size"] - T.pnl_gbp).abs().max()
        print(f" {per} £{pot}: gross {T.pnl_gbp.sum():+.0f} (end pot {e.iloc[-1]:.0f}); worst fall daily-marked {d:.1f}%, closed-trade {dc:.1f}%; losing years (closed) {int((yr < 0).sum())}; max exposure {max(r[2] / r[1] for r in j['daylog']):.2f}x; pnl v move x size max diff £{mism:.2f}")

print("\nB. NET. fin: claim = (Fed+2.5%)/365 all markets | ccy = own-currency rate +2.5% | ig = IG page today (3.4% index bets, own rate, 360/365; gold +1.5%) | fwd = ig formula at TODAY's rates in every year")
print(" period pot   gross | fin claim  ccy   ig   fwd | spread lo/hi | NET claim(lo..hi) %/yr | NET ig-fee (hi spread) %/yr | NET fwd (hi) %/yr | losing yrs ig/fwd | their fin (re-derived size)")
rows = {}
for per, tag, yrs in (("2010-18", "oos_today", 9), ("2019-26", "today", 8)):
    for pot in (400, 1000, 2000):
        j, T = load(f"{R}out_{tag}_{pot}.json"); g = T.pnl_gbp.sum(); rows[(per, pot)] = T
        mv = T.exit - T.entry; sz2 = np.where(mv.abs() > T.entry * 0.0005, (T.pnl_gbp / mv).abs(), T["size"]); their = ((T.us + 2.5) / 100 / 365 * T.nights * T.entry * sz2).sum()
        n = {k: g - T["fin_" + k].sum() - T.sp_hi.sum() for k in ("claim", "ccy", "ig", "fwd")}; nlo = g - T.fin_claim.sum() - T.sp_lo.sum()
        ly = lambda k: int((T.assign(n=T.pnl_gbp - T["fin_" + k] - T.sp_hi).groupby("y").n.sum() < 0).sum())
        print(f" {per} {pot:5d} {g:7.0f} | {T.fin_claim.sum():6.0f} {T.fin_ccy.sum():5.0f} {T.fin_ig.sum():5.0f} {T.fin_fwd.sum():5.0f} | {T.sp_lo.sum():4.0f}/{T.sp_hi.sum():4.0f} | {nlo:6.0f}..{n['claim']:6.0f} {cagr(nlo, pot, yrs):4.1f}-{cagr(n['claim'], pot, yrs):4.1f} | {n['ig']:6.0f} {cagr(n['ig'], pot, yrs):4.1f} | {n['fwd']:6.0f} {cagr(n['fwd'], pot, yrs):4.1f} | {ly('ig')}/{ly('fwd')} | {their:6.0f}")

print("\nC. where the financing goes (£1,000 pot): notional-nights/365 = average £ borrowed for a year, by market; dividend credit IG pays longs (not in any figure above)")
for per, k in (("2010-18", "a"), ("2019-26", "b")):
    T = rows[(per, 1000)]; nn = (T.notl * T.nights / 365).groupby(T.market).sum(); dv = sum(nn.get(m, 0) * y / 100 for m, y in DIV[k].items())
    print(f" {per}: £-years borrowed {nn.round(0).to_dict()} total {nn.sum():.0f}; avg rate claim {100 * T.fin_claim.sum() / nn.sum():.2f}% ccy {100 * T.fin_ccy.sum() / nn.sum():.2f}% ig {100 * T.fin_ig.sum() / nn.sum():.2f}%; est. dividend credit to longs about +£{dv:.0f}; nights by weekday of entry ok; trades held 0 nights {int((T.nights == 0).sum())}")

print("\nD. FTSE dip books (RSI4, RSI4L, TPS are filled at the 'open'; Yahoo's FTSE open is the previous close) and the same test on markets with real opens")
D = {}
for n, f in (("US500", "SPX"), ("NQ", "NDX"), ("WALLST", "DJI"), ("GOLD", "GOLD"), ("DAX", "DAX"), ("FTSE", "FTSE")):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); D[n] = d[~d.index.duplicated(keep="last")]
for per in ("2010-18", "2019-26"):
    T = rows[(per, 1000)]; X = T[T.book.isin(["RSI4", "RSI4L"])].copy()
    pc = lambda m, day: float(D[m].close[D[m].index < day].iloc[-1])
    X["alt"] = [((pc(r.market, r.closed) if not r.why.startswith("IG stop") else r.exit) - pc(r.market, r.entered)) * r["size"] for _, r in X.iterrows()]   # both fills moved to the previous close
    a = X.groupby("market").agg(n=("pnl_gbp", "size"), at_open=("pnl_gbp", "sum"), at_prev_close=("alt", "sum")).round(0)
    print(f" {per} RSI4+RSI4L by market (£1,000 pot):\n{a.to_string()}")
    r = a.drop("FTSE"); print(f"   markets with real opens: open fills keep {100 * r.at_open.sum() / r.at_prev_close.sum():.0f}% of the previous-close result (DAX alone {100 * a.at_open.DAX / a.at_prev_close.DAX:.0f}%); FTSE dip books are {100 * a.at_open.FTSE / T.pnl_gbp.sum():.0f}% of the period's gross")
    sd = T[(T.entered == T.closed) & T.why.str.startswith("IG stop")]; gp = T[T.why == "IG stop (gap)"]
    print(f"   stops: {int(T.why.str.startswith('IG stop').sum())} rows £{T[T.why.str.startswith('IG stop')].pnl_gbp.sum():.0f}; opened and stopped the same day {len(sd)} (£{sd.pnl_gbp.sum():.0f}); gap stops {len(gp)} (£{gp.pnl_gbp.sum():.0f}), of which FTSE {int((gp.market == 'FTSE').sum())}")

print("\nE. my reruns with the FTSE open replaced by previous close x (1 + beta x DAX overnight gap) (replay_chk.py, CHK_FTSE=proxy), £1,000")
for per, f, base, yrs in (("2010-18", "ftse_1000_a.json", "out_oos_today_1000.json", 9), ("2019-26", "ftse_1000_b.json", "out_today_1000.json", 8)):
    if not os.path.exists(O + f): print(" ", per, "not run"); continue
    j, T = load(O + f); jb, B = load(R + base); d, e = dd(j); g = T.pnl_gbp.sum()
    fx = lambda Z: Z[(Z.market == "FTSE") & Z.book.isin(["RSI4", "RSI4L"])].pnl_gbp.sum()
    print(f" {per}: gross {g:+.0f} (original {B.pnl_gbp.sum():+.0f}); FTSE dip books {fx(T):+.0f} (original {fx(B):+.0f}); worst fall {d:.1f}%; net claim-costs hi {g - T.fin_claim.sum() - T.sp_hi.sum():+.0f} = {cagr(g - T.fin_claim.sum() - T.sp_hi.sum(), 1000, yrs):.1f}%/yr; net IG-fee hi {g - T.fin_ig.sum() - T.sp_hi.sum():+.0f} = {cagr(g - T.fin_ig.sum() - T.sp_hi.sum(), 1000, yrs):.1f}%/yr; net fwd hi {g - T.fin_fwd.sum() - T.sp_hi.sum():+.0f} = {cagr(g - T.fin_fwd.sum() - T.sp_hi.sum(), 1000, yrs):.1f}%/yr")
    print(f"    net by year (IG fee, hi spread): {T.assign(n=T.pnl_gbp - T.fin_ig - T.sp_hi).groupby('y').n.sum().round(0).to_dict()}")
