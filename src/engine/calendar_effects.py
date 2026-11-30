"""Doc 294: published calendar effects on IG US index proxies (Alpaca 1Day 2016-2026), IG spread on each round trip + 1.9bp funding per night.
TOM: turn of the month (Lakonishok-Smidt / McConnell-Xu) - long from the close of the 2nd-last trading day to the close of the 3rd trading day.
PREHOL: pre-holiday (Ariel 1990) - long the close-to-close of the last session before an NYSE holiday."""
import sys, os, math, pandas as pd, numpy as np, exchange_calendars as xc
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import gates, register
SP = {"SPY": ("US500", 1.2), "QQQ": ("US Tech 100", 0.87), "IWM": ("Russell 2000", 1.3), "DIA": ("Wall St", 0.6)}
cal = xc.get_calendar("XNYS"); allbd = pd.bdate_range("2015-12-01", "2026-12-31")
rows = []; book = {}
for sym, (mkt, sp) in SP.items():
    x = pd.read_csv(f"data_alpaca/{sym}_1day.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601").tz_convert("America/New_York").normalize().tz_localize(None)
    c = x.close; r = c.pct_change().fillna(0); idx = c.index
    m = pd.Series(idx.to_period("M"), index=idx); pos_in = m.groupby(m).cumcount() + 1; pos_back = m.groupby(m).cumcount(ascending=False)   # 0 = last day
    tom = ((pos_back <= 0) | (pos_in <= 3))          # returns earned on last day and first 3 days (entered at close of day -2)
    nxt = pd.Series(idx[1:].tolist() + [idx[-1]], index=idx); gap_hol = [(d, n) for d, n in nxt.items() if any(b not in idx and b > d and b < n for b in allbd[(allbd > d) & (allbd < n)])]
    pre = pd.Series(False, index=idx); hold = [n for d, n in gap_hol]            # earn the return INTO the last session before the holiday: return dated d
    pre.loc[[d for d, n in gap_hol]] = True
    for name, sig in (("TOM", tom), ("PREHOL", pre)):
        s = sig.astype(float); entries = (s.diff().fillna(s) > 0).sum()
        cost = (s.diff().abs().fillna(s) * sp / 2 / 1e4)                         # half spread each side
        nights = s * (1.9 / 1e4)
        net = s * r - cost - nights; net = net[net.index >= "2016-01-01"]
        g = gates.evaluate(net, int(entries), 2, trade_returns=None, confirmed_elsewhere=False)
        inmkt = s[s.index >= "2016-01-01"].mean()
        rows.append(dict(effect=name, market=mkt, trades=int(entries), time_in=round(inmkt, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], verdict="PASS" if g["passed"] else "FAIL"))
        book[f"{name} {mkt}"] = net
        register.log(idea=f"calendar {name}", variant="published rule", market=mkt, data="Alpaca 1Day ETF proxy", period="2016-2026", costs=f"IG {sp}bp + 1.9bp/night", trades=int(entries), annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], doc="294", script="src/engine/calendar_effects.py")
O = pd.DataFrame(rows); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/calendar_effects.csv", index=False)
pd.DataFrame(book).to_csv("runs/research/calendar_effects_daily.csv")
