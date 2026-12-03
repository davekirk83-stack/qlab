"""Doc 306: published daily index strategies copied as written (Connors / Alvarez / QuantifiedStrategies), US Tech 100, US500, Germany 40,
FTSE 100, daily 2000-Nov 2026 (data_daily). IG costs: spread 1bp round trip (US Tech 100 0.87bp, US500 1.2bp), funding 1.9bp per night held.
Signals at the close, filled at that close (as the books trade: entries just before the cash close). Train 2000-2015, hold-out 2016-2026."""
import numpy as np, pandas as pd
SPREAD = 1e-4; FUND = 1.9e-4
def rsi(c, n):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / v)
def trades(c, entry, exitf):
    """entry: bool Series (enter at close i); exitf(i, j) -> bool exit at close j."""
    out = []; i = 0; n = len(c); E = entry.values
    while i < n - 1:
        if E[i]:
            j = i + 1
            while j < n - 1 and not exitf(i, j): j += 1
            out.append((c.index[i], c.index[j], c.iloc[j] / c.iloc[i] - 1 - SPREAD - FUND * (j - i), j - i)); i = j + 1
        else: i += 1
    return pd.DataFrame(out, columns=["t0", "t1", "r", "days"])
def strategies(d):
    c, h, l = d.close, d.high, d.low; ma200 = c.rolling(200).mean(); ma5 = c.rolling(5).mean(); r2 = rsi(c, 2); up = c > ma200
    S = {}
    # Double 7s (Connors & Alvarez, Short Term Trading Strategies That Work): above 200d, close at 7-day low -> buy; exit close at 7-day high
    lo7 = c == c.rolling(7).min(); hi7 = c.rolling(7).max()
    S["Double 7s"] = (up & lo7, lambda i, j: c.iloc[j] >= hi7.iloc[j])
    # Cumulative RSI (Connors): above 200d, RSI2 summed over 2 days < 35 -> buy; exit RSI2 > 65
    cr = r2 + r2.shift(1)
    S["Cumulative RSI2"] = (up & (cr < 35), lambda i, j: r2.iloc[j] > 65)
    # 3-day high/low (Connors): above 200d, below 5d MA, 3 days of lower highs and lower lows -> buy; exit close above 5d MA
    lhll = (h < h.shift(1)) & (h.shift(1) < h.shift(2)) & (h.shift(2) < h.shift(3)) & (l < l.shift(1)) & (l.shift(1) < l.shift(2)) & (l.shift(2) < l.shift(3))
    S["3-Day High/Low"] = (up & (c < ma5) & lhll, lambda i, j: c.iloc[j] > ma5.iloc[j])
    # R3 (Connors): above 200d, RSI2 down 3 days running from below 60, today < 10 -> buy; exit RSI2 > 70
    r3 = (r2 < r2.shift(1)) & (r2.shift(1) < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)
    S["R3"] = (up & r3, lambda i, j: r2.iloc[j] > 70)
    # IBS (QuantifiedStrategies / Pagonidis): IBS < 0.2 -> buy at close; exit next close with IBS > 0.8 or after 5 days... as published: exit next day close > yesterday high
    ibs = (c - l) / (h - l)
    S["IBS < 0.2"] = (ibs < 0.2, lambda i, j: c.iloc[j] > h.iloc[j - 1] or j - i >= 5)
    # Turnaround Tuesday (QuantifiedStrategies): Monday close below Friday close -> buy Monday close, sell Tuesday close
    mon_dn = (pd.Series(c.index.dayofweek, index=c.index) == 0) & (c < c.shift(1))
    S["Turnaround Tuesday"] = (mon_dn, lambda i, j: True)
    return S
mk = {"US Tech 100": "NDX", "US500": "SPX", "Germany 40": "DAX", "FTSE 100": "FTSE"}
rows = []
for name, f in mk.items():
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); d = d[d.high > d.low]
    for s, (e, x) in strategies(d).items():
        t = trades(d.close, e.fillna(False), x)
        yrs = (d.index[-1] - d.index[200]).days / 365.25
        def st(tt, yy):
            if len(tt) < 5: return (len(tt), np.nan, np.nan, np.nan)
            ann = tt.r.sum() / yy; tstat = tt.r.mean() / tt.r.std() * np.sqrt(len(tt)); return (len(tt), round(tt.r.mean() * 100, 3), round(ann * 100, 1), round(tstat, 2))
        a = st(t, yrs); tr = st(t[t.t0 < "2016-01-01"], 15.0); ho = st(t[t.t0 >= "2016-01-01"], yrs - 15.0)
        yr = t.groupby(t.t0.dt.year).r.sum(); pos = (yr > 0).mean()
        rows.append(dict(strategy=s, market=name, n=a[0], pct_trade=a[1], pct_yr=a[2], t=a[3], train_pct=tr[1], train_t=tr[3], hold_pct=ho[1], hold_n=ho[0], hold_t=ho[3], years_pos=f"{pos*100:.0f}%", win=round((t.r > 0).mean() * 100, 1), days=round(t.days.mean(), 1)))
R = pd.DataFrame(rows); pd.set_option("display.width", 250); print(R.to_string(index=False))
R.to_csv("runs/research/published_daily_index.csv", index=False)
