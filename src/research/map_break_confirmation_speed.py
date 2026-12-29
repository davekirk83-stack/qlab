"""Doc 513 - MAP (no rule): how fast should a range break be treated as confirmed?
DK 29 Dec 08:48 Barbados: "Most breaks don't wait 4 hours to confirm - more like 15 minutes or an hour I feel".
Doc 511 / 512 used the scanner's confirmation (three 4-hour closes beyond the edge, or one a third of the range beyond): on average 0.29 of the range past
the edge, and doc 512 found the advantage decays within days of it. So measure earlier confirmations on 15-minute data, same ranges (scanner v2, 4-hour).
While a range is alive, each side, one event of each kind per two days:
  C15   first 15-minute close beyond the edge          C1H   first 1-hour close beyond          C1H2  two 1-hour closes in a row beyond
  C4H   first 4-hour close beyond                      SCAN  the scanner's confirmation (as docs 511-512)
From the event's close, in the break's direction, in units of the range's height: how far beyond the edge the entry already is; WIN = 0.3 further before
0.3 back (coin 50%); FULL = a whole range-height further before price is back at the old middle; FALSE = back at the old middle first; move after 1/2/4/8 days.
Up-breaks and lost lows separately; with / against the daily trend; by group and period. 18 markets, 2020-26. No stops, targets or costs."""
import sys, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S
M = {"BTCUSDT": "crypto", "ETHUSDT": "crypto", "SOLUSDT": "crypto", "XRPUSDT": "crypto", "BNBUSDT": "crypto", "DOGEUSDT": "crypto", "ADAUSDT": "crypto", "LINKUSDT": "crypto",
     "USATECHIDXUSD": "index", "USA500IDXUSD": "index", "USA30IDXUSD": "index", "USSC2000IDXUSD": "index", "DEUIDXEUR": "index", "GBRIDXGBP": "index", "XAUUSD": "metals/oil", "XAGUSD": "metals/oil", "LIGHTCMDUSD": "metals/oil", "BRENTCMDUSD": "metals/oil"}
def m15(name):
    if name.endswith("USDT"):
        b = pd.read_csv(f"data_binance/{name}_5m.csv.gz"); b.index = pd.to_datetime(b.t.round().astype("int64"), unit="ms", utc=True); b = b[~b.index.duplicated()].sort_index().rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "vol"})
    else:
        b = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob(f"data_dukas/{name}*1m.csv.gz"))]); b = b[~b.index.duplicated()].sort_index(); b = b[b.index.dayofweek < 5]; b.index = b.index.tz_localize("UTC")
    b = b[b.index >= "2019-09-01"]; return b[["open", "high", "low", "close", "vol"]].resample("15min").agg(S.AGG).dropna()
rows = []
for name, grp in M.items():
    d = m15(name); d4 = d.resample("4h").agg(S.AGG).dropna(); dd = d.resample("1D").agg(S.AGG).dropna(); cl, cur, X = S.walk(d4); t4 = d4.index; H, L, C = d.high.values, d.low.values, d.close.values; t = d.index; N = len(C)
    mn = t.minute.values; hr = t.hour.values; e1 = mn == 45; e4 = e1 & (hr % 4 == 3)
    up = (dd.close.ewm(span=50, adjust=False).mean() > dd.close.ewm(span=200, adjust=False).mean()).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values
    print(f"{name}: {len(cl)} ranges, 15m bars {N}", flush=True)
    for r in cl:
        RH, RL = r["RH"], r["RL"]; w = RH - RL; mid = (RH + RL) / 2; a = t.searchsorted(t4[r["det"]] + pd.Timedelta(hours=4)); b = min(t.searchsorted(t4[r["end"]] + pd.Timedelta(hours=4)), N - 1); last = {}
        for k in range(max(a, 20), b + 1):
            ev = []
            for sd, edge in ((1, RH), (-1, RL)):
                o = lambda i: (C[i] > edge) if sd == 1 else (C[i] < edge)
                if o(k) and not o(k - 1): ev.append(("C15", sd))
                if e1[k] and o(k) and not o(k - 4): ev.append(("C1H", sd))
                if e1[k] and o(k) and o(k - 4) and not o(k - 8): ev.append(("C1H2", sd))
                if e4[k] and o(k) and not o(k - 16): ev.append(("C4H", sd))
                if k == b and sd == r["exit"]: ev.append(("SCAN", sd))
            for kind, sd in ev:
                if k - last.get((kind, sd), -999) < 192 or k + 800 >= N: continue
                last[(kind, sd)] = k; px = C[k]; edge = RH if sd == 1 else RL; win = full = None
                f = {m: sd * (C[min(k + m, N - 1)] - px) / w for m in (96, 192, 384, 768)}
                for q in range(k + 1, min(k + 1537, N)):
                    fav = sd * ((H[q] if sd == 1 else L[q]) - px) / w; adv = sd * ((L[q] if sd == 1 else H[q]) - px) / w
                    if win is None:
                        if adv <= -0.3: win = False
                        elif fav >= 0.3: win = True
                    if full is None:
                        if (L[q] <= mid) if sd == 1 else (H[q] >= mid): full = False
                        elif fav >= 1.0: full = True
                    if win is not None and full is not None: break
                rows.append(dict(mkt=name, grp=grp, t=t[k], kind=kind, sd=sd, ext=sd * (px - edge) / w, w=w / px, win=win, full=full is True, false=full is False, f1=f[96], f2=f[192], f4=f[384], f8=f[768], with_trend=(sd == 1) == bool(up[k])))
T = pd.DataFrame(rows); T.to_csv("runs/research/maps/break_confirmation_speed.csv", index=False)
def ln(g): return f"{len(g):5d} | entry {g.ext.mean():+.2f} beyond the edge | WIN {g.win.mean():.0%} | FULL {g.full.mean():.0%} FALSE {g.false.mean():.0%} | 1d {g.f1.mean():+.2f} 2d {g.f2.mean():+.2f} 4d {g.f4.mean():+.2f} 8d {g.f8.mean():+.2f} | 2020-23 WIN {g[g.t < '2024'].win.mean():.0%} 2024-26 {g[g.t >= '2024'].win.mean():.0%}" if len(g) >= 20 else f"{len(g):5d} (too few)"
K = ("C15", "C1H", "C1H2", "C4H", "SCAN"); NM = {"C15": "first 15-min close", "C1H": "first 1-hour close", "C1H2": "two 1-hour closes", "C4H": "first 4-hour close", "SCAN": "scanner (3 x 4h)"}
print(f"\nevents {len(T)}. Moves in units of the range's height, in the break's direction.")
for lab, m in (("UP-BREAKS, all", T.sd == 1), ("UP-BREAKS with the daily trend", (T.sd == 1) & T.with_trend), ("UP-BREAKS against the daily trend", (T.sd == 1) & ~T.with_trend), ("LOST LOWS, all", T.sd == -1), ("LOST LOWS with the daily trend (down)", (T.sd == -1) & T.with_trend), ("LOST LOWS against the daily trend", (T.sd == -1) & ~T.with_trend)):
    print(f"\n{lab}"); [print(f"  {NM[k]:20s} {ln(T[m & (T.kind == k)])}") for k in K]
for g in ("crypto", "index", "metals/oil"):
    print(f"\nUP-BREAKS, {g}"); [print(f"  {NM[k]:20s} {ln(T[(T.sd == 1) & (T.grp == g) & (T.kind == k)])}") for k in K]
    print(f"LOST LOWS, {g}"); [print(f"  {NM[k]:20s} {ln(T[(T.sd == -1) & (T.grp == g) & (T.kind == k)])}") for k in K]
