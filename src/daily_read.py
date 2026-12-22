"""Doc 430 - the daily read (Programme 1, doc 421): one line per market = STATE, STRETCH, LAST WEEK, and what history did next in that exact state.
Definitions fixed before the first run (textbook values, no fitting):
 TREND    up / down = close above / below its 200-day average.
 STRETCH  oversold / neutral / overbought = RSI(14) below 30 / between / above 70.
 WEEK     bad / flat / strong = last completed Mon-Fri week's return below -1 / within / above +1 of its own 104-week standard deviation
          (so the same idea fits shares, crypto, metals and currencies; for stock indices -1 sd is about -2%, the doc 426 flag).
 18 states per class. CLASSES: stock indices (16, 2000-), crypto (BTC 2014-, ETH 2017-), metals and energy (gold, silver, copper, oil, gas; front futures),
          currencies (EURUSD GBPUSD USDJPY AUDUSD USDCAD).
 HISTORY  move over the next 5 trading days, entered at the NEXT day's close (one day late), minus the class's ordinary 5 days; one observation per
          date (average across the class's markets in that state that day); t across years; share of dates up; number of separate dates.
 LABEL    RELIABLE = at least 60 dates, t across years beyond +-3, and the same sign in 2018-26.  LEAN = t beyond +-2 and at least 40 dates.  else NO EDGE.
Uncosted (a read, not a book). Overlapping 5-day windows are handled by the t across years. Writes runs/predict/read_latest.md and read_states.csv.
Run nightly by daily-scan.yml. Places no trades."""
import os, numpy as np, pandas as pd
CL = {"Stock indices": "AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split(), "Crypto": ["BTC", "ETH"],
      "Metals and energy": ["GOLD", "SILVER", "COPPER", "OIL", "NATGAS"], "Currencies": ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD"]}
NAME = {"SPX": "US 500", "NDX": "US Tech 100", "DJI": "Wall Street", "DAX": "Germany 40", "FTSE": "FTSE 100", "RUT": "US Russell 2000", "N225": "Japan 225", "BTC": "Bitcoin", "ETH": "Ether", "GOLD": "Gold",
        "SILVER": "Silver", "COPPER": "Copper", "OIL": "US crude", "NATGAS": "Natural gas", "EURUSD": "EUR/USD", "GBPUSD": "GBP/USD", "USDJPY": "USD/JPY", "AUDUSD": "AUD/USD", "USDCAD": "USD/CAD"}
SHOW = list(NAME)
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna(subset=["close"]).astype(float).close
def rsi(c, n):
    x = c.diff(); up = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def states(c):
    ma = c.rolling(200).mean(); r = rsi(c, 14); wk = c.resample("W-FRI").last().dropna(); wr = wk.pct_change(); z = wr / wr.rolling(104).std().shift(1)
    done = z[z.index <= c.index[-1]]; zz = done.shift(1).reindex(c.index, method="bfill")          # the week BEFORE the one each day sits in
    zz[c.index > done.index[-1]] = done.iloc[-1]                                                    # days after the last finished week use that week
    fri = pd.Series(c.index.dayofweek == 4, index=c.index) & c.index.isin(done.index); zz[fri] = z.reindex(c.index)[fri]  # on a Friday the week is finished at the close
    S = pd.DataFrame({"close": c, "trend": np.where(c > ma, "up", "down"), "stretch": np.where(r < 30, "oversold", np.where(r > 70, "overbought", "neutral")),
                      "week": np.where(zz < -1, "bad", np.where(zz > 1, "strong", "flat")), "rsi": r, "ma": ma, "wz": zz, "fwd": c.shift(-6) / c.shift(-1) - 1})
    return S[ma.notna() & zz.notna()]
rows = []; now = []; out = ["# Daily read (doc 430)", "", "State = trend (v 200-day) / stretch (RSI 14) / last week. History = what that class did over the next 5 trading days in the same state, against an ordinary 5 days. Uncosted; a read, not a trade.", ""]
for cls, mk in CL.items():
    A = []
    for m in mk:
        try: s = states(load(m)); s["mkt"] = m; A.append(s)
        except Exception as e: print(m, "skipped", e)
    Z = pd.concat(A); Z["state"] = Z.trend + " / " + Z.stretch + " / " + Z.week; H = Z.dropna(subset=["fwd"]); base = H.groupby(level=0).fwd.mean(); tab = {}
    for st, x in H.groupby("state"):
        byd = x.groupby(level=0).fwd.mean(); ex = (byd - base.reindex(byd.index)); ya = ex.groupby(ex.index.year).mean(); t = ya.mean() / (ya.std() / len(ya) ** .5) if len(ya) > 2 else np.nan
        rec = ex[ex.index.year >= 2018].mean(); n = len(byd); lab = "RELIABLE" if (n >= 60 and abs(t) > 3 and np.sign(rec) == np.sign(ya.mean())) else "LEAN" if (n >= 40 and abs(t) > 2) else "NO EDGE"
        tab[st] = dict(cls=cls, state=st, dates=n, next5=100 * byd.mean(), ordinary5=100 * base.mean(), edge=100 * ya.mean(), up_pct=100 * (byd > 0).mean(), t=t, edge_2018_26=100 * rec, label=lab); rows.append(tab[st])
    out += [f"## {cls}", "", "| Market | Date | Close | State | Next 5 days in history | Ordinary 5 days | Up | Dates | Label |", "|---|---|---|---|---|---|---|---|---|"]
    for m in mk:
        if m not in SHOW: continue
        x = Z[Z.mkt == m].iloc[-1]; k = tab.get(x.state)
        out.append(f"| {NAME[m]} | {Z[Z.mkt == m].index[-1].date()} | {(format(x.close, ',.0f') if x.close >= 1000 else format(x.close, '.4g'))} | {x.state} (RSI {x.rsi:.0f}, {100*(x.close/x.ma-1):+.1f}% v 200-day) | " + (f"{k['next5']:+.2f}% | {k['ordinary5']:+.2f}% | {k['up_pct']:.0f}% | {k['dates']} | {k['label']}{' (t %+.1f)' % k['t'] if k['label'] != 'NO EDGE' else ''} |" if k else "never seen | | | | |"))
        now.append(dict(market=NAME[m], state=x.state, **({a: k[a] for a in ("next5", "ordinary5", "up_pct", "dates", "t", "label")} if k else {})))
    good = sorted([v for v in tab.values() if v["label"] != "NO EDGE"], key=lambda v: -abs(v["t"]))
    out += ["", "States with an edge in this class: " + ("; ".join(f"{v['state']} {v['edge']:+.2f}% ({v['label'].lower()}, t {v['t']:+.1f}, {v['dates']} dates)" for v in good) if good else "none"), ""]
os.makedirs("runs/predict", exist_ok=True); open("runs/predict/read_latest.md", "w").write("\n".join(out) + "\n"); pd.DataFrame(rows).round(3).to_csv("runs/predict/read_states.csv", index=False); print("\n".join(out))
