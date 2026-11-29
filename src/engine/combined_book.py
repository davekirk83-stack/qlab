"""Doc 289: combined book in GBP at the £500 pot (and at larger pots), 2016 - Nov 2026, clean Alpaca SIP data, IG costs.
Streams (each at 100% of book equity in notional when in a trade). Checker 29 Nov: with ORB (own cap 4x) the book peaks at 6x and breaks the 5x cap; ex ORB it peaks at 2x:
  NM   noise-area intraday momentum, US Tech 100 (QQQ 5-min, TWAP, 2.5-pt spread)               - engine
  ORB  5-min opening range breakout, US Tech 100 (QQQ 1-min, 2.5-pt spread), 1% risk, 4x cap     - engine (own sizing)
  S3   US500 dip: buy the cash close when RSI(2) of closes < 10, sell at the first close above the 5-day mean (max 10 days);
       IG spread 1.2 bp round trip + 1.9 bp funding per night                                    - daily
  ONF  US Tech 100 overnight after an RSI(2) < 10 close: buy the close, sell the next open; 0.87 bp + 1.9 bp/night - daily
Each stream's daily return (as a fraction of book equity) is summed; the book compounds daily."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, "strategies"))
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; from orb import ORB
import exchange_calendars as xc
def load(s):
    x = pd.read_csv(f"data_alpaca/{s}_1m.csv.gz", index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True); return x
def daily(x):
    sch = xc.get_calendar("XNYS").schedule.loc[str(x.index[0].date()):str(x.index[-1].date())]
    ts = x.index.values.astype("datetime64[ns]"); so = sch.open.values.astype("datetime64[ns]"); sc = sch.close.values.astype("datetime64[ns]")
    k = np.searchsorted(so, ts, side="right") - 1; kk = np.clip(k, 0, len(so) - 1); ins = (k >= 0) & (ts >= so[kk]) & (ts < sc[kk])
    r = x[ins].copy(); r["d"] = sch.index[kk[ins]]
    return r.groupby("d").agg(o=("open", "first"), c=("close", "last"))
def rsi2(c):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean(); return 100 - 100 / (1 + u / dn)
def curve_ret(R):
    d = R["curve"].resample("1D").last().dropna(); d.index = d.index.tz_localize(None).normalize(); return d.pct_change().fillna(0)
def s3_stream(D, spread_bp=1.2, fund=1.9):
    r = pd.Series(0.0, index=D.index); c = D.c.values; ma = D.c.rolling(5).mean().values; rs = rsi2(D.c).values; i = 0; n = 0
    while i < len(D) - 1:
        if rs[i] < 10:
            j = i + 1
            while True:
                nights = (D.index[j] - D.index[j - 1]).days
                r.iloc[j] += c[j] / c[j - 1] - 1 - fund * nights / 1e4
                if c[j] > ma[j] or j - i >= 10 or j == len(D) - 1: break
                j += 1
            r.iloc[i + 1] -= spread_bp / 1e4; n += 1; i = j + 1
        else: i += 1
    return r, n
def onf_stream(D, spread_bp=0.87, fund=1.9):
    r = pd.Series(0.0, index=D.index); rs = rsi2(D.c); n = 0
    for i in range(len(D) - 1):
        if rs.iloc[i] < 10:
            nights = (D.index[i + 1] - D.index[i]).days
            r.iloc[i + 1] += D.o.iloc[i + 1] / D.c.iloc[i] - 1 - (spread_bp + fund * nights) / 1e4; n += 1
    return r, n
def summ(r, lab, pot=500.0):
    r = r.fillna(0); eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25
    cagr = eq.iloc[-1] ** (1 / yrs) - 1; sh = r.mean() / r.std() * math.sqrt(252) if r.std() > 0 else math.nan; dd = (eq / eq.cummax() - 1).min()
    yr = r.groupby(r.index.year).apply(lambda v: (1 + v).prod() - 1); post = r[r.index >= "2024-05-01"]
    mo = r.groupby(r.index.to_period("M")).sum(); tm = mo.mean() / mo.std() * math.sqrt(len(mo))
    return dict(stream=lab, cagr=f"{cagr:+.1%}", sharpe=round(sh, 2), max_dd=f"{dd:.1%}", t_month=round(tm, 2), years_pos=f"{(yr>0).sum()}/{len(yr)}",
                worst_year=f"{yr.min():+.1%}", post_pub_sharpe=round(post.mean() / post.std() * math.sqrt(252), 2) if post.std() > 0 else math.nan,
                gbp_yr_at_500=round(pot * cagr, 0), gbp_yr_at_5000=round(5000 * cagr, 0))
if __name__ == "__main__":
    q = load("QQQ"); s = load("SPY"); Dq, Ds = daily(q), daily(s)
    q5 = q.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(subset=["open"])
    NM = curve_ret(Engine(q5.assign(vol=1.0), Instrument("NQ", "XNYS", spread_bp=0.87), NoiseMomo(precompute(q), stop="vwap", sizing="base"), 100000, 4.0).run())
    ORBr = curve_ret(Engine(q, Instrument("NQ", "XNYS", spread_bp=0.87), ORB(5, 10.0, 0.01, 1), 100000, 4.0).run())
    S3, n3 = s3_stream(Ds); ONF, n4 = onf_stream(Dq)
    S3.index = pd.DatetimeIndex(S3.index).tz_localize(None); ONF.index = pd.DatetimeIndex(ONF.index).tz_localize(None)
    X = pd.concat(dict(NM=NM, ORB=ORBr, S3=S3, ONF=ONF), axis=1).fillna(0); X = X[X.index >= "2016-02-01"]
    rows = [summ(X[k], k) for k in X] + [summ(X.sum(axis=1), "BOOK (all four)"), summ(X[["NM", "S3", "ONF"]].sum(axis=1), "BOOK ex ORB"),
            summ(X[["NM", "S3"]].sum(axis=1), "BOOK NM + S3")]
    pd.set_option("display.width", 250); out = pd.DataFrame(rows); print(out.to_string(index=False)); print("S3 trades", n3, "ONF trades", n4)
    print("correlation of daily returns:\n", X.corr().round(2)); out.to_csv("runs/research/combined_book.csv", index=False); X.to_csv("runs/research/combined_book_daily.csv")
