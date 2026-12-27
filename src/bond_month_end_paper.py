"""Doc 485 - bond month-end PAPER ledger (no orders anywhere). Rule (fixed; checker 486 CONFIRMED, small): long the US 10-year T-note future from the close
3 trading sessions before month end to the last close of the month, every month. Cost charged 3.5bp of price a trade (IG spread assumed about 0.04 on 107; not yet
checked on IG). Record 2013-26 at that cost: +10bp a trade, about 1.2% a year on the notional (about GBP 12 a year per GBP 1,000), half that on 2023-26 form; worst
year -0.9%, worst fall -2.7%. Counted from the January 2027 month end; earlier months shown, not counted. One month is about 5 parts noise to 1 part edge:
judge it on 'nothing broken' at 24 months, not on profit. Writes runs/bond_month_end/latest.md and ledger.csv."""
import pandas as pd, numpy as np
F = "data_daily/TNOTE.csv"; t = pd.read_csv(F, index_col=0); t.index = pd.to_datetime(t.index, utc=True)
try:
    import yfinance as yf
    n = yf.download("ZN=F", start=(t.index[-1] - pd.Timedelta(days=5)).strftime("%Y-%m-%d"), progress=False, auto_adjust=False)
    if isinstance(n.columns, pd.MultiIndex): n.columns = n.columns.get_level_values(0)
    n = n[["Open", "High", "Low", "Close"]].dropna(); n.columns = ["open", "high", "low", "close"]; n.index = pd.to_datetime(n.index, utc=True)
    if len(n): t = pd.concat([t[t.index.normalize() < n.index.normalize()[0]], n]); t.to_csv(F)
except Exception as e: print("price refresh skipped:", str(e)[:80])
c = t.close.copy(); c.index = c.index.tz_localize(None).normalize(); c = c[~c.index.duplicated(keep="last")]; ym = c.index.to_period("M")
today = pd.Timestamp.utcnow().tz_localize(None).normalize(); rows = []
for m, g in c.groupby(ym):
    if m < pd.Period("2026-10") or len(g) < 15: continue
    last = g.index[-1]; nxt = c.index[c.index > last]
    if not len(nxt) and today <= (m.to_timestamp("M")): continue            # month not finished
    b = c[:last].iloc[-4]; net = (g.iloc[-1] / b - 1) * 1e4 - 3.5
    rows.append(dict(month=str(m), buy_date=c[:last].index[-4].date(), buy=round(float(b), 4), sell_date=last.date(), sell=round(float(g.iloc[-1]), 4), net_bp=round(float(net), 1), counted=m >= pd.Period("2027-01")))
L = pd.DataFrame(rows); L.to_csv("runs/bond_month_end/ledger.csv", index=False); k = L[L.counted] if len(L) else L
o = [f"# Bond month-end paper ledger, prices to {c.index[-1].date()}", "", "Paper only. Long the US 10-year T-note for the last 3 sessions of each month; 3.5bp cost. Counted from January 2027.", "",
     f"Counted so far: {len(k)} trades, total {k.net_bp.sum() if len(k) else 0:+.1f}bp, average {k.net_bp.mean() if len(k) else 0:+.1f}bp (long-run expectation about +10bp; one trade swings about 48bp).", "", "| Month | Buy | Sell | Net bp | Counted |", "|---|---|---|---|---|"]
o += [f"| {r.month} | {r.buy} ({r.buy_date}) | {r.sell} ({r.sell_date}) | {r.net_bp:+.1f} | {'yes' if r.counted else 'no'} |" for r in L.itertuples()]
open("runs/bond_month_end/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
