"""Doc 380B — QUARTER-END USD FUNDING SQUEEZE (new idea, 16 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM (not in docs 191-379; 354 is the month-end hedge-rebalancing flow, a different mechanism): banks outside the US window-dress balance sheets on reporting dates (quarter-end, worst at year-end;
leverage-ratio rules measure at quarter-end, so repo / FX-swap lending shrinks). Non-US borrowers who need dollars then pay up in the FX-swap market (the cross-currency basis widens on quarter-end dates,
Du-Tepper-Verdelhan 2018; Borio et al. 2018). Dollars are scarce for a few known days and plentiful again after the date. PREDICTION (direction fixed from mechanism): the dollar is firm into the quarter-end
(SQUEEZE leg: LONG USD, from close of Q-5 to close of Q) and eases after (RELEASE leg: SHORT USD, close of Q to close of Q+3). Q = last observed trading day of Mar/Jun/Sep/Dec. Account: IG FX spread bets, daily book,
4 dates a year; the next one is 31 Dec 2026.
BASKET (equal weight, long USD): short EURUSD, short GBPUSD, short AUDUSD, long USDJPY, long USDCAD. Per-pair log returns from data_daily closes (pair dates shifted +1h then normalised to a calendar day, because AUD and CAD bars stamp 23:00 UTC).
DATA: data_daily EURUSD/GBPUSD/USDJPY/USDCAD from 2003-12, AUDUSD from 2006-05, to 2026-11-06. TRAIN 2004-2013 (shown), TEST 2014-2026 (verdict), halves 2014-19 / 2020-26. A pair missing at a date is skipped for that date; windows spanning >7 calendar days gap skipped.
COSTS: 1.5bp round trip per pair (IG FX spread, as doc 354 style) + 1bp per calendar night held per pair (conservative stand-in for overnight funding/rollover, which spot returns omit). BASELINE TILT: unconditional mean basket return over the same window length, same period; EXCESS = side*(R-baseline).
PLACEBO: (i) same legs at the last observed day of Jan/Feb/Apr/May/Jul/Aug/Oct/Nov; (ii) shift +10 and -10 observed days from each Q. Reported subset (not a pass mark): December only.
SENSITIVITY (reported): SQUEEZE Q-3..Q and Q-8..Q; RELEASE Q..Q+1, Q..Q+5.
PASS MARKS (each leg alone): M1 MONEY: basket net per trade > 0 on TEST and both TEST halves. M2 SPECIFIC: excess > 0 on TRAIN, TEST and both halves AND above both shift placebos and the other-month placebo on TEST.
 M3 CONFIRM: at least 4 of the 5 pairs individually net > 0 on TEST (direction fixed above). M4 PROOF (reported): per-trade t >= 2 on TEST.
 Verdict: M1+M2+M3 -> paper/demo candidate; M1 or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
Trade lists: runs/research/qend380/trades_{squeeze,release}.csv (t0,t1,bp)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PAIRS = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "USDJPY": +1, "USDCAD": +1}
FIX, NIGHT = 0.00015, 0.0001
LEGS = {"SQUEEZE": dict(side=+1, e=-5, x=0), "RELEASE": dict(side=-1, e=0, x=+3)}
def load(p):
    x = pd.read_csv(f"data_daily/{p}.csv", index_col=0); x.index = (pd.to_datetime(x.index, utc=True) + pd.Timedelta(hours=1)).tz_localize(None).normalize(); x = x[~x.index.duplicated()]; return x.close.astype(float)
def qdates(idx, months, y0, y1):
    out = []
    for y in range(y0, y1 + 1):
        for m in months:
            me = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0); k = idx.searchsorted(me, side="right") - 1
            if k >= 0 and (me - idx[k]).days <= 4 and idx[k].month == m: out.append(idx[k])
    return out
def pair_trade(c, Qd, side, e, x, shift=0):
    idx = c.index; i = idx.searchsorted(Qd)
    if i >= len(idx) or idx[i] != Qd: return None
    i += shift; a = i + e; b = i + x
    if a < 0 or b >= len(idx) or a >= b: return None
    days = (idx[b] - idx[a]).days
    if days > 7 + 3 * (b - a): return None
    R = np.log(c.iloc[b] / c.iloc[a]); return R, days, idx[a], idx[b]
def basket(cs, Qs, leg, shift=0, e=None, x=None):
    L = LEGS[leg]; e = L["e"] if e is None else e; x = L["x"] if x is None else x; rows = []; per = {p: [] for p in PAIRS}
    for Q in Qs:
        rs = []; days = []; t0 = t1 = None
        for p, s in PAIRS.items():
            r = pair_trade(cs[p], Q, s, e, x, shift)
            if r is None: continue
            R, d, a, b = r; rs.append(s * R); days.append(d); t0 = a if t0 is None else min(t0, a); t1 = b if t1 is None else max(t1, b)
            per[p].append(dict(Q=Q, t0=a, R=s * R, net=L["side"] * s * R - FIX - NIGHT * d))
        if rs:
            R = np.mean(rs); d = np.mean(days); rows.append(dict(Q=Q, t0=t0, t1=t1, side=L["side"], R=R, net=L["side"] * R - FIX - NIGHT * d))
    return pd.DataFrame(rows), {p: pd.DataFrame(v) for p, v in per.items()}
def bmean(cs, H, lo, hi):
    rs = []
    for p, s in PAIRS.items():
        r = s * np.log(cs[p]).diff().rolling(H).sum(); r = r[(r.index >= lo) & (r.index <= hi)]; rs.append(r.mean())
    return np.nanmean(rs)
PER = {"TRAIN 2004-13": ("2004-01-01", "2013-12-31"), "TEST 2014-26": ("2014-01-01", "2026-12-16"), "TEST A 2014-19": ("2014-01-01", "2019-12-31"), "TEST B 2020-26": ("2020-01-01", "2026-12-16")}
def inper(T, lo, hi): return T[(T.t0 >= lo) & (T.t0 <= hi)] if len(T) else T
def summ(T, bm, label):
    if len(T) == 0: print(f"{label:32s} n 0"); return None
    n = len(T); net = T.net; ex = T.side * (T.R - bm); t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    print(f"{label:32s} n {n:3d} | net {net.mean()*1e4:+7.1f}bp hit {np.mean(net>0)*100:3.0f}% t {t:+.2f} worst {net.min()*1e4:+7.1f} | gross {T.side.mul(T.R).mean()*1e4:+7.1f} | excess {ex.mean()*1e4:+7.1f}bp")
    return net.mean() * 1e4, ex.mean() * 1e4, t
def main():
    cs = {p: load(p) for p in PAIRS}; idx = cs["USDJPY"].index; Qs = qdates(idx, (3, 6, 9, 12), 2004, 2026); Pl = qdates(idx, (1, 2, 4, 5, 7, 8, 10, 11), 2004, 2026)
    Qs = [q for q in Qs if q <= pd.Timestamp("2026-10-31")]; Pl = [q for q in Pl if q <= pd.Timestamp("2026-10-31")]
    print(f"quarter-end dates {len(Qs)} ({Qs[0].date()}..{Qs[-1].date()}), placebo month-ends {len(Pl)}"); os.makedirs("runs/research/qend380", exist_ok=True); res = {}
    for leg in ("SQUEEZE", "RELEASE"):
        print(f"\n=== {leg} (USD basket) ==="); T, per = basket(cs, Qs, leg); te = inper(T, "2014-01-01", "2026-12-16")
        pd.DataFrame({"t0": te.t0.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "t1": te.t1.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "bp": te.net * 1e4}).to_csv(f"runs/research/qend380/trades_{leg.lower()}.csv", index=False)
        for k, (lo, hi) in PER.items(): res[(leg, k)] = summ(inper(T, lo, hi), bmean(cs, LEGS[leg]["x"] - LEGS[leg]["e"], lo, hi), k)
        print(" by TEST year (net bp):", " ".join(f"{int(k)}:{v:+.0f}" for k, v in te.groupby(te.t0.dt.year).net.mean().mul(1e4).items()))
        dec = te[te.Q.dt.month == 12]; summ(dec, bmean(cs, LEGS[leg]["x"] - LEGS[leg]["e"], "2014-01-01", "2026-12-16"), "December only (TEST, descriptive)")
        P, _ = basket(cs, Pl, leg); res[(leg, "plac_i")] = summ(inper(P, "2014-01-01", "2026-12-16"), bmean(cs, LEGS[leg]["x"] - LEGS[leg]["e"], "2014-01-01", "2026-12-16"), "PLACEBO (i) other months, TEST")
        for sh in (10, -10): res[(leg, f"plac{sh}")] = summ(inper(basket(cs, Qs, leg, shift=sh)[0], "2014-01-01", "2026-12-16"), bmean(cs, LEGS[leg]["x"] - LEGS[leg]["e"], "2014-01-01", "2026-12-16"), f"PLACEBO (ii) shift {sh:+d}, TEST")
        npos = 0
        for p in PAIRS:
            d = per[p]; d = d[(d.t0 >= "2014-01-01")]
            if len(d): m = d.net.mean() * 1e4; npos += m > 0; print(f"  pair {p}: n {len(d)} net {m:+.1f}bp")
        res[(leg, "pairs")] = npos
    print("\n=== SENSITIVITY (TEST) ===")
    for leg, e, x in (("SQUEEZE", -3, 0), ("SQUEEZE", -8, 0), ("RELEASE", 0, 1), ("RELEASE", 0, 5)):
        T, _ = basket(cs, Qs, leg, e=e, x=x); summ(inper(T, "2014-01-01", "2026-12-16"), bmean(cs, x - e, "2014-01-01", "2026-12-16"), f"{leg} Q{e:+d}..Q{x:+d}")
    print("\n=== MARKS ===")
    for leg in ("SQUEEZE", "RELEASE"):
        g = lambda k, j: (res.get((leg, k)) or (np.nan,) * 3)[j]
        M1 = all(g(k, 0) > 0 for k in ("TEST 2014-26", "TEST A 2014-19", "TEST B 2020-26"))
        M2 = all(g(k, 1) > 0 for k in ("TRAIN 2004-13", "TEST 2014-26", "TEST A 2014-19", "TEST B 2020-26")) and g("TEST 2014-26", 1) > max(g("plac10", 1), g("plac-10", 1), g("plac_i", 1))
        M3 = res[(leg, "pairs")] >= 4; M4 = g("TEST 2014-26", 2) >= 2
        print(f"{leg}: M1 money {M1} | M2 specific {M2} | M3 confirm {M3} ({res[(leg,'pairs')]}/5 pairs) | M4 t>=2 {M4} (t {g('TEST 2014-26',2):+.2f})")
if __name__ == "__main__": main()
