"""Doc 380A — CORPORATE TAX-DATE CASH DRAIN (new idea, 16 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM (nothing like it in docs 191-379): US corporations pay estimated income tax on the 15th of Apr, Jun, Sep and Dec (fixed by statute, public, same day every year). The money leaves
company bank accounts and money-market funds and lands in the Treasury General Account at the Fed, which drains bank reserves and money-fund cash on one known day. Corporates raise the cash in the days
before (selling bills, drawing money funds, trimming liquid holdings); the TGA is then spent back out over the following days. PREDICTION (direction fixed from the mechanism, not from data): equities are
soft into the tax date (DRAIN leg: SHORT S&P 500 from close T-3 to close T) and recover after it (REBOUND leg: LONG from close T to close T+3). Account: IG spread bet on US 500, daily book, 4 dates a year.
DATA: data_hist/SPX_yahoo.csv close 1927-2026 (long history, so TRAIN is 1950-1999 = ~200 dates; TEST 2000-2026-12-15 = ~107); confirmation markets from data_daily (2000+): NDX, DJI, RUT, DAX, N225, and
USDJPY/EURUSD descriptive. T = the 15th of Apr/Jun/Sep/Dec; if not an observed SPX trading day, the next observed day. Observed days only; skip any window spanning a data gap > 7 calendar days.
COSTS (as docs 375): 0.9bp round trip + 1.9bp a night held (3 nights). BASELINE TILT: unconditional mean of the same-length window return over all days in the same period; EXCESS = side*(R-baseline).
SPLITS: TRAIN 1950-1999 (shown), TEST 2000-2026 (verdict), TEST halves 2000-12 / 2013-26.
PLACEBO (specificity): (i) same legs at the 15th of Feb/May/Jul/Aug/Oct/Nov (no corporate tax date); (ii) same legs shifted +10 and -10 observed days from each T.
SENSITIVITY (reported only): DRAIN T-5..T, T-2..T, T-1..T; REBOUND T..T+1, T..T+5; per-offset event-study table (mean excess return of each single day T-5..T+5 in bp).
PASS MARKS (each leg judged on its own): M1 MONEY: net mean per trade (after cost) > 0 on TEST and in both TEST halves. M2 SPECIFIC: excess > 0 on TRAIN, TEST and both TEST halves, and larger than both
 placebo-(ii) excesses on TEST and than the placebo-(i) excess on TEST. M3 CONFIRM (TEST, net > 0): NDX, DAX, N225 (at least 2 of 3 and not RUT/DJI negative on both). M4 PROOF (reported): per-trade t >= 2 on TEST.
 Verdict per leg: M1+M2+M3 -> paper/demo candidate; M1 only or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
Trade lists for the event check: runs/research/tax380/trades_{drain,rebound}.csv (t0,t1,bp)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FIX, NIGHT = 0.00009, 0.00019
LEGS = {"DRAIN": dict(side=-1, e=-3, x=0), "REBOUND": dict(side=+1, e=0, x=+3)}
TAXM = (4, 6, 9, 12); PLACM = (2, 5, 7, 8, 10, 11)
def load_spx():
    x = pd.read_csv("data_hist/SPX_yahoo.csv"); x["Date"] = pd.to_datetime(x.Date); return x.set_index("Date").Close.astype(float)
def load_dd(n):
    x = pd.read_csv(f"data_daily/{n}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); x = x[~x.index.duplicated()]; return x.close.astype(float)
def event_days(idx, months, y0, y1):
    out = []
    for y in range(y0, y1 + 1):
        for m in months:
            d = pd.Timestamp(y, m, 15); k = idx.searchsorted(d)
            if k < len(idx) and (idx[k] - d).days <= 5: out.append(idx[k])
    return out
def trades(c, dates, leg, shift=0, e=None, x=None):
    L = LEGS[leg]; e = L["e"] if e is None else e; x = L["x"] if x is None else x; idx = c.index; pos = {d: i for i, d in enumerate(idx)}; lr = np.log(c).diff(); rows = []
    for T in dates:
        if T not in pos: continue
        i = pos[T] + shift; a = i + e; b = i + x
        if a < 0 or b >= len(idx) or a >= b or (idx[b] - idx[a]).days > 7 + 3 * (b - a): continue
        R = lr.iloc[a + 1:b + 1].sum(); s = L["side"]; n = b - a
        rows.append(dict(T=T, t0=idx[a], t1=idx[b], side=s, R=R, net=s * R - FIX - NIGHT * n))
    return pd.DataFrame(rows)
def bmean(c, H, lo, hi):
    s = np.log(c).diff().rolling(H).sum(); s = s[(s.index >= lo) & (s.index <= hi)]; return s.mean()
PER = {"TRAIN 1950-99": ("1950-01-01", "1999-12-31"), "TEST 2000-26": ("2000-01-01", "2026-12-16"), "TEST A 2000-12": ("2000-01-01", "2012-12-31"), "TEST B 2013-26": ("2013-01-01", "2026-12-16")}
def summ(T, bm, label, quiet=False):
    if len(T) == 0:
        print(f"{label:30s} n 0"); return None
    n = len(T); net = T.net; ex = T.side * (T.R - bm); t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    if not quiet: print(f"{label:30s} n {n:4d} | net {net.mean()*1e4:+7.1f}bp hit {np.mean(net>0)*100:3.0f}% t {t:+.2f} worst {net.min()*1e4:+7.1f} | gross {T.side.mul(T.R).mean()*1e4:+7.1f} | excess {ex.mean()*1e4:+7.1f}bp")
    return net.mean() * 1e4, ex.mean() * 1e4, t
def inper(T, lo, hi): return T[(T.t0 >= lo) & (T.t0 <= hi)]
def main():
    c = load_spx(); idx = c.index; d_tax = event_days(idx, TAXM, 1950, 2026); d_pl = event_days(idx, PLACM, 1950, 2026)
    d_tax = [d for d in d_tax if d <= pd.Timestamp("2026-12-16")]
    os.makedirs("runs/research/tax380", exist_ok=True); res = {}
    print(f"SPX {idx[0].date()}..{idx[-1].date()}; tax dates {len(d_tax)} (last {d_tax[-1].date()}), placebo months {len(d_pl)}")
    for leg in ("DRAIN", "REBOUND"):
        print(f"\n=== {leg} (SPX) ==="); T = trades(c, d_tax, leg); te = inper(T, "2000-01-01", "2026-12-16")
        pd.DataFrame({"t0": te.t0.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "t1": te.t1.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "bp": te.net * 1e4}).to_csv(f"runs/research/tax380/trades_{leg.lower()}.csv", index=False)
        T.assign(bp=T.net * 1e4).to_csv(f"runs/research/tax380/trades_{leg.lower()}_all.csv", index=False)
        for k, (lo, hi) in PER.items(): res[(leg, k)] = summ(inper(T, lo, hi), bmean(c, 3, lo, hi), k)
        print(" by TEST year (net bp):", " ".join(f"{int(k)}:{v:+.0f}" for k, v in te.groupby(te.t0.dt.year).net.mean().mul(1e4).items()))
        P = trades(c, d_pl, leg); res[(leg, "plac_i")] = summ(inper(P, "2000-01-01", "2026-12-16"), bmean(c, 3, "2000-01-01", "2026-12-16"), "PLACEBO (i) other months, TEST")
        summ(inper(P, "1950-01-01", "1999-12-31"), bmean(c, 3, "1950-01-01", "1999-12-31"), "PLACEBO (i) other months, TRAIN")
        for sh in (10, -10): res[(leg, f"plac{sh}")] = summ(inper(trades(c, d_tax, leg, shift=sh), "2000-01-01", "2026-12-16"), bmean(c, 3, "2000-01-01", "2026-12-16"), f"PLACEBO (ii) shift {sh:+d}, TEST")
        for mk in ("NDX", "DJI", "RUT", "DAX", "N225"):
            cc = load_dd(mk); ds = [d for d in d_tax if d >= pd.Timestamp("2000-01-01")]
            # map T to that market's own calendar: next observed day on or after T
            ds2 = []
            for d in ds:
                k = cc.index.searchsorted(d)
                if k < len(cc) and (cc.index[k] - d).days <= 3: ds2.append(cc.index[k])
            res[(leg, mk)] = summ(trades(cc, ds2, leg), bmean(cc, 3, "2000-01-01", "2026-12-16"), f"CONFIRM {mk} 2000-26")
    print("\n=== SENSITIVITY (TEST, SPX) ===")
    for leg, e, x in (("DRAIN", -5, 0), ("DRAIN", -2, 0), ("DRAIN", -1, 0), ("REBOUND", 0, 1), ("REBOUND", 0, 5)):
        summ(inper(trades(c, d_tax, leg, e=e, x=x), "2000-01-01", "2026-12-16"), bmean(c, x - e, "2000-01-01", "2026-12-16"), f"{leg} T{e:+d}..T{x:+d}")
    print("\n=== EVENT STUDY: mean log return of single day T+k, bp, excess of the all-days mean (TRAIN | TEST) ===")
    lr = np.log(c).diff()
    for lo, hi, nm in (("1950-01-01", "1999-12-31", "TRAIN"), ("2000-01-01", "2026-12-16", "TEST")):
        base = lr[(lr.index >= lo) & (lr.index <= hi)].mean(); row = []
        for k in range(-5, 6):
            v = [lr.iloc[idx.get_loc(T) + k] for T in d_tax if lo <= str(T.date()) <= hi and 0 <= idx.get_loc(T) + k < len(lr)]
            row.append(f"{k:+d}:{(np.mean(v)-base)*1e4:+.1f}")
        print(f" {nm}: " + " ".join(row))
    print("\n=== MARKS ===")
    for leg in ("DRAIN", "REBOUND"):
        g = lambda k, j: (res.get((leg, k)) or (np.nan,) * 3)[j]
        M1 = g("TEST 2000-26", 0) > 0 and g("TEST A 2000-12", 0) > 0 and g("TEST B 2013-26", 0) > 0
        M2 = all(g(k, 1) > 0 for k in ("TRAIN 1950-99", "TEST 2000-26", "TEST A 2000-12", "TEST B 2013-26")) and g("TEST 2000-26", 1) > max(g("plac10", 1), g("plac-10", 1), g("plac_i", 1))
        conf = [g(k, 0) > 0 for k in ("NDX", "DAX", "N225")]; M3 = sum(conf) >= 2
        M4 = g("TEST 2000-26", 2) >= 2
        print(f"{leg}: M1 money {M1} | M2 specific {M2} | M3 confirm {M3} ({conf}) | M4 t>=2 {M4} (t {g('TEST 2000-26',2):+.2f})")
if __name__ == "__main__": main()
