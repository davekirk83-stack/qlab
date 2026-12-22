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
VERSION 2 (22 Dec, fixed before its first run): adds DAY = hard / normal (today fell more than 1 of its own 60-day daily standard deviations; docs 426-428)
 and horizons of 1, 5 and 20 trading days. 36 states per class. Labels as before, per horizon.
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
                      "week": np.where(zz < -1, "bad", np.where(zz > 1, "strong", "flat")), "rsi": r, "ma": ma, "wz": zz,
                      "day": np.where(c.pct_change() / c.pct_change().rolling(60).std().shift(1) < -1, "hard day", "normal day"), "f1": c.shift(-2) / c.shift(-1) - 1, "f5": c.shift(-6) / c.shift(-1) - 1, "f20": c.shift(-21) / c.shift(-1) - 1})
    return S[ma.notna() & zz.notna()]
rows = []; out = ["# Daily read (doc 430, version 2)", "", "State = trend (v 200-day) / stretch (RSI 14) / last week / today. History = what that class did next in the same state, MINUS an ordinary period of the same length (so +0.40% means 0.40% better than usual). Entered a day late, counted by separate dates. Uncosted; a read, not a trade.", ""]
def table(H, col):
    base = H.groupby(level=0)[col].mean(); tab = {}
    for st, x in H.dropna(subset=[col]).groupby("state"):
        byd = x.groupby(level=0)[col].mean(); ex = byd - base.reindex(byd.index); ya = ex.groupby(ex.index.year).mean(); t = ya.mean() / (ya.std() / len(ya) ** .5) if len(ya) > 2 else np.nan
        rec = ex[ex.index.year >= 2018].mean(); n = len(byd); lab = "RELIABLE" if (n >= 60 and abs(t) > 3 and np.sign(rec) == np.sign(ya.mean())) else "LEAN" if (n >= 40 and abs(t) > 2) else "no edge"
        tab[st] = dict(dates=n, raw=100 * byd.mean(), edge=100 * ya.mean(), up_pct=100 * (byd > 0).mean(), t=t, edge_2018_26=100 * rec, label=lab)
    return tab
for cls, mk in CL.items():
    A = []
    for m in mk:
        try: s_ = states(load(m)); s_["mkt"] = m; A.append(s_)
        except Exception as e: print(m, "skipped", e)
    Z = pd.concat(A); Z["state"] = Z.trend + " / " + Z.stretch + " / " + Z.week + " week / " + Z.day; TB = {h: table(Z, h) for h in ("f1", "f5", "f20")}
    for h, tab in TB.items():
        for st, v in tab.items(): rows.append(dict(cls=cls, horizon=h, state=st, **v))
    cell = lambda k: "never seen" if k is None else (f"{k['edge']:+.2f}%" + (f" **{k['label']}** (t {k['t']:+.1f}, {k['dates']} dates)" if k["label"] != "no edge" else ""))
    out += [f"## {cls}", "", "| Market | Date | Close | State | Next day v usual | Next 5 days v usual | Next 20 days v usual |", "|---|---|---|---|---|---|---|"]
    for m in mk:
        if m not in SHOW: continue
        x = Z[Z.mkt == m].iloc[-1]; px = format(x.close, ",.0f") if x.close >= 1000 else format(x.close, ".4g")
        out.append(f"| {NAME[m]} | {Z[Z.mkt == m].index[-1].date()} | {px} | {x.state} (RSI {x.rsi:.0f}, {100*(x.close/x.ma-1):+.1f}% v 200-day) | " + " | ".join(cell(TB[h].get(x.state)) for h in ("f1", "f5", "f20")) + " |")
    out += [""]
    for h, nm in (("f1", "Next day"), ("f5", "Next 5 days"), ("f20", "Next 20 days")):
        good = sorted([dict(state=k, **v) for k, v in TB[h].items() if v["label"] != "no edge"], key=lambda v: -abs(v["t"]))
        out.append(f"{nm}, states with an edge: " + ("; ".join(f"{v['state']} {v['edge']:+.2f}% ({v['label']}, t {v['t']:+.1f}, {v['dates']} dates)" for v in good) if good else "none") + "  ")
    out.append("")
os.makedirs("runs/predict", exist_ok=True); open("runs/predict/read_latest.md", "w").write("\n".join(out) + "\n"); pd.DataFrame(rows).round(3).to_csv("runs/predict/read_states.csv", index=False); print("\n".join(out))
