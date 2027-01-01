"""Checker 548 step 2: independent rebuild of what the eu_open job deals on Germany 40 and FTSE, from data_daily, following src/ig_daily_books.py job_open:
 decisions on the last FINAL daily bar; RSI4 (RSI(4) < 25) and RSI4L (RSI(4) < 35) each hold ONE position per market; entry needs the market above its own
 200-day and the US 500 (last close before today) above its 200-day; exit at the open after RSI(4) > 55, or when 10 daily bars have passed since entry;
 3 ATR(20) stop from the entry (checked on daily lows; a stopped trade has no open-job exit).  TPS (loose form used live: RSI(2) < 30 on one close, rungs
 on each lower close up to 4, out RSI(2) > 70 / 30 days) is built the same way for contrast.  Output: one row per (market, date, book, action)."""
import pandas as pd, numpy as np
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def daily(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    d = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float).dropna()
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()))
    d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean(); d["r2"] = rsi(d.close, 2); d["r4"] = rsi(d.close, 4); return d
def build(stops=True):
    SP = daily("SPX"); spbear = SP.close < SP.ma200; rows = []
    for name, f in (("DAX", "DAX"), ("FTSE", "FTSE")):
        d = daily(f); idx = d.index
        for book, th in (("RSI4", 25.0), ("RSI4L", 35.0)):
            pos = None
            for i in range(201, len(d)):
                t = idx[i]; b = d.iloc[i - 1]; s = spbear[spbear.index < t]; bear = bool(len(s) and s.iloc[-1])
                if pos is not None:
                    days = i - pos["i"]; why = None
                    if b.r4 > 55: why = "rsi"
                    elif days >= 10: why = "days"
                    if why: rows.append(dict(market=name, day=t, book=book, act="SELL", why=why)); pos = None
                    # the runner's loop continues to the entry check on the same morning: a new entry needs no position and a signal on the same final bar
                if pos is None and not bear and b.close > b.ma200 and b.r4 < th:
                    rows.append(dict(market=name, day=t, book=book, act="BUY", why="entry")); pos = dict(i=i, stop=d.open.iloc[i] - 3 * b.atr)
                if stops and pos is not None and d.low.iloc[i] <= pos["stop"]: pos = None   # IG's stop took it out during the day: nothing for the open job to sell
        # TPS ladder (live form)
        lad = None
        for i in range(201, len(d)):
            t = idx[i]; b = d.iloc[i - 1]; s = spbear[spbear.index < t]; bear = bool(len(s) and s.iloc[-1])
            if lad is not None:
                days = i - lad["i"]
                if b.r2 > 70 or days >= 30: rows.append(dict(market=name, day=t, book="TPS", act="SELL", why="exit")); lad = None
                elif lad["n"] < 4 and b.close < lad["sig"]: rows.append(dict(market=name, day=t, book="TPS", act="BUY", why="rung")); lad["n"] += 1; lad["sig"] = b.close
            if lad is None and not bear and b.close > b.ma200 and b.r2 < 30:
                rows.append(dict(market=name, day=t, book="TPS", act="BUY", why="entry")); lad = dict(i=i, n=1, sig=b.close)
    return pd.DataFrame(rows)
if __name__ == "__main__":
    S = build(); S = S[(S.day >= "2020-01-03") & (S.day <= "2026-11-25")]; S.to_csv("runs/research/checker548/signals.csv", index=False)
    print("2020-01-03 .. 2026-11-25 (6.9 years). Orders the eu_open job would send, by book / market / action:")
    print(S.groupby(["book", "market", "act"]).size().unstack().to_string())
    D = S[S.book.isin(["RSI4", "RSI4L"])]
    print("dip books: orders", len(D), "| buys", int((D.act == "BUY").sum()), "sells", int((D.act == "SELL").sum()), "| distinct buy dates", D[D.act == "BUY"].day.nunique(), "sell dates", D[D.act == "SELL"].day.nunique())
    print("dip-book exits by reason:", D[D.act == "SELL"].why.value_counts().to_dict())
    print("per year: dip-book round trips", round(int((D.act == "BUY").sum()) / 6.9, 1), " by market:", (D[D.act == "BUY"].groupby("market").size() / 6.9).round(1).to_dict())
    print("by year (dip-book buys):", D[D.act == "BUY"].groupby(D.day.dt.year).size().to_dict())
