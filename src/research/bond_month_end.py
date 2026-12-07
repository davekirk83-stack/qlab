"""Doc 364B — BOND INDEX MONTH-END EXTENSION (new idea, 7 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: trillions of dollars of bond funds track the Bloomberg US Aggregate / Treasury indices. At each month end the index re-sets: bonds issued during the
month enter the index and its duration extends, so tracking funds must buy the new issues and extend duration at the month-end close ('month-end extension',
a known desk trade). A dated, price-insensitive bid for Treasuries on the last trading day(s) of the month. Prediction: Treasuries earn more on the last
trading day than on an ordinary day.
ACCOUNT: IG spread bet on the US 10-year T-note future (or T-bond), in and out in one day, 12 trades a year.
RULES (nothing tuned):
 Series: data_daily/TNOTE.csv (10-year T-note future continuous). Roll-contaminated months (Feb, May, Aug, Nov: the front contract changes near month end) are
 EXCLUDED from the primary test; all months shown as a secondary.
 W1 = return close(last trading day-1) -> close(last trading day of the month) = the last day's return. Long. Cost 1.5bp round trip (assumed, not IG-checked).
 TRAIN 2000-2012 (shown), TEST 2013-Nov 2026 (verdict), TEST halves 2013-19 / 2020-26.
 CONFIRMATION: IEF and TLT ETFs (data_alpaca, 2016-2026, all months) same W1.
 PLACEBO / TILT CONTROL: mean return by trading-day position in the month (position 1..N from the start and also counted from the end, -1 = last).
 W1 is position -1 from the end; rank it among positions -1..-21 (same month, from the end).
PASS MARKS:
 M1 MONEY: W1 net of cost mean > 0 on TEST (primary months) and in both TEST halves.
 M2 SPECIFIC: W1 mean on TEST is in the top 3 of the 21 end-of-month positions (-1..-21), TRAIN W1 mean > 0, and IEF and TLT W1 means > 0.
 M3 PROOF (reported only): per-month t >= 2 (about 120 test months).
 Verdict: M1+M2 -> demo/paper candidate; M1 only -> IN TESTING; M1 fails -> closed."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.00015
def load_tnote():
    x = pd.read_csv("data_daily/TNOTE.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); c = x.close[~x.index.duplicated(keep="last")]; return c[c.index < "2026-12-01"]
def load_etf(s):
    x = pd.read_csv(f"data_alpaca/{s}_1day.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); c = x["close"]; return c[~c.index.duplicated(keep="last")]
def by_pos(c, lo, hi, skip=()):
    r = c.pct_change().dropna(); r = r[(r.index >= lo) & (r.index <= hi)]
    df = pd.DataFrame({"r": r}); df["ym"] = r.index.to_period("M"); df["mo"] = r.index.month
    df["pos_end"] = -(df.groupby("ym").cumcount(ascending=False) + 1)
    if skip: df = df[~df.mo.isin(skip)]
    return df
def report(df, label):
    g = df.groupby("pos_end").r.agg(["mean", "count"]); w1 = df[df.pos_end == -1].r
    ends = g.loc[-21:-1, "mean"]; rank = int((ends > ends.loc[-1]).sum()) + 1
    t = w1.mean() / (w1.std(ddof=1) / np.sqrt(len(w1)))
    print(f"{label:34s} n {len(w1):3d} | W1 gross {w1.mean()*1e4:+6.2f}bp net {(w1.mean()-COST)*1e4:+6.2f}bp hit {np.mean(w1>COST)*100:3.0f}% t {t:+.2f} | other-day mean {df[df.pos_end<-1].r.mean()*1e4:+5.2f}bp | W1 rank {rank}/21 among end positions | worst {w1.min()*1e4:+6.1f}bp")
    return w1
if __name__ == "__main__":
    c = load_tnote(); SK = (2, 5, 8, 11)
    report(by_pos(c, "2000-01-01", "2012-12-31", SK), "TNOTE TRAIN 2000-12 excl roll mo")
    report(by_pos(c, "2013-01-01", "2026-12-01", SK), "TNOTE TEST 2013-26 excl roll mo")
    report(by_pos(c, "2013-01-01", "2019-12-31", SK), "TNOTE TEST A 2013-19")
    report(by_pos(c, "2020-01-01", "2026-12-01", SK), "TNOTE TEST B 2020-26")
    report(by_pos(c, "2013-01-01", "2026-12-01"), "TNOTE TEST 2013-26 ALL months")
    report(by_pos(c, "2000-01-01", "2012-12-31"), "TNOTE TRAIN ALL months")
    for s in ("IEF", "TLT"): report(by_pos(load_etf(s), "2016-01-01", "2026-12-01"), f"{s} 2016-26 all months")
    df = by_pos(c, "2013-01-01", "2026-12-01", SK); g = df.groupby("pos_end").r.mean().loc[-21:-1] * 1e4; print("TEST mean bp by position from end (-21..-1):", " ".join(f"{p}:{v:+.1f}" for p, v in g.items()))
