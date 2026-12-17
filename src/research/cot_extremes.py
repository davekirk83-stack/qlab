"""Doc 382A — CFTC COMMITMENTS OF TRADERS SPECULATOR EXTREMES (new idea, 17 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: nobody in our docs has used the weekly CFTC positioning report (searched src/docs/register 17 Dec: no 'CFTC'/'Commitments'). Plain reason: large speculators (non-commercial: hedge funds, CTAs)
trend-follow and crowd into one side of a futures market. When their net position is at a multi-year extreme the marginal buyer (or seller) has already acted, the crowd is the most exposed to a
forced exit (margin, stop-outs, redemptions), and the other side (commercial hedgers, who trade against price on purpose and have deep pockets) is positioned for the turn. Prediction: CONTRARIAN to the
speculators: price tends to drift against an extreme crowd over the next 4 weeks. Direction fixed from the mechanism and NOT to be flipped if the data disagree (a flip would be a new, post-hoc idea).
ACCOUNT: IG spread bets (daily book, 1 position per market, held 20 trading days), ~4-8 trades a year per market. Data: data_cot/cot_legacy.csv (CFTC legacy futures-only, public API, fetched by fetch_cot.py), prices data_daily/*.csv (closes).
SIGNAL (weekly, nothing tuned): net_spec = (noncomm_long - noncomm_short)/open_interest. pct = percentile rank of the latest net_spec within the previous 156 weekly reports INCLUDING itself (needs 156).
 pct >= 0.90 -> SHORT the contract's asset; pct <= 0.10 -> LONG. For USDJPY and USDCAD the COT contract is the foreign currency (JPY, CAD): contract-asset return = minus the pair return.
TIMING (no look-ahead): positions are as of Tuesday D, published Friday 15:30 New York. ENTRY = close of the first trading day on or after D+6 calendar days (the Monday after the release). EXIT = close 20 trading days later.
 One position per market: a new entry is allowed only on a weekly report whose entry day is on or after the previous exit. Skip if the entry-to-exit span exceeds 35 calendar days (data gap).
MARKETS (14, fixed): GOLD SILVER COPPER OIL NATGAS SPX NDX RUT TNOTE EURUSD GBPUSD AUDUSD USDJPY(inv) USDCAD(inv). Prices end 2026-11-06 (or 12-03). 
COSTS (as docs 364-380): indices (SPX NDX RUT): 0.9bp + 1.9bp per calendar night; FX: 1.5bp + 1.0bp per night; GOLD SILVER COPPER OIL NATGAS TNOTE: 3bp + 1.9bp per night. (Conservative: same financing charged on shorts.)
BASELINE: the market's unconditional mean 20-day log return over the same period (contract-asset sign); EXCESS = side*(R - baseline) ignores drift tilt. PLACEBO: the same trades entered 65 trading days (13 weeks) later; same side.
SPLITS (by entry date): TRAIN 2000-01-01..2012-12-31 (shown), TEST 2013-01-01..2026-12-03 (verdict), halves TEST A 2013-19, TEST B 2020-26.
LEGS judged separately and combined: LONG (pct<=0.10), SHORT (pct>=0.90), ALL.
PASS MARKS: M1 MONEY: pooled mean net per trade > 0 on TEST and both TEST halves (leg by leg). M2 SPECIFIC: pooled excess over baseline > 0 on TRAIN, TEST and both halves, and larger than the placebo excess on TEST.
 M3 BREADTH: on TEST at least 60% of markets with >=8 trades have mean net > 0 (ALL legs). M4 PROOF (reported only): t on TEST (trade level; trades overlap across markets so true t is lower).
 Verdict per leg: M1+M2+M3 -> paper/demo candidate; M1 only or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
SENSITIVITY (reported only, TEST, never selected): thresholds 0.80/0.20 and 0.95/0.05; hold 10 and 40 days; lookback 260 weeks; commercial-hedger net as the signal (mirror) instead of speculators.
Trade list for the event check: runs/research/cot382/trades.csv (t0,t1,bp,market,side)."""
import os, sys, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MK = ["GOLD","SILVER","COPPER","OIL","NATGAS","SPX","NDX","RUT","TNOTE","EURUSD","GBPUSD","AUDUSD","USDJPY","USDCAD"]
INV = {"USDJPY","USDCAD"}
CLS = {**{m: (0.9e-4, 1.9e-4) for m in ["SPX","NDX","RUT"]}, **{m: (1.5e-4, 1.0e-4) for m in ["EURUSD","GBPUSD","AUDUSD","USDJPY","USDCAD"]}, **{m: (3e-4, 1.9e-4) for m in ["GOLD","SILVER","COPPER","OIL","NATGAS","TNOTE"]}}
PER = {"TRAIN 2000-12": ("2000-01-01","2012-12-31"), "TEST 2013-26": ("2013-01-01","2026-12-03"), "TEST A 2013-19": ("2013-01-01","2019-12-31"), "TEST B 2020-26": ("2020-01-01","2026-12-03")}
def load_px(m):
    x = pd.read_csv(f"data_daily/{m}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    x = x[~x.index.duplicated()]["close"].astype(float).dropna(); return x[x > 0]
def cot_series(m, who="spec", lookback=156):
    d = pd.read_csv("data_cot/cot_legacy.csv", parse_dates=["report_date_as_yyyy_mm_dd"]); d = d[d["name"] == m].sort_values("report_date_as_yyyy_mm_dd")
    d = d.drop_duplicates("report_date_as_yyyy_mm_dd")
    oi = d.open_interest_all.astype(float)
    if who == "spec": net = (d.noncomm_positions_long_all.astype(float) - d.noncomm_positions_short_all.astype(float)) / oi
    else: net = (d.comm_positions_long_all.astype(float) - d.comm_positions_short_all.astype(float)) / oi
    net.index = d.report_date_as_yyyy_mm_dd.values
    pct = net.rolling(lookback, min_periods=lookback).apply(lambda w: (w <= w[-1]).mean(), raw=True)
    return pct
def run_market(m, hi=0.90, lo=0.10, H=20, who="spec", lookback=156, shift=0):
    px = load_px(m); lr = np.log(px).diff().dropna(); sgn = -1 if m in INV else 1
    idx = px.index; rows = []; free = -1
    pct = cot_series(m, who, lookback)
    if who == "comm":   # commercials are on the other side: contrarian-to-spec equals following commercials
        pass
    for D, p in pct.dropna().items():
        if p >= hi: side = -1
        elif p <= lo: side = +1
        else: continue
        if who == "comm": side = -side  # commercial net high = spec net low -> go long (follow commercials)
        e = idx.searchsorted(D + pd.Timedelta(days=6))
        if e >= len(idx): continue
        e += shift
        if e <= free or e + H >= len(idx): continue
        x = e + H
        if (idx[x] - idx[e]).days > 35 + (H - 20) * 2: continue
        R = sgn * (np.log(px.iloc[x]) - np.log(px.iloc[e])); rt, nt = CLS[m]; days = (idx[x] - idx[e]).days
        rows.append(dict(market=m, rep=D, t0=idx[e], t1=idx[x], side=side, R=R, net=side * R - rt - nt * days, p=p)); free = x
    return pd.DataFrame(rows)
def baseline(m, H, lo_, hi_):
    px = load_px(m); lr = np.log(px).diff().dropna(); s = lr.rolling(H).sum().dropna(); s = s[(s.index >= lo_) & (s.index <= hi_)]; return (-1 if m in INV else 1) * s.mean()
def allt(**kw):
    T = pd.concat([run_market(m, **kw) for m in MK], ignore_index=True); return T
def stats(T, H=20, label="", leg=None, show=True):
    out = {}
    for pn, (a, b) in PER.items():
        S = T[(T.t0 >= a) & (T.t0 <= b)]
        if leg: S = S[S.side == leg]
        if len(S) == 0: out[pn] = None; continue
        bl = np.array([baseline(m, H, a, b) for m in S.market]); ex = S.side * (S.R - bl)
        n = len(S); t = S.net.mean() / (S.net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
        out[pn] = dict(n=n, net=S.net.mean() * 1e4, hit=(S.net > 0).mean() * 100, t=t, ex=ex.mean() * 1e4, worst=S.net.min() * 1e4)
    if show:
        for pn, o in out.items():
            if o: print(f"  {label:10s} {pn:16s} n {o['n']:4d} | net {o['net']:+7.1f}bp hit {o['hit']:3.0f}% t {o['t']:+.2f} worst {o['worst']:+7.0f} | excess {o['ex']:+7.1f}bp")
    return out
if __name__ == "__main__":
    os.makedirs("runs/research/cot382", exist_ok=True)
    T = allt(); T.to_csv("runs/research/cot382/trades.csv", index=False)
    print("== MAIN (spec contrarian, 0.90/0.10, hold 20d, 156w) =="); res = {}
    for lab, leg in [("ALL", None), ("LONG", 1), ("SHORT", -1)]:
        res[lab] = stats(T, 20, lab, leg)
    # placebo: entered 65 trading days later
    P = allt(shift=65); print("== PLACEBO (entry +65d), excess =="); pres = {lab: stats(P, 20, lab, leg, show=False) for lab, leg in [("ALL", None), ("LONG", 1), ("SHORT", -1)]}
    for lab in pres:
        o = pres[lab]["TEST 2013-26"]; print(f"  {lab:6s} TEST placebo n {o['n']} net {o['net']:+.1f} excess {o['ex']:+.1f}")
    print("== PER MARKET (ALL legs, TEST) ==")
    tt = T[(T.t0 >= PER["TEST 2013-26"][0]) & (T.t0 <= PER["TEST 2013-26"][1])]; pos = 0; cnt = 0
    for m in MK:
        S = tt[tt.market == m]
        if len(S) == 0: continue
        bl = baseline(m, 20, *PER["TEST 2013-26"]); ex = (S.side * (S.R - bl)).mean() * 1e4
        print(f"  {m:7s} n {len(S):3d} net {S.net.mean()*1e4:+7.1f}bp hit {(S.net>0).mean()*100:3.0f}% excess {ex:+7.1f}")
        if len(S) >= 8: cnt += 1; pos += S.net.mean() > 0
    print(f"  markets with >=8 trades: {cnt}; positive net: {pos} ({pos/max(cnt,1)*100:.0f}%)")
    print("== PASS MARKS ==")
    for lab in ["ALL", "LONG", "SHORT"]:
        r = res[lab]; pl = pres[lab]["TEST 2013-26"]
        M1 = all(r[p] and r[p]["net"] > 0 for p in ["TEST 2013-26", "TEST A 2013-19", "TEST B 2020-26"])
        M2 = all(r[p] and r[p]["ex"] > 0 for p in r) and r["TEST 2013-26"]["ex"] > pl["ex"]
        M3 = (pos / max(cnt, 1) >= 0.6) if lab == "ALL" else None
        print(f"  {lab}: M1 {M1} | M2 {M2} | M3 {M3} | M4 t {r['TEST 2013-26']['t']:+.2f}")
    print("== SENSITIVITY (TEST only, reported, never selected) ==")
    for nm, kw in [("0.80/0.20", dict(hi=0.8, lo=0.2)), ("0.95/0.05", dict(hi=0.95, lo=0.05)), ("hold 10", dict(H=10)), ("hold 40", dict(H=40)), ("lookback 260", dict(lookback=260)), ("commercial mirror", dict(who="comm"))]:
        H = kw.get("H", 20); S = allt(**kw); o = stats(S, H, nm, None, show=False)["TEST 2013-26"]
        print(f"  {nm:18s} n {o['n']:4d} net {o['net']:+7.1f}bp hit {o['hit']:3.0f}% t {o['t']:+.2f} excess {o['ex']:+7.1f}")
