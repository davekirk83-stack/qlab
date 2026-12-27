"""Doc 478 - log-only ledger: every real IBS trade (demo and live) tagged with the volatility state at its entry.
State (fixed, as dip_vol_state.py): HIGH if ATR(20)/close at the entry close is above its own median of the previous 252 days, from data_daily.
Test on file: IBS made +0.34% a trade in HIGH against +0.15% in LOW (2010-26, three US indices, both halves). A stake of 1.5 units in HIGH and 0.5 in LOW made
more a year in both halves with a worst year 1.23x as deep. This ledger shows what that sizing would have done to the real trades. It changes no book.
First look at 40 real trades; promotion to a demo sizing rule, and anything on live, is DK's decision."""
import numpy as np, pandas as pd
LOCAL = {"US500": "SPX", "NQ": "NDX", "RUT": "RUT"}; rows = []
def state(m):
    d = pd.read_csv(f"data_daily/{m}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated()]
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); st = tr.rolling(20).mean() / d.close; return st > st.rolling(252).median().shift(1)
ST = {k: state(v) for k, v in LOCAL.items()}
for src in ("ig_daily_live", "ig_daily"):
    try: t = pd.read_csv(f"runs/{src}/trades.csv")
    except Exception: continue
    t = t[t.book.isin(["IBS", "IBS+"]) & t.market.isin(LOCAL)]
    for r in t.itertuples():
        s = ST[r.market]; e = pd.Timestamp(r.entered); s = s[s.index <= e]; hi = bool(s.iloc[-1]) if len(s) else None
        rows.append(dict(account="live" if "live" in src else "demo", closed=r.closed, book=r.book, market=r.market, entered=r.entered, pct=round(100 * (r.exit / r.entry - 1), 3), pnl_gbp=r.pnl_gbp, state="HIGH" if hi else "LOW", sized_pct=round(100 * (r.exit / r.entry - 1) * (1.5 if hi else 0.5), 3)))
L = pd.DataFrame(rows); L.to_csv("runs/research/ibs_vol_ledger.csv", index=False)
if len(L):
    g = L.groupby("state").pct.agg(["size", "mean", "sum"]).round(3); print(g.to_string()); print(f"{len(L)} real IBS rows of 40 for a first look; flat stake {L.pct.sum():+.2f}%, sized {L.sized_pct.sum():+.2f}%")
