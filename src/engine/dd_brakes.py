"""Doc 290: drawdown brakes on the small stack (NM + ONF, each 0.7x = one IG minimum stake at the £384 pot), 2016 - Nov 2026.
Pre-declared brakes, each decided only with information up to the previous close:
  A  equity-curve stop: stand aside after the stack is 5% below its high, resume when the SHADOW (untraded) curve makes a new high
  B  half size while the stack is more than 5% below its high
  C  stand aside the day after a QQQ daily move bigger than 3%
  D  half size when QQQ's 20-day realised vol is above twice its 1-year median"""
import math, numpy as np, pandas as pd
X = pd.read_csv("runs/research/combined_book_daily.csv", index_col=0, parse_dates=True)
r = 0.7 * X.NM + 0.7 * X.ONF
q = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0, parse_dates=True, usecols=[0, 4]); q.index = pd.to_datetime(q.index, utc=True)
qd = q.close.tz_convert("America/New_York").between_time("09:30", "15:59").resample("1D").last().dropna(); qd.index = qd.index.tz_localize(None)
qr = qd.pct_change().reindex(r.index).fillna(0); vol = qr.rolling(20).std(); medv = vol.rolling(250, min_periods=120).median()
def st(x, lab):
    e = (1 + x).cumprod(); yrs = (x.index[-1] - x.index[0]).days / 365.25; dd = (e / e.cummax() - 1)
    yr = x.groupby(x.index.year).apply(lambda v: (1 + v).prod() - 1)
    print(f"{lab:48s} CAGR {e.iloc[-1]**(1/yrs)-1:+.1%}  Sharpe {x.mean()/x.std()*math.sqrt(252):.2f}  maxDD {dd.min():.1%}  worst year {yr.min():+.1%}  days >5% under water {(dd < -0.05).mean():.0%}")
st(r, "Stack as is (NM 0.7 + ONF 0.7)")
shadow = (1 + r).cumprod(); sdd = shadow / shadow.cummax() - 1
out = False; a = []
for i in range(len(r)):
    if i > 0:
        if not out and sdd.iloc[i - 1] < -0.05: out = True
        elif out and sdd.iloc[i - 1] >= 0: out = False
    a.append(0.0 if out else r.iloc[i])
st(pd.Series(a, index=r.index), "A  stand aside after -5% until a new high")
st(r * np.where(sdd.shift(1).fillna(0) < -0.05, 0.5, 1.0), "B  half size while more than 5% under water")
st(r * np.where(qr.abs().shift(1).fillna(0) > 0.03, 0.0, 1.0), "C  stand aside the day after a 3%+ QQQ move")
st(r * np.where((vol > 2 * medv).shift(1).fillna(False), 0.5, 1.0), "D  half size when QQQ vol is above 2x normal")
