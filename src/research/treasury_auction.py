"""Doc 374A — TREASURY AUCTION CONCESSION (new idea, 14 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: the US Treasury sells about $100bn of 10-year-and-longer paper a month on a published calendar. Someone has to take it: the primary dealers (about 25 banks) are obliged
to bid and must then warehouse it and sell it on to real-money buyers over the following days. Dealers hedge ahead by selling similar bonds/futures, and real-money buyers wait for a concession. So the
supply is KNOWN, DATED and must be absorbed by balance sheets with limited risk capacity: prices are pushed down into the auction (a 'concession') and recover after it, once the supply is placed
(Lou, Yan & Zhang 2013, 'Anticipated and repeated shocks in liquid markets', RFS; Fleming & Rosenberg 2008). It is a forced-seller / forced-underwriter gap, not in earlier docs (373A is mortgage-hedging
momentum after rate moves; 364B is index month-end extension). ACCOUNT: IG spread bet on the US 10-year T-note future (daily book), about 12 auctions a year, a few days each: small stakes, a research
and paper-tracking idea first.
DATA: data_macro/treasury_auctions.csv (TreasuryDirect securities API, fetched by src/research/fetch_auctions.py; auction date = competitive-bid close date, 13:00 New York), DGS10/DGS30 (FRED).
10Y FAMILY = security terms '10-Year' and '9-Year ...' (reopenings); 30Y FAMILY = '30-Year' and '29-Year ...'. A = auction date; must be an observed DGS10 day.
LEGS (nothing tuned; days = observed yield days; return days listed):
 PRE  (SHORT the bond, into the auction): enter at close of A-4, exit at close of A-1; return days A-3, A-2, A-1.
 POST (LONG the bond, after the auction):  enter at close of A,   exit at close of A+3; return days A+1, A+2, A+3. (Entry at the close of the auction day: the 13:00 result is already known.)
 BOND RETURN PROXY (primary): same exact modified duration/convexity formula as doc 373A (10y par bond, semi-annual), from DGS10 yield changes; 30Y family uses DGS30 with N=30 years.
 COST (assumed, as docs 364B/373A): 1.5bp of price per round trip.  BASELINE TILT: unconditional 3-day mean of the proxy return over ALL days in the same period; EXCESS = side * (R - baseline).
SPLITS: TRAIN 1990-01-01..2009-12-31 (shown), TEST 2010-01-01..2026-12-10 (verdict), halves 2010-17 / 2018-26. Pre-1990 reported only.
CONFIRMATIONS (frozen): (a) TNOTE actual futures (data_daily/TNOTE.csv, 2000-2026-11-06), same A dates, trades touching 15th-26th of Mar/Jun/Sep/Dec dropped (roll); (b) IEF (data_alpaca/IEF_1day.csv.gz, 2016+),
 judged on EXCESS over IEF's own unconditional 3-day mean; (c) 30Y family on DGS30 proxy (a different instrument and different auctions).
PLACEBO (specificity): the same legs run on dates shifted by +10 and -10 observed days from each A (same calendar of weekdays, no auction); an effect that is as big there is not an auction effect.
SENSITIVITY (reported only, TEST): PRE windows A-6->A-1 and A-2->A-1; POST A->A+1, A->A+2, A->A+5; refunding auctions only (Feb/May/Aug/Nov) vs reopenings.
PASS MARKS: M1 MONEY: leg net mean per trade (after cost) > 0 on TEST and in both TEST halves (each leg judged on its own). M2 SPECIFIC: leg excess over baseline > 0 on TRAIN, TEST, and both TEST halves, and larger than both
 placebo excesses on TEST. M3 CONFIRM: TNOTE net > 0, IEF excess > 0, 30Y family net > 0 (TEST). M4 PROOF (reported): per-trade t >= 2 on TEST.
 Verdict per leg: M1+M2+M3 -> paper/demo candidate; M1 alone or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
Trade lists for the event check: runs/research/auction374/trades_{pre,post}.csv (t0,t1,bp)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.00015
def dur_conv(y, N=10):
    c = y / 100.0; n = 2 * N; k = c / 2
    t = np.arange(1, n + 1); cf = np.full(n, k); cf[-1] += 1.0
    pv = cf / (1 + k) ** t; P = pv.sum()
    return (pv * t / 2).sum() / P / (1 + k), (pv * t * (t + 1) / 4).sum() / P / (1 + k) ** 2
def load_y(f):
    x = pd.read_csv(f); x.columns = ["d", "y"]; x["y"] = pd.to_numeric(x.y, errors="coerce"); x = x.dropna(); x["d"] = pd.to_datetime(x.d); return x.set_index("d").y
def proxy(y, N):
    dy = y.diff() / 100.0; yp = y.shift(1)
    DC = np.array([dur_conv(v, N) if np.isfinite(v) else (np.nan, np.nan) for v in yp.values])
    return pd.Series(-DC[:, 0] * dy.values + 0.5 * DC[:, 1] * dy.values ** 2, index=y.index).dropna()
def auctions():
    a = pd.read_csv("data_macro/treasury_auctions.csv", parse_dates=["auctionDate"])
    f10 = a[a.term.str.startswith("10-Year") | a.term.str.startswith("9-Year")]; f30 = a[a.term.str.startswith("30-Year") | a.term.str.startswith("29-Year")]
    return sorted(set(f10.auctionDate)), sorted(set(f30.auctionDate)), set(a[a.term.str.startswith("10-Year") & (a.reopening.astype(str) != "Yes")].auctionDate)
LEGS = {"PRE": dict(side=-1, e=-4, x=-1), "POST": dict(side=+1, e=0, x=+3)}
def leg_trades(r, dates, leg, shift=0, e=None, x=None):
    L = LEGS[leg]; e = L["e"] if e is None else e; x = L["x"] if x is None else x; idx = r.index; pos = {d: i for i, d in enumerate(idx)}; rows = []
    for A in dates:
        if A not in pos: continue
        i = pos[A] + shift; a = i + e; b = i + x
        if a < 0 or b >= len(idx) or a >= b: continue
        if (idx[b] - idx[a]).days > 12: continue  # data gap
        R = r.iloc[a + 1: b + 1].sum(); s = L["side"]
        rows.append(dict(A=A, t0=idx[a], t1=idx[b], side=s, R=R, net=s * R - COST))
    return pd.DataFrame(rows)
def bmean(r, H, lo, hi):
    s = r.rolling(H).sum(); s = s[(s.index >= lo) & (s.index <= hi)]; return s.mean()
PER = {"PRE-1990": ("1962-01-01", "1989-12-31"), "TRAIN 1990-2009": ("1990-01-01", "2009-12-31"), "TEST 2010-26": ("2010-01-01", "2026-12-10"), "TEST A 2010-17": ("2010-01-01", "2017-12-31"), "TEST B 2018-26": ("2018-01-01", "2026-12-10")}
def summ(T, bm, label):
    T = T.copy()
    if len(T) == 0: print(f"{label:34s} n 0"); return None
    n = len(T); net = T.net; ex = T.side * (T.R - bm); t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    print(f"{label:34s} n {n:4d} | net {net.mean()*1e4:+7.1f}bp hit {np.mean(net>0)*100:3.0f}% t {t:+.2f} worst {net.min()*1e4:+7.1f} | gross {T.side.mul(T.R).mean()*1e4:+7.1f} | excess {ex.mean()*1e4:+7.1f}bp")
    return net.mean() * 1e4, ex.mean() * 1e4
def inper(T, lo, hi): return T[(T.t0 >= lo) & (T.t0 <= hi)]
def main():
    y10 = load_y("data_macro/DGS10.csv"); r10 = proxy(y10, 10); y30 = load_y("data_macro/DGS30.csv"); r30 = proxy(y30, 30)
    d10, d30, refund = auctions(); os.makedirs("runs/research/auction374", exist_ok=True)
    print(f"10Y family auctions {len(d10)} ({d10[0].date()}..{d10[-1].date()}), 30Y family {len(d30)}; observed in DGS10: {sum(d in r10.index for d in d10)}")
    res = {}
    for leg in ("PRE", "POST"):
        print(f"\n=== {leg} LEG, 10Y family, DGS10 proxy ==="); T = leg_trades(r10, d10, leg); T.assign(bp=T.net * 1e4).to_csv(f"runs/research/auction374/trades_{leg.lower()}_all.csv", index=False)
        te = inper(T, "2010-01-01", "2026-12-10")
        pd.DataFrame({"t0": te.t0.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "t1": te.t1.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "bp": te.net * 1e4}).to_csv(f"runs/research/auction374/trades_{leg.lower()}.csv", index=False)
        for k, (lo, hi) in PER.items(): res[(leg, k)] = summ(inper(T, lo, hi), bmean(r10, 3, lo, hi), k)
        print(" by TEST year (net bp, n):", " ".join(f"{k}:{v['mean']*1e4:+.0f}({int(v['count'])})" for k, v in te.groupby(te.t0.dt.year).net.agg(["mean", "count"]).iterrows()))
        for sh in (10, -10):
            P = leg_trades(r10, d10, leg, shift=sh); print(f" PLACEBO shift {sh:+d}:", end=" "); res[(leg, f"plac{sh}")] = summ(inper(P, "2010-01-01", "2026-12-10"), bmean(r10, 3, "2010-01-01", "2026-12-10"), f"TEST placebo {sh:+d}")
        print(" -- refunding vs reopening (TEST):"); summ(te[te.A.isin(refund)], bmean(r10, 3, "2010-01-01", "2026-12-10"), "refunding (Feb/May/Aug/Nov new)"); summ(te[~te.A.isin(refund)], bmean(r10, 3, "2010-01-01", "2026-12-10"), "reopenings")
        # 30Y family on DGS30
        T3 = leg_trades(r30, d30, leg); print(f" 30Y family ({leg}), DGS30 proxy:"); res[(leg, "30Y")] = summ(inper(T3, "2010-01-01", "2026-12-10"), bmean(r30, 3, "2010-01-01", "2026-12-10"), "30Y TEST 2010-26"); summ(inper(T3, "1990-01-01", "2009-12-31"), bmean(r30, 3, "1990-01-01", "2009-12-31"), "30Y TRAIN 1990-2009")
    print("\n=== SENSITIVITY (TEST, 10Y proxy) ===")
    for leg, e, x in (("PRE", -6, -1), ("PRE", -2, -1), ("POST", 0, 1), ("POST", 0, 2), ("POST", 0, 5)):
        T = leg_trades(r10, d10, leg, e=e, x=x); summ(inper(T, "2010-01-01", "2026-12-10"), bmean(r10, x - e, "2010-01-01", "2026-12-10"), f"{leg} A{e:+d}->A{x:+d}")
    print("\n=== CONFIRMATION: TNOTE actual futures (roll windows dropped) and IEF (excess) ===")
    x = pd.read_csv("data_daily/TNOTE.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); c = x.close[~x.index.duplicated(keep="last")]; c = c[c.index < "2026-11-07"]; cr = c.pct_change().dropna()
    e = pd.read_csv("data_alpaca/IEF_1day.csv.gz", index_col=0); e.index = pd.to_datetime(e.index, utc=True).tz_localize(None).normalize(); er = e.close[~e.index.duplicated(keep="last")].pct_change().dropna()
    def roll_touch(a, b): return any(d.month in (3, 6, 9, 12) and 15 <= d.day <= 26 for d in pd.date_range(a, b))
    for leg in ("PRE", "POST"):
        T = leg_trades(cr, d10, leg); T = T[[not roll_touch(a, b) for a, b in zip(T.t0, T.t1)]]
        for k in ("TEST 2010-26", "TEST A 2010-17", "TEST B 2018-26"): lo, hi = PER[k]; res[(leg, "TN" + k)] = summ(inper(T, lo, hi), bmean(cr, 3, lo, hi), f"{leg} TNOTE {k}")
        Ti = leg_trades(er, d10, leg); res[(leg, "IEF")] = summ(inper(Ti, "2016-01-01", "2026-12-10"), bmean(er, 3, "2016-01-01", "2026-12-10"), f"{leg} IEF 2016-26 (excess)")
    print("\n=== POST-HOC EXTRAS (added after the first run, labelled; not part of the registered marks) ===")
    a = pd.read_csv("data_macro/treasury_auctions.csv", parse_dates=["auctionDate"])
    for nm, pre in (("2Y", "2-Year"), ("5Y", "5-Year"), ("7Y", "7-Year"), ("3Y", "3-Year")):
        ds = sorted(set(a[a.term.str.startswith(pre)].auctionDate)); T = leg_trades(r10, ds, "PRE"); summ(inper(T, "2010-01-01", "2026-12-10"), bmean(r10, 3, "2010-01-01", "2026-12-10"), f"PRE leg on {nm} auction dates (10y proxy)")
    pos = {d: i for i, d in enumerate(r10.index)}; ev = [d for d in d10 if d >= pd.Timestamp("2010-01-01") and d in pos]
    prof = pd.DataFrame({k: pd.Series([r10.iloc[pos[d] + k] * 1e4 if 0 <= pos[d] + k < len(r10) else np.nan for d in ev]) for k in range(-8, 9)}); print("mean daily proxy return (bp of price) by day relative to A, TEST 10Y family:"); print(" ".join(f"{k:+d}:{prof[k].mean():+.1f}" for k in prof.columns)); print(" t:", " ".join(f"{k:+d}:{prof[k].mean()/prof[k].std()*np.sqrt(len(prof[k])):+.1f}" for k in prof.columns))
    print("\n=== MARKS (TEST unless stated) ===")
    for leg in ("PRE", "POST"):
        g = lambda k, j: res[(leg, k)][j] if res.get((leg, k)) else np.nan
        M1 = g("TEST 2010-26", 0) > 0 and g("TEST A 2010-17", 0) > 0 and g("TEST B 2018-26", 0) > 0
        M2 = all(g(k, 1) > 0 for k in ("TRAIN 1990-2009", "TEST 2010-26", "TEST A 2010-17", "TEST B 2018-26")) and g("TEST 2010-26", 1) > max(g("plac10", 1), g("plac-10", 1))
        M3 = g("TNTEST 2010-26", 0) > 0 and g("IEF", 1) > 0 and g("30Y", 0) > 0
        print(f"{leg}: M1 money {M1} | M2 specific {M2} | M3 confirm {M3}")
if __name__ == "__main__": main()
