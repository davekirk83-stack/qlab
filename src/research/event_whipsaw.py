"""Doc 481 (27 Dec 2026) - rate-announcement whipsaws: fish both sides, or ride the break?  FIXED BEFORE THE RUN.
DK 27 Dec 08:07: "On big rate announcement days - on crypto (and others?) you usually get a massive whipsaw move both ways. Would it be worth creating a book to
trade those wild opening movements? A bit like fishing both sides? Or too risky?"
EVENTS: Fed decisions (src/fomc.py, 14:00 New York; the Sunday emergency cut of 15 Mar 2020 left out) and US CPI releases (data_cpi_dates.txt, 08:30 New York), 2020-Nov 2026.
MARKETS: US Tech 100, US 500, gold (Dukascopy 1-minute), Bitcoin and Ether (Binance 5-minute).
P0 = last price before the release. S = the market's usual size of the move: median of (high - low) / P0 over the first 30 minutes after the previous 8 events
of the same kind (so nothing from the event itself; at least 4 earlier events needed).
TWO WAYS TO TRADE IT, each at two distances a = 0.5 and 1.0:
 FADE (fishing both sides): resting orders to SELL at P0 + a*S and to BUY at P0 - a*S, live for 60 minutes. Each has its target back at P0 and its stop one S
   further out. Both can fill - that is the whipsaw paying twice. Anything open is closed 90 minutes after the release.
 BREAK (ride the first move): orders to BUY at P0 + a*S and SELL at P0 - a*S; stop back at P0; target 1.5 S beyond entry; closed at 90 minutes.
FILLS, against us where the bar cannot tell: a resting order fills only at its level; stop-type fills (every stop-loss and every BREAK entry) are 0.1 S worse;
 in the bar an order fills, a stop can trigger but a target cannot; in later bars the stop is checked before the target.
COST a round trip (spreads at announcement times): US Tech 100 and US 500 0.015%, gold 0.03%, Bitcoin and Ether 0.20%.
PLACEBO: the same orders at the same clock time on the non-event weekdays, same S, to show whether the result belongs to the announcement.
Halves 2020-2023 and 2024-2026. Result per event = sum of its fills, in % of price, net.
PASS (a demo/paper book is worth building): for one style and distance, net positive in both halves pooled over the markets of a group (indices+gold; crypto), with t of at
least 2.0 over the whole period, and better than its placebo. Eight versions are tried per event type and group, so a lone pass at t 2 is weak; said so in the result."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import fomc as FM
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def duk(pat):
    fs = sorted(glob.glob(pat)); m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"]) for f in fs]); m["ts"] = pd.to_datetime(m.ts); m = m.drop_duplicates("ts").set_index("ts").sort_index(); m.index = m.index.tz_localize("UTC"); return m
def bnc(sym):
    x = pd.read_csv(f"data_binance/{sym}USDT_5m.csv.gz"); x.index = pd.to_datetime(x.t, unit="ms", utc=True); x = x[["o", "h", "l", "c"]]; x.columns = ["open", "high", "low", "close"]; return x.sort_index()
MK = {"US Tech 100": (duk("data_dukas/USATECHIDXUSD_*1m.csv.gz"), 0.015, "ig"), "US 500": (duk("data_dukas/USA500IDXUSD_*1m.csv.gz"), 0.015, "ig"), "Gold": (duk("data_dukas/XAUUSD_*1m.csv.gz"), 0.03, "ig"),
      "Bitcoin": (bnc("BTC"), 0.20, "crypto"), "Ether": (bnc("ETH"), 0.20, "crypto")}
fomc = [d for d in FM.FOMC if d >= pd.Timestamp("2020-01-01") and d != pd.Timestamp("2020-03-15") and d <= pd.Timestamp("2026-11-27")]
cpi = sorted(d for d in pd.to_datetime(open("data_cpi_dates.txt").read().split()) if pd.Timestamp("2020-01-01") <= d <= pd.Timestamp("2026-11-27"))
EV = {"Fed decision": (fomc, "14:00"), "CPI": (cpi, "08:30")}
def window(m, day, hhmm, mins=90):
    t0 = pd.Timestamp(f"{day.date()} {hhmm}", tz="America/New_York").tz_convert("UTC"); pre = m[(m.index < t0) & (m.index >= t0 - pd.Timedelta(minutes=30))]; w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=mins))]
    return (None, None, None) if len(pre) < 3 or len(w) < 10 else (float(pre.close.iloc[-1]), w, t0)
def sim(w, t0, P0, S, a, style, cost):
    hi, lo, cl = w.high.values, w.low.values, w.close.values; ts = (w.index - t0).total_seconds().values / 60; tot = 0.0; fills = 0
    for side in (+1, -1):                    # +1: the order above P0, -1: the order below
        lvl = P0 * (1 + side * a * S); pos = 0; e = None
        if style == "FADE": d = -side; stop = P0 * (1 + side * (a + 1) * S); tgt = P0; e_px = lvl
        else: d = side; stop = P0; tgt = lvl * (1 + side * 1.5 * S); e_px = lvl * (1 + side * 0.1 * S)
        for i in range(len(w)):
            if pos == 0:
                if ts[i] >= 60: break
                if (hi[i] >= lvl if side > 0 else lo[i] <= lvl):
                    pos = d; e = e_px; fills += 1
                    hit = (hi[i] >= stop if d < 0 else lo[i] <= stop) if style == "FADE" else (cl[i] <= stop if d > 0 else cl[i] >= stop)
                    if hit: x = stop * (1 - d * 0.1 * S); tot += d * (x / e - 1) * 100 - cost; pos = 2; break
                continue
            if (lo[i] <= stop if d > 0 else hi[i] >= stop): x = stop * (1 - d * 0.1 * S); tot += d * (x / e - 1) * 100 - cost; pos = 2; break
            if (hi[i] >= tgt if d > 0 else lo[i] <= tgt): tot += d * (tgt / e - 1) * 100 - cost; pos = 2; break
        if pos in (1, -1): tot += pos * (cl[-1] / e - 1) * 100 - cost
    return tot, fills
ALL = []
for ev, (dates, hhmm) in EV.items():
    for mk, (m, cost, grp) in MK.items():
        hist = []; days = pd.bdate_range("2020-01-02", "2026-11-27"); evset = set(pd.Timestamp(d).date() for d in dates); Scur = None; byday = {}
        for d in days:
            P0, w, t0 = window(m, d, hhmm)
            if P0 is None: continue
            is_ev = d.date() in evset
            S = float(np.median(hist[-8:])) if len(hist) >= 4 else None
            if S:
                for style in ("FADE", "BREAK"):
                    for a in (0.5, 1.0):
                        r, f = sim(w, t0, P0, S, a, style, cost); ALL.append(dict(ev=ev, mk=mk, grp=grp, day=d, event=is_ev, style=style, a=a, r=r, fills=f, S=100 * S))
            if is_ev: w30 = w[w.index < t0 + pd.Timedelta(minutes=30)]; hist.append((w30.high.max() - w30.low.min()) / P0)
A = pd.DataFrame(ALL); A.to_csv("runs/research/event_whipsaw_events.csv.gz", index=False)
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 5 and x.std() > 0 else np.nan
for ev in EV:
    E = A[(A.ev == ev)]; P(f"\n===== {ev} =====  usual 30-minute range S (median, % of price): " + ", ".join(f"{k} {g.S.median():.2f}%" for k, g in E[E.event].groupby('mk')))
    P("style a    market        events  net % an event   t   | 2020-23   2024-26 | won  both sides filled | worst event | placebo (ordinary days) net %")
    for grp, lab in (("ig", "indices + gold"), ("crypto", "Bitcoin + Ether")):
        for style in ("FADE", "BREAK"):      # plumbing fix after the first run printed nothing: E.style is a pandas attribute, so the column is read as E["style"]
            for a in (0.5, 1.0):
                X = E[(E.grp == grp) & (E["style"] == style) & (E.a == a)]; x = X[X.event]; pl = X[~X.event]; h = x.day < "2024-01-01"
                pe = x.groupby("day").r.mean()      # one number per event day across the group's markets, for the t
                ok = x[h].r.mean() > 0 and x[~h].r.mean() > 0 and tt(pe) >= 2.0 and x.r.mean() > pl.r.mean()
                P(f"{style:5s} {a:.1f}  {lab:13s} {x.day.nunique():4d}   {x.r.mean():+.3f}        {tt(pe):+5.1f} | {x[h].r.mean():+.3f}   {x[~h].r.mean():+.3f} | {100 * (x.r > 0).mean():3.0f}%  {100 * (x.fills == 2).mean():3.0f}% | {x.r.min():+.2f} | {pl.r.mean():+.3f}  {'PASS' if ok else ''}")
                for mk, g in x.groupby("mk"): P(f"           {mk:13s} {len(g):4d}   {g.r.mean():+.3f}        {tt(g.r):+5.1f} | {g[g.day < '2024-01-01'].r.mean():+.3f}   {g[g.day >= '2024-01-01'].r.mean():+.3f} | {100 * (g.r > 0).mean():3.0f}%  {100 * (g.fills == 2).mean():3.0f}% | {g.r.min():+.2f}")
open("runs/research/event_whipsaw.txt", "w").write("\n".join(out) + "\n")
