"""Doc 366 - LEVERAGED-ETF CLOSING REBALANCE (new idea, 9 Dec 2026; not in docs 1-365; not a copy-the-disclosures test).
WHERE IT CAME FROM / WHY: leveraged and inverse index ETFs (TQQQ, SQQQ, QLD, SPXL, SPXU, SSO ...) must end each day holding L x their NAV in index exposure. After a day when the index
rose r, a 3x long fund must BUY L(L-1) x AUM x r of index exposure before the close (a 3x short fund must also buy after an up day, 3x long sells after a down day: all of them push the
same way, with the day's direction). The size is fixed by arithmetic, is not information, is concentrated in the last 30 minutes (funds trade to the close), and grows with the day's move and with AUM.
Published: Cheng & Madhavan 2009, Shum/Hejazi/Haryanto/Rodier 2016, Bogousslavsky 2021 (rebalancing and last-half-hour momentum). Not tested in this project: doc 315 was the OVERNIGHT signal from last-half-hour imbalance, doc 318 an unconditional time-of-day scan.
RULE (every setting fixed here): day return r = price at 15:30 New York (close of the 15:25 bar; close of the 15:29 1-min bar for Dukascopy) / previous regular-session close (15:55 bar close; 15:59 1-min close) - 1.
If |r| >= k go WITH the sign of r at that price, exit at the 16:00 close (close of the 15:55 bar / 15:59 1-min bar). Signal ends at the entry price: no look-ahead. Days without all three prices (early closes, gaps) skipped.
Tiers k = 0.5%, 1.0%, 1.5% (all reported; PRIMARY k = 1.0% fixed now from the mechanism: the flow scales with r). Cost: 1.5bp round trip (index CFD, as doc 318); stress 3x = 4.5bp. 30-minute hold: no funding.
DATA: Alpaca 5-min QQQ, SPY (2021-Nov 2026): TRAIN 2021-23, TEST 2024-Nov 2026. CONFIRMATION (unseen markets/years, tradeable on IG): Dukascopy 1-min USATECHIDXUSD, USA500IDXUSD 2020-Nov 2026 (bid-only; window is mid-session so no reopen artefact), 2020 is unseen by Alpaca.
PLACEBOS: same rule at 14:30->15:00 and 11:00->11:30 conditioned on the return to that time (no rebalancing flow then): should show far less.
PASS MARKS (fixed now): M1 MONEY: net mean > 0 in TRAIN and in TEST at the primary tier on QQQ, and positive in >= 2 of the 3 TEST years. M2 EVIDENCE: TEST net t >= 2.0, or TEST net > 0 on SPY and on BOTH Dukascopy indices at the primary tier.
M3 DOSE: TEST gross mean at 1.5% >= 1.0% >= 0.5% (flow scales with r). M4 PLACEBO: both placebo windows' mean gross < half of the real window's. PASS (to demo) = M1 and M2 and M3 and M4. Money (M1) alone with a failed mark = PAPER TRACKING, not closed.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
NY = "America/New_York"; COST = 1.5; TIERS = [0.5, 1.0, 1.5]; PRIM = 1.0; SPLIT = "2024-01-01"

def load(path, bar):                                   # returns frame indexed by NY day with columns: prev, p_sig(t), p_exit for a list of (sig, exit) windows
    d = pd.read_csv(path, usecols=["ts", "close"]); d["ts"] = pd.to_datetime(d.ts, utc=True).dt.tz_convert(NY); d = d.drop_duplicates("ts").set_index("ts").sort_index().close
    d = d[(d.index.dayofweek < 5)]
    return d

def day_table(c, bar, wins):
    """c: close series NY index. bar: minutes per bar. For a window (s,e) 'HH:MM' = price at time s (close of bar ending s) and at e: close of the bar ending at e."""
    off = pd.Timedelta(minutes=bar)
    cc = c.copy(); cc.index = cc.index + off                 # index now = bar END time; value = price at that time
    day = cc.index.normalize(); out = {}
    cl = cc[(cc.index.hour == 16) & (cc.index.minute == 0)]; cl.index = cl.index.normalize()    # regular close 16:00
    op = {}
    res = pd.DataFrame(index=cl.index); res["close"] = cl
    res["prev"] = res.close.shift(1)
    # reject non-consecutive trading days only via presence of 16:00 price (prev = previous available trading day)
    for name, (s, e) in wins.items():
        hs, ms = map(int, s.split(":")); he, me = map(int, e.split(":"))
        ps = cc[(cc.index.hour == hs) & (cc.index.minute == ms)]; ps.index = ps.index.normalize()
        pe = cc[(cc.index.hour == he) & (cc.index.minute == me)]; pe.index = pe.index.normalize()
        res["ps_" + name] = ps; res["pe_" + name] = pe
    return res

def trades(res, name, k, cost=COST, ref="prev"):
    """r: return to signal time from the reference (prev close). Placebo windows use the same reference (return since the previous close)."""
    r = (res["ps_" + name] / res[ref] - 1) * 100; fwd = (res["pe_" + name] / res["ps_" + name] - 1) * 1e4
    m = r.abs() >= k; m &= r.notna() & fwd.notna()
    T = pd.DataFrame({"r": r[m], "gross": np.sign(r[m]) * fwd[m]}); T["net"] = T.gross - cost; return T

def summ(T, lab):
    if len(T) == 0: return f"{lab}: n 0"
    t = T.net.mean() / T.net.std() * np.sqrt(len(T)) if len(T) > 2 and T.net.std() > 0 else np.nan
    return f"{lab}: n {len(T):4d} gross {T.gross.mean():+6.2f} net {T.net.mean():+6.2f}bp t(net) {t:5.2f} hit {np.mean(T.gross > 0):.0%} worst {T.net.min():+.0f}bp"

WINS = {"real": ("15:30", "16:00"), "p1430": ("14:30", "15:00"), "p1100": ("11:00", "11:30")}
RES = {}
for nm, path, bar in [("QQQ", "data_alpaca/QQQ_5m.csv.gz", 5), ("SPY", "data_alpaca/SPY_5m.csv.gz", 5)]:
    RES[nm] = day_table(load(path, bar), bar, WINS)
import glob
for nm in ["USATECHIDXUSD", "USA500IDXUSD"]:
    fs = [f"data_dukas/{nm}_1m.csv.gz", f"data_dukas/{nm}_fill_1m.csv.gz"]
    d = pd.concat([load(f, 1) for f in fs]); d = d[~d.index.duplicated()].sort_index()
    RES[nm] = day_table(d, 1, WINS)
# keep only calendar-consecutive-ish trading days: require prev within 5 calendar days
for nm, R in RES.items():
    gap = pd.Series(R.index, index=R.index).diff().dt.days; R.loc[gap > 5, "prev"] = np.nan; RES[nm] = R
allT = []
for nm, R in RES.items():
    lo = "2021-01-01" if nm in ("QQQ", "SPY") else "2020-01-01"; R = R[R.index >= lo]
    print(f"\n===== {nm} ({R.index.min().date()} - {R.index.max().date()}, {R.ps_real.notna().sum()} days with real-window prices) =====")
    for k in [0.0] + TIERS:
        T = trades(R, "real", k); tr, te = T[T.index < SPLIT], T[T.index >= SPLIT]
        print(f"k={k:3.1f}%  " + summ(tr, "TRAIN") + "\n         " + summ(te, "TEST ") + "   | by TEST year net: " + str({y: round(g.net.mean(), 1) for y, g in te.groupby(te.index.year)}))
    T = trades(R, "real", PRIM); te = T[T.index >= SPLIT]
    print("  primary TEST legs: long-after-up " + summ(te[te.r > 0], "") + " | short-after-down " + summ(te[te.r < 0], ""))
    print("  primary by year net:", {y: (len(g), round(g.net.mean(), 1)) for y, g in T.groupby(T.index.year)})
    print("  stress 3x cost TEST primary:", summ(trades(R, "real", PRIM, cost=3 * COST).loc[lambda x: x.index >= SPLIT], ""))
    for p in ["p1430", "p1100"]:
        for k in [PRIM]:
            Tp = trades(R, p, k); print(f"  placebo {p} k={k}: " + summ(Tp[Tp.index >= SPLIT], "TEST") + " | " + summ(Tp[Tp.index < SPLIT], "TRAIN"))
    T["mkt"] = nm; allT.append(trades(R, "real", PRIM).assign(mkt=nm))
A = pd.concat(allT); A = A.reset_index().rename(columns={"index": "day"})
A["t0"] = pd.to_datetime(A.iloc[:, 0]).dt.tz_localize(NY) + pd.Timedelta(hours=15, minutes=30); A["t1"] = A.t0 + pd.Timedelta(minutes=30); A["bp"] = A.net
import os; os.makedirs("runs/research/lev366", exist_ok=True); A.to_csv("runs/research/lev366/trades_primary.csv", index=False)
for nm in RES:
    A[A.mkt == nm][["t0", "t1", "bp"]].to_csv(f"runs/research/lev366/trades_{nm}.csv", index=False)
print("\nsaved trade lists")
