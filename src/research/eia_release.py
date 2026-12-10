"""Doc 367A - EIA WEEKLY CRUDE-INVENTORY RELEASE: does the first-5-minute reaction continue or reverse? (10 Dec 2026; new idea, not a disclosure copy test; IG spread bet on US Crude / Brent)
WHERE IT CAME FROM / WHY: every Wednesday at 10:30 New York the EIA publishes US crude stocks. The number is public at one fixed second, so the surprise lands as a single shock: algos trade the headline, the book is thin for
a minute or two, and the slower holders (refiners, funds that work orders in clips, spread-bet traders) take longer to act. Two competing mechanisms, both registered: CONTINUATION (information digested slowly, orders worked
in clips: the 5-minute move is a fair share of the day's repricing) and FADE (thin-book overshoot). Nobody forced to trade here except the delivery-date arithmetic of refiners; it is a calendar event with a measurable shock, not a scan.
Not in docs 1-366 (doc 355/364/365/366 'Next' lists name EIA as untried; docs 205/211/317 covered CPI / scheduled-news days only).
RULE (every setting fixed here):
 - Release days: Wednesdays 2020-01-01..2026-11-27 EXCLUDING any week in which a US federal holiday falls on Mon, Tue or Wed (EIA delays those weeks; pandas USFederalHolidayCalendar). Other EIA delays are not known: that noise lowers the effect.
 - NY clock (ts in the Dukascopy files is UTC). P0 = close of the 10:29 bar (price at 10:30:00, before the number). P1 = close of the 10:34 bar (price at 10:35:00). r1 = P1/P0 - 1 in bp. Signal ends at the entry price: no look-ahead.
 - Trade: at P1 go with sign(r1) (CONTINUATION, primary) if |r1| >= k; exit at close of the 11:29 bar (price at 11:30:00) = PRIMARY exit; also report exit 11:00 (close of 10:59 bar). FADE = the opposite sign, reported as the mirror.
 - Missing bar at any of the needed times: skip the day. Bid-only data (doc 315/318 caveat). No funding (under 1 hour).
 - Tiers k: 0 (all), P50 and P75 of |r1| over TRAIN release days (set from TRAIN signal size only, not from returns). PRIMARY = P50.
 - Cost: 4bp round trip assumed (IG crude spread about 0.03 dollars on 80; NOT verified from the IG feed); stress 3x = 12bp.
 - Markets: PRIMARY US Crude (LIGHTCMDUSD), CONFIRMATION Brent (BRENTCMDUSD). TRAIN 2020-2023, TEST 2024-Nov 2026.
 - PLACEBO: same rule, same k in bp, on Mon/Tue/Thu/Fri (non-holiday weeks) at the same 10:30 clock.
PASS MARKS (fixed now): M1 MONEY: primary-tier net mean > 0 in TRAIN and in TEST on US Crude, and positive in >= 2 of the 3 TEST years (24/25/26). M2 EVIDENCE: TEST net t >= 2.0, or TEST net > 0 on BOTH US Crude and Brent.
M3 DOSE: TEST gross at P75 >= P50 >= all. M4 PLACEBO: placebo-day TEST gross < half the Wednesday TEST gross. PASS (to demo) = M1 and M2 and M3 and M4. M1 alone = PAPER TRACKING, not closed. The mirror (FADE) is judged by the same marks if CONTINUATION loses money.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, os
from pandas.tseries.holiday import USFederalHolidayCalendar
NY = "America/New_York"; COST = 4.0; SPLIT = "2024-01-01"

def load(name):
    d = pd.concat([pd.read_csv(f"data_dukas/{name}{s}_1m.csv.gz", usecols=["ts", "close"]) for s in ("", "_fill")])
    d["ts"] = pd.to_datetime(d.ts, utc=True).dt.tz_convert(NY); d = d.drop_duplicates("ts").set_index("ts").sort_index().close
    return d

hol = set(USFederalHolidayCalendar().holidays("2019-12-01", "2026-12-31").date)
def release_week_ok(day):
    mon = day - pd.Timedelta(days=day.dayofweek)
    return not any((mon + pd.Timedelta(days=i)).date() in hol for i in range(0, 3 + 0)) and day.date() not in hol

def table(c, days):
    rows = []
    for dy in days:
        def px(h, m):                                    # price at h:m = close of bar stamped h:(m-1)
            t = dy.tz_localize(NY) + pd.Timedelta(hours=h, minutes=m - 1) if dy.tzinfo is None else dy + pd.Timedelta(hours=h, minutes=m - 1)
            return c.get(t, np.nan)
        rows.append((dy, px(10, 30), px(10, 35), px(11, 0), px(11, 30)))
    T = pd.DataFrame(rows, columns=["day", "p0", "p1", "pa", "pb"]).set_index("day")
    T["r1"] = (T.p1 / T.p0 - 1) * 1e4; T["fa"] = (T.pa / T.p1 - 1) * 1e4; T["fb"] = (T.pb / T.p1 - 1) * 1e4
    return T.dropna()

def trades(T, k, ex="fb", sign=1, cost=COST):
    m = T[T.r1.abs() >= k]; g = sign * np.sign(m.r1) * m[ex]; return pd.DataFrame({"gross": g, "net": g - cost, "r1": m.r1})

def summ(X, lab):
    if len(X) < 3: return f"{lab}: n {len(X)}"
    t = X.net.mean() / X.net.std() * np.sqrt(len(X)); return f"{lab}: n {len(X):3d} gross {X.gross.mean():+6.1f} net {X.net.mean():+6.1f}bp t {t:5.2f} hit {np.mean(X.gross > 0):.0%} worst {X.net.min():+.0f}"

if __name__ == "__main__":
    allw = pd.date_range("2020-01-01", "2026-11-27", freq="D", tz=None)
    wed = [d for d in allw if d.dayofweek == 2 and release_week_ok(d)]
    oth = [d for d in allw if d.dayofweek in (0, 1, 3, 4) and release_week_ok(d)]
    OUT = []
    for mk in ["LIGHTCMDUSD", "BRENTCMDUSD"]:
        c = load(mk); W = table(c, wed); P = table(c, oth)
        tr = W[W.index < SPLIT]; ks = {"all": 0.0, "P50": tr.r1.abs().quantile(.5), "P75": tr.r1.abs().quantile(.75)}
        print(f"\n===== {mk}: Wednesdays {len(W)} usable of {len(wed)} (TRAIN {len(tr)}), placebo days {len(P)}; k(bp): " + str({a: round(b, 1) for a, b in ks.items()}) + " =====")
        for sg, nm in [(1, "CONTINUATION"), (-1, "FADE")]:
            for ex in ["fb", "fa"]:
                print(f" -- {nm}, exit {'11:30' if ex == 'fb' else '11:00'}")
                for kn, k in ks.items():
                    X = trades(W, k, ex, sg); a, b = X[X.index < SPLIT], X[X.index >= SPLIT]
                    print(f"   k={kn:3s} " + summ(a, "TRAIN") + " | " + summ(b, "TEST ") + " | TEST by yr: " + str({y: round(g.net.mean(), 1) for y, g in b.groupby(b.index.year)}))
                    if ex == "fb" and kn == "P50":
                        Xp = trades(P, k, ex, sg); print("   placebo (Mon/Tue/Thu/Fri 10:30): " + summ(Xp[Xp.index < SPLIT], "TRAIN") + " | " + summ(Xp[Xp.index >= SPLIT], "TEST "))
                        print("   stress 3x cost TEST: " + summ(trades(W, k, ex, sg, 3 * COST).loc[lambda x: x.index >= SPLIT], ""))
                        if sg == 1: print("   legs TEST: after up " + summ(b[b.r1 > 0], "") + " | after down " + summ(b[b.r1 < 0], ""))
                        o = X.reset_index(); o["t0"] = (o.day.dt.tz_localize(NY) if o.day.dt.tz is None else o.day) + pd.Timedelta(hours=10, minutes=35); o["t1"] = o.t0 + pd.Timedelta(minutes=55); o["bp"] = o.net; o["mkt"] = mk; o["dir"] = nm
                        OUT.append(o)
    os.makedirs("runs/research/eia367", exist_ok=True); pd.concat(OUT).to_csv("runs/research/eia367/trades_primary.csv", index=False)
