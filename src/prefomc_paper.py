"""Paper ledger (no orders): pre-FOMC drift at the paper's own window (Lucca & Moench 2015). Doc 566a, register 025.
Long from 14:00 New York the day before a scheduled Fed decision to 13:55 on the decision day (five minutes before the statement).
US Tech 100 (Yahoo NQ=F) and US 500 (ES=F), 5-minute bars. 1bp spread + 1.9bp financing charged.
Re-audit 2 Jan 2027: the close-to-close version was marked failed in November; at the real window QQQ made +25.6bp a meeting 2016-26 (86 meetings, t 2.6; both halves
positive; ordinary days +4.1bp). Seven decisions in 2027. Judged at 8 meetings."""
import os, sys, pandas as pd, yfinance as yf
OUT = "runs/prefomc_paper"; os.makedirs(OUT, exist_ok=True); LED = f"{OUT}/ledger.csv"
F = [pd.Timestamp(l.split()[0]) for l in open("runs/fomc_dates.txt") if l.strip() and not l.startswith("#") and "(U)" not in l]; F = [f for f in F if f >= pd.Timestamp("2027-01-01")]
old = pd.read_csv(LED, dtype=str) if os.path.exists(LED) else pd.DataFrame(columns=["market", "decision_day", "entry_ny", "entry", "exit_ny", "exit", "net_bp"]); rows = []
for nm, t in (("USTECH", "NQ=F"), ("US500", "ES=F")):
    try:
        d = yf.download(t, period="30d", interval="5m", auto_adjust=False, progress=False)
        if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
        d.index = d.index.tz_convert("America/New_York")
    except Exception as e: print("skipped", nm, str(e)[:60]); continue
    days = sorted(set(d.index.normalize().tz_localize(None)))
    for f in F:
        if f not in days or ((old.market == nm) & (old.decision_day == str(f.date()))).any(): continue
        prev = [x for x in days if x < f]
        if not prev: continue
        a = d[(d.index.normalize().tz_localize(None) == prev[-1]) & (d.index.hour == 14) & (d.index.minute == 0)]; b = d[(d.index.normalize().tz_localize(None) == f) & (d.index.hour == 13) & (d.index.minute == 50)]
        if len(a) and len(b):
            e = float(a["Open"].iloc[0]); x = float(b["Close"].iloc[0])
            rows.append(dict(market=nm, decision_day=str(f.date()), entry_ny=str(a.index[0]), entry=round(e, 2), exit_ny=str(b.index[0] + pd.Timedelta(minutes=5)), exit=round(x, 2), net_bp=round((x / e - 1) * 1e4 - 2.9, 1)))
L = pd.concat([old, pd.DataFrame(rows).astype(str)]) if rows else old; L.to_csv(LED, index=False)
nxt = [f for f in F if f >= pd.Timestamp.utcnow().tz_localize(None).normalize()]; print(L.tail(6).to_string(index=False) if len(L) else "no meetings yet"); print("next decision day:", nxt[0].date() if nxt else "none listed")
