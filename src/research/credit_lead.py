"""Doc 374B — CREDIT LEADS EQUITY (new idea, 14 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: the corporate-bond market and the equity market price the same firms, but the bond market is run by people (insurers, bond funds, credit desks, CDS dealers) who are paid for avoiding default and who
mostly cannot hold the stock; their risk limits make them sell or buy bonds in size when default risk changes, and credit spreads move first (Merton 1974 structure; Kwan 1996; Norden & Weber 2009; Gilchrist & Zakrajsek 2012).
Equity holders then catch up over the following days to weeks, but only if the equity market has NOT already moved. So: credit widening while stocks still sit near their highs = stocks are behind (SHORT leg); credit tightening
while stocks still sit well below their highs = stocks are behind the other way (LONG leg). Not in earlier docs (doc 372 vol-control flows; 342 VIX curve panic gauge are equity-implied vol, not credit; 339 Fed liquidity is a funding regime).
ACCOUNT: IG spread bet on US 500 (or an index tracker held in the share account for the LONG leg), a few trades a year of ten days.
DATA: Moody's Baa yield minus 10-year Treasury yield, FRED BAA10Y (data_macro/BAA10Y.csv, daily 1986-2026-12-10; the ICE BofA high-yield series on FRED only goes back to 2023, too short). S&P 500 close: data_hist/SPX_yahoo.csv (1986-2026-11-09).
CAVEAT WRITTEN IN ADVANCE: BAA10Y is a spread to the 10-year yield; when Treasuries rally hard in a flight to safety the spread widens mechanically a little. It is a proxy for corporate credit stress, not a pure default measure.
DEFINITIONS (nothing tuned): cs_t = BAA10Y. d_t = cs_t - cs_{t-10} (10 observed days). sd_t = std of d over the 250 observed days ending t-1 (past only). z_t = d_t / sd_t. hi_t = max of SPX close over the 50 days ending t.
 SHORT-WIDEN: z_t >= 1.5 AND SPX_t >= 0.97 * hi_t (stocks still within 3% of their 50-day high) -> SHORT the index.
 LONG-TIGHTEN: z_t <= -1.5 AND SPX_t <= 0.95 * hi_t (stocks 5% or more below their 50-day high) -> LONG the index.
 SIGNAL at close t. ENTRY at close t+1. EXIT at close t+11 (H = 10 trading days). One position at a time: signals while a trade is open are ignored. Shorts and longs both cost 3bp round trip (assumed: 2bp spread + a
 financing allowance; the same for both legs, no funding drift modelled beyond that).
 BASELINE TILT: unconditional 10-day mean of SPX return over ALL days in the same period; EXCESS = side * (R - baseline).
SPLITS: TRAIN 1986-01-01..2005-12-31 (shown), TEST 2006-01-01..2026-11-09 (verdict), TEST halves 2006-15 / 2016-26.
CONFIRMATION (frozen): the same US credit signal days and sides traded on NDX, DAX, FTSE, N225 (data_daily, 2000+; entry close t+1 of THEIR own calendar's first date after the signal date + 1, exit 10 of their days later), TEST 2006+.
SENSITIVITY (reported only, TEST): z threshold 1.0/2.0, H 5/20, no price filter; plain credit z with no equity condition.
PASS MARKS: M1 MONEY: leg net mean per trade > 0 on TEST and both TEST halves. M2 SPECIFIC: leg excess > 0 on TRAIN, TEST, both halves. M3 CONFIRM: net mean > 0 on NDX and on at least 2 of DAX/FTSE/N225 (TEST).
 M4 PROOF (reported): per-trade t >= 2 on TEST. Verdict per leg: M1+M2+M3 -> paper/demo candidate; M1 alone or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
Trade lists for event check: runs/research/credit374/trades_{short,long}.csv (t0,t1,bp)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.0003; H = 10
def load_cs():
    x = pd.read_csv("data_macro/BAA10Y.csv"); x.columns = ["d", "v"]; x["v"] = pd.to_numeric(x.v, errors="coerce"); x = x.dropna(); x["d"] = pd.to_datetime(x.d); return x.set_index("d").v
def load_px(f, col="Close"):
    x = pd.read_csv(f, index_col=0)
    if f.endswith("yahoo.csv"): x.index = pd.to_datetime(x.index); c = x[col]
    else: x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); c = x["close"]
    return c[~c.index.duplicated(keep="last")].dropna()
def signals(cs, spx, thr=1.5, hi_n=50, up=0.97, dn=0.95, price_filter=True):
    d = cs - cs.shift(10); sd = d.rolling(250).std().shift(1); z = (d / sd)
    hi = spx.rolling(hi_n).max(); rel = (spx / hi).reindex(z.index, method="ffill")
    sw = (z >= thr) & ((rel >= up) if price_filter else True); lt = (z <= -thr) & ((rel <= dn) if price_filter else True)
    return z, sw, lt
def trades(sig_dates, px, side, H=H, lo=None):
    """sig_dates: dates of signal (credit calendar). Entry = close of the first px date strictly after the signal date, +1 more day (t+1 of the first available date after signal)."""
    idx = px.index; r = px.pct_change(); rows = []; busy = -1
    for s in sig_dates:
        i0 = idx.searchsorted(s, side="right") - 1   # last px date <= signal date  (the signal day t)
        if i0 < 0 or i0 <= busy: continue
        a = i0 + 1; b = a + H
        if b >= len(idx): continue
        if (idx[a] - s).days > 5: continue
        R = (px.iloc[b] / px.iloc[a]) - 1.0
        rows.append(dict(sig=s, t0=idx[a], t1=idx[b], side=side, R=R, net=side * R - COST)); busy = b
    return pd.DataFrame(rows)
def bmean(px, H, lo, hi):
    s = (px.shift(-H) / px - 1.0); s = s[(s.index >= lo) & (s.index <= hi)]; return s.mean()
PER = {"TRAIN 1986-2005": ("1986-01-01", "2005-12-31"), "TEST 2006-26": ("2006-01-01", "2026-12-10"), "TEST A 2006-15": ("2006-01-01", "2015-12-31"), "TEST B 2016-26": ("2016-01-01", "2026-12-10")}
def inper(T, lo, hi): return T[(T.t0 >= lo) & (T.t0 <= hi)] if len(T) else T
def summ(T, bm, label):
    if len(T) == 0: print(f"{label:30s} n 0"); return (np.nan, np.nan)
    n = len(T); net = T.net; ex = T.side * (T.R - bm); t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    print(f"{label:30s} n {n:4d} | net {net.mean()*1e4:+7.1f}bp hit {np.mean(net>0)*100:3.0f}% t {t:+.2f} worst {net.min()*1e4:+7.1f} | gross {T.side.mul(T.R).mean()*1e4:+7.1f} | excess {ex.mean()*1e4:+7.1f}bp")
    return net.mean() * 1e4, ex.mean() * 1e4
def main():
    cs = load_cs(); spx = load_px("data_hist/SPX_yahoo.csv"); spx = spx[spx.index <= "2026-11-09"]; os.makedirs("runs/research/credit374", exist_ok=True)
    z, sw, lt = signals(cs, spx); res = {}
    legs = {"SHORT-WIDEN": (sw, -1, "short"), "LONG-TIGHTEN": (lt, +1, "long")}
    for name, (S, side, tag) in legs.items():
        sd_ = list(S[S].index); T = trades(sd_, spx, side); print(f"\n=== {name}: signal days {len(sd_)}, trades {len(T)} ===")
        T.assign(bp=T.net * 1e4).to_csv(f"runs/research/credit374/trades_{tag}_all.csv", index=False)
        te = inper(T, "2006-01-01", "2026-12-10"); pd.DataFrame({"t0": te.t0.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "t1": te.t1.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "bp": te.net * 1e4}).to_csv(f"runs/research/credit374/trades_{tag}.csv", index=False)
        for k, (lo, hi) in PER.items(): res[(name, k)] = summ(inper(T, lo, hi), bmean(spx, H, lo, hi), k)
        print(" TEST by year (net bp, n):", " ".join(f"{k}:{v['mean']*1e4:+.0f}({int(v['count'])})" for k, v in te.groupby(te.t0.dt.year).net.agg(["mean", "count"]).iterrows()))
        print(" -- confirmation, same US credit signals on other indices (TEST 2006+):")
        for ix in ("NDX", "DAX", "FTSE", "N225"):
            p = load_px(f"data_daily/{ix}.csv"); Tx = trades(sd_, p, side); res[(name, ix)] = summ(inper(Tx, "2006-01-01", "2026-12-10"), bmean(p, H, "2006-01-01", "2026-12-10"), f"  {ix}")
        print(" -- sensitivity (TEST):")
        for thr in (1.0, 2.0):
            zz, a, b = signals(cs, spx, thr=thr); S2 = a if side == -1 else b; Ts = trades(list(S2[S2].index), spx, side); summ(inper(Ts, "2006-01-01", "2026-12-10"), bmean(spx, H, "2006-01-01", "2026-12-10"), f"  thr {thr}")
        for HH in (5, 20): Ts = trades(sd_, spx, side, H=HH); summ(inper(Ts, "2006-01-01", "2026-12-10"), bmean(spx, HH, "2006-01-01", "2026-12-10"), f"  H {HH}")
        zz, a, b = signals(cs, spx, price_filter=False); S2 = a if side == -1 else b; Ts = trades(list(S2[S2].index), spx, side); summ(inper(Ts, "2006-01-01", "2026-12-10"), bmean(spx, H, "2006-01-01", "2026-12-10"), "  no price filter")
    print("\n=== MARKS ===")
    for name in legs:
        g = lambda k, j: res[(name, k)][j]
        M1 = g("TEST 2006-26", 0) > 0 and g("TEST A 2006-15", 0) > 0 and g("TEST B 2016-26", 0) > 0
        M2 = all(g(k, 1) > 0 for k in ("TRAIN 1986-2005", "TEST 2006-26", "TEST A 2006-15", "TEST B 2016-26"))
        M3 = g("NDX", 0) > 0 and sum(g(k, 0) > 0 for k in ("DAX", "FTSE", "N225")) >= 2
        print(f"{name}: M1 money {M1} | M2 specific {M2} | M3 confirm {M3}")
if __name__ == "__main__": main()
