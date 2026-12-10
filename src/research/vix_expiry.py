"""Doc 367B - VIX-EXPIRY WEDNESDAY: opening-print distortion in the S&P 500 fades (10 Dec 2026; new idea; IG spread bet on US 500 / US Tech 100 / Wall Street)
WHERE IT CAME FROM / WHY: VIX futures and options settle (SOQ) on the opening prices of SPX options on the expiry Wednesday morning. Holders of very large VIX positions and the dealers hedging them have a fixed incentive and a fixed time:
the 9:30 opening print. Published (Griffin & Shams 2018, 'Manipulation in the VIX?') find unusual moves in SPX options at the SOQ. If the opening move on those mornings is partly a forced, non-informational flow, it should give back.
Distinct from doc 193 (monthly equity-option expiry Friday pin) and 245 (SPX option spread, cancelled). Not a scan: one date set, one window.
VIX EXPIRY DATES (computed, ex-ante): the Wednesday 30 days before the third Friday of the NEXT calendar month; if that Friday is an exchange holiday (Juneteenth 2026-06-19 etc.) the Wednesday is 30 days before the Thursday before. Dates with no 09:30 bar in the data are skipped.
RULE (every setting fixed here): NY clock (Dukascopy ts is UTC). Gap-and-open move g = price at 09:35 (close of the 09:34 bar) / previous day's 15:59-bar close - 1, in bp. Entry at the 09:35 price: signal ends there, no look-ahead.
Trade: FADE the move (short if g > 0, long if g < 0) if |g| >= k; exit at 11:00 (close of the 10:59 bar). Also report exit 16:00 (close of the 15:59 bar). Missing bars: skip. No funding (intraday).
Tiers k = 0 (all), 10bp, 20bp; PRIMARY k = 0 (fixed now: only ~80 expiry days exist, so no thinning). Cost 1.5bp round trip index CFD (docs 318/366); stress 3x.
Markets: PRIMARY US 500 (USA500IDXUSD), CONFIRMATION US Tech 100 (USATECHIDXUSD) and Wall Street (USA30IDXUSD). TRAIN 2020-2023, TEST 2024-Nov 2026.
CONTROL: the same rule on ALL other Wednesdays (non-expiry) and on all other weekdays: the fade of the first-5-minute move is a known general effect, so the claim is the EXPIRY-DAY DIFFERENCE, not the level.
PASS MARKS (fixed now): M1 MONEY: primary net mean > 0 in TRAIN and TEST on US 500 and positive in >= 2 of 3 TEST years. M2 EVIDENCE: TEST net > 0 on all three markets, or TEST t >= 2.0 (with ~35 TEST events this is hard: failing M2 alone = PAPER TRACKING if M1 holds).
M3 CONTROL: expiry-day TEST gross mean exceeds the non-expiry-Wednesday TEST gross mean by >= 2bp on US 500. PASS (to demo) = M1 and M2 and M3. M1 and M3 without M2 = PAPER TRACKING.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, os
from pandas.tseries.holiday import USFederalHolidayCalendar
NY = "America/New_York"; COST = 1.5; SPLIT = "2024-01-01"

def load(name):
    import glob                                                       # some markets are stored one file per year (USA30IDXUSD_2020_1m...): glob them all
    fs = sorted(set(glob.glob(f"data_dukas/{name}_1m.csv.gz") + glob.glob(f"data_dukas/{name}_fill_1m.csv.gz") + glob.glob(f"data_dukas/{name}_20??_1m.csv.gz")))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "close"]) for f in fs])
    d["ts"] = pd.to_datetime(d.ts, utc=True).dt.tz_convert(NY); return d.drop_duplicates("ts").set_index("ts").sort_index().close

def vix_expiries(y0=2020, y1=2026):
    hol = set(USFederalHolidayCalendar().holidays("2019-01-01", "2027-12-31").date); out = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)                # next calendar month
            fr = [d for d in pd.date_range(f"{ny}-{nm:02d}-01", periods=31) if d.month == nm and d.dayofweek == 4][2]
            if fr.date() in hol: fr = fr - pd.Timedelta(days=1)
            out.append(fr - pd.Timedelta(days=30))
    return [d for d in out if "2020-01-01" <= str(d.date()) <= "2026-11-27"]

def table(c, days):
    rows = []
    for dy in days:
        z = dy.tz_localize(NY); prev = np.nan
        for back in range(1, 6):                                     # previous trading day's 15:59 bar close (within 5 days)
            v = c.get(z - pd.Timedelta(days=back) + pd.Timedelta(hours=15, minutes=59), np.nan)
            if v == v: prev = v; break
        g = lambda h, m: c.get(z + pd.Timedelta(hours=h, minutes=m), np.nan)
        rows.append((dy, prev, g(9, 34), g(10, 59), g(15, 59)))
    T = pd.DataFrame(rows, columns=["day", "prev", "p1", "pa", "pb"]).set_index("day").dropna()
    T["g"] = (T.p1 / T.prev - 1) * 1e4; T["fa"] = (T.pa / T.p1 - 1) * 1e4; T["fb"] = (T.pb / T.p1 - 1) * 1e4; return T

def trades(T, k, ex="fa", cost=COST):
    m = T[T.g.abs() >= k]; gr = -np.sign(m.g) * m[ex]; return pd.DataFrame({"gross": gr, "net": gr - cost, "g": m.g})

def summ(X, lab):
    if len(X) < 3: return f"{lab}: n {len(X)}"
    t = X.net.mean() / X.net.std() * np.sqrt(len(X)); return f"{lab}: n {len(X):3d} gross {X.gross.mean():+6.1f} net {X.net.mean():+6.1f}bp t {t:5.2f} hit {np.mean(X.gross > 0):.0%} worst {X.net.min():+.0f}"

if __name__ == "__main__":
    ex_days = vix_expiries(); exs = set(d.date() for d in ex_days)
    allw = pd.date_range("2020-01-01", "2026-11-27", freq="D")
    wed = [d for d in allw if d.dayofweek == 2 and d.date() not in exs]; oth = [d for d in allw if d.dayofweek in (0, 1, 3, 4)]
    print("VIX expiry dates computed:", len(ex_days), [str(d.date()) for d in ex_days[:4]], "...", [str(d.date()) for d in ex_days[-3:]])
    OUT = []
    for mk in ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD"]:
        c = load(mk); E = table(c, ex_days); W = table(c, wed); O = table(c, oth)
        print(f"\n===== {mk}: expiry days usable {len(E)} of {len(ex_days)} | other Wednesdays {len(W)} | other weekdays {len(O)} =====")
        for ex, en in [("fa", "exit 11:00"), ("fb", "exit 16:00")]:
            print(f" -- FADE, {en}")
            for k in [0, 10, 20]:
                X = trades(E, k, ex); a, b = X[X.index < SPLIT], X[X.index >= SPLIT]
                print(f"   k={k:2d}bp " + summ(a, "TRAIN") + " | " + summ(b, "TEST ") + " | TEST by yr: " + str({y: round(g.net.mean(), 1) for y, g in b.groupby(b.index.year)}))
            Xw = trades(W, 0, ex); Xo = trades(O, 0, ex)
            print("   control other Wednesdays: " + summ(Xw[Xw.index < SPLIT], "TRAIN") + " | " + summ(Xw[Xw.index >= SPLIT], "TEST "))
            print("   control other weekdays  : " + summ(Xo[Xo.index < SPLIT], "TRAIN") + " | " + summ(Xo[Xo.index >= SPLIT], "TEST "))
            if ex == "fa":
                X = trades(E, 0, ex); print("   stress 3x cost TEST: " + summ(trades(E, 0, ex, 3 * COST).loc[lambda x: x.index >= SPLIT], ""))
                o = X.reset_index(); o["t0"] = o.day.dt.tz_localize(NY) + pd.Timedelta(hours=9, minutes=35); o["t1"] = o.t0 + pd.Timedelta(minutes=85); o["bp"] = o.net; o["mkt"] = mk; OUT.append(o)
    os.makedirs("runs/research/vixexp367", exist_ok=True); pd.concat(OUT).to_csv("runs/research/vixexp367/trades_primary.csv", index=False)
