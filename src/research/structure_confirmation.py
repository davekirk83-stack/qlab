"""Doc 493 - DK 28 Dec 08:18 (Barbados): "Confirmations happen in real time and based on price structures". My earlier tests used a single close back above
the level (15-min or 4-hour) as the confirmation; that is a clock, not a structure. This tests a structural one. RULES FIXED BEFORE THE RUN. First look.
Data: Binance BTC 5-minute bars, 2021 - Nov 2026. Levels and context exactly as the DK v2 paper book (07:00 and 13:00 UTC; level = 24h low x 0.997; deep flush on the
last daily close or uptrend; step = 0.3 x 14-day ATR%, clipped). Revolut X costs: resting bids/targets free; market orders 0.09% + 0.05%.
STRUCTURE (5-minute swings; a swing high/low = the highest/lowest of 5 bars, known 2 bars later, used only once known):
  1 the level is swept (a low at or under it) within 48h;   2 from the lowest low since, a swing high forms (PH);   3 then a swing low forms ABOVE the lowest low
  (a higher low, HL);   4 then a bar CLOSES above PH = break of structure = confirmation, at that moment. A new low under the lowest low resets 2-4.
ENTRIES after the confirmation:
  SM market at the confirmation close.   SB resting bid at PH (retest of the broken high), 12h.   SH resting bid midway between PH and HL, 12h.
STOPS: tight = 0.2% under the higher low ("just beyond the obvious wick"); wide = half a step under the sweep low. Both shown.
EXITS as the book: a third off at +1.5% over the entry, the rest at +3%, flat before CPI, 7 days. Full budget on the one entry.
ADD  his way: the base ladder as now (20/30/30/20) plus half a budget at market at the structural confirmation if at least one rung has filled; stop unchanged.
BASE the paper book on the same 5-minute bars.
ADDED 28 Dec before its own run (DK 08:18: "The 4hr chart is better for establishing the swing directions and momentum"): every result is also split by the
4-hour state known at the moment of the first fill (ladder) or of the confirmation (structural entries), from the last COMPLETED 4-hour bar:
  momentum up = 4h MACD(12,26,9) histogram higher than the bar before;   direction up = 4h close above its 20-bar EMA.   Four cells: both up / momentum only /
  direction only / neither. A split is only a rule if the same cell is best in both halves; otherwise it is description.
PASS: total and total/worst-fall above BASE in both halves (to 2023 / 2024-26), % of one ladder budget. Also shown: how often a confirmation comes, how often the
bid fills, and what the unfilled ones did."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
TAKER, SLIP = 0.0009, 0.0005; MK = (1 - TAKER) * (1 - SLIP)
b = pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True); x = b.loc["2021":]
O, H, L, C = x.o.values, x.h.values, x.l.values, x.c.values; U = x.index; N = len(C); B1 = 288
dl = pd.DataFrame({"h": b.h.resample("1D").max(), "l": b.l.resample("1D").min(), "c": b.c.resample("1D").last()}).dropna()
tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs())); day = U.floor("1D")
ATRP = (tr.rolling(14).mean() / dl.c).shift(1).reindex(day).values; DC = dl.c.shift(1).reindex(day).values
UPT = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1).reindex(day).fillna(False).values; HI20 = dl.h.rolling(20).max().shift(1).reindex(day).values
CPI = pd.DatetimeIndex(sorted(pd.Timestamp(s + " 08:30", tz="America/New_York").tz_convert("UTC") for s in open("data_cpi_dates.txt").read().split())); cpi = np.searchsorted(U.values, CPI.values)
hs, ls = pd.Series(H), pd.Series(L); PHI = (hs == hs.rolling(5, center=True).max()).values; PLO = (ls == ls.rolling(5, center=True).min()).values
h4 = b.c.resample("4h").last().dropna(); macd = h4.ewm(span=12, adjust=False).mean() - h4.ewm(span=26, adjust=False).mean(); hist = macd - macd.ewm(span=9, adjust=False).mean()
MOM = (hist > hist.shift(1)).shift(1).reindex(U, method="ffill").fillna(False).values; DIR = (h4 > h4.ewm(span=20, adjust=False).mean()).shift(1).reindex(U, method="ffill").fillna(False).values
ST = {}
def cells(nm, rows):
    for cn, f in (("both up", lambda m, d: m and d), ("momentum only", lambda m, d: m and not d), ("direction only", lambda m, d: d and not m), ("neither", lambda m, d: not m and not d)):
        g = [(t, v) for (t, v) in rows if (t, v) in ST and f(*ST[(t, v)])]
        if len(g) >= 5:
            R = pd.Series([v for _, v in g], index=pd.DatetimeIndex([t for t, _ in g])); a, c = R[R.index < pd.Timestamp("2024-01-01", tz="UTC")], R[R.index >= pd.Timestamp("2024-01-01", tz="UTC")]
            print(f"      4h {cn:15s} n{len(R):4d} win {(R > 0).mean():.0%} mean {R.mean():+.3f} total {R.sum():+6.1f} | to 2023 n{len(a)} {a.sum():+6.1f} | 2024-26 n{len(c)} {c.sum():+6.1f}")
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
def line(nm, rows, extra=""):
    if len(rows) < 5: print(f" {nm}: n{len(rows)}"); return
    R = pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows])).sort_index(); mid = pd.Timestamp("2024-01-01", tz="UTC"); a, c = R[R.index < mid], R[R.index >= mid]
    f = lambda z: (z.sum() / -dd(z)) if len(z) and dd(z) < 0 else 99; m = R.groupby(R.index.to_period("M")).sum()
    print(f" {nm:44s} n{len(R):4d} win {(R > 0).mean():.0%} mean {R.mean():+.3f} total {R.sum():+6.1f} | to 2023 {a.sum():+6.1f} ({f(a):4.1f}) 2024-26 {c.sum():+6.1f} ({f(c):4.1f}) | worst fall {dd(R):+6.1f} month-t {m.mean() / m.std() * len(m) ** .5:+.1f} {extra}", flush=True)
def setups():
    for j in np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]:
        if j < B1 * 30 or j >= N - B1 * 9 or not np.isfinite(ATRP[j]) or not np.isfinite(HI20[j]): continue
        lvl = L[j - B1:j].min() * 0.997
        if C[j - 1] > lvl * 1.03 or not (DC[j] <= HI20[j] * 0.85 or UPT[j]): continue
        yield j, lvl, float(np.clip(0.3 * ATRP[j], 0.006, 0.03))
def manage(k0, qty, cost, stop, kend, nc):
    pnl = 0.0; part = False
    for k in range(k0, kend + 1):
        avg = cost / qty
        if L[k] <= stop: return pnl + qty * (min(stop, O[k]) * MK - avg), k
        if k >= nc - 1: return pnl + qty * (C[k] * MK - avg), k
        if not part and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
        if H[k] >= avg * 1.03: return pnl + qty * avg * 0.03, k
    return pnl + qty * (C[kend] * MK - cost / qty), kend
def confirm(j, lvl):
    """returns (kc, PH, HL, sweep low) or None. Only swings already known (2 bars old) are used."""
    lo = np.inf; klo = None; ph = None; hl = None
    for k in range(j, min(N - 3, j + B1 * 2) + 1):
        if L[k] < lo and L[k] <= lvl: lo = L[k]; klo = k; ph = hl = None; continue
        if klo is None: continue
        i = k - 2                                                # the swing that becomes known at bar k
        if i > klo and PHI[i] and hl is None: ph = H[i] if ph is None else max(ph, H[i])
        if ph is not None and i > klo and PLO[i] and L[i] > lo and (hl is None or L[i] > hl) : hl = L[i]
        if ph is not None and hl is not None and C[k] > ph: return k, ph, hl, lo
    return None
def structural(entry, stopmode):
    out = []; busy = -1; nset = nconf = nfill = 0; miss = []
    for j, lvl, step in setups():
        if j <= busy: continue
        nset += 1; cf = confirm(j, lvl)
        if cf is None: continue
        kc, ph, hl, lo = cf; nconf += 1; ii = np.searchsorted(cpi, kc + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9; kend = min(N - 1, kc + B1 * 7)
        stop = hl * 0.998 if stopmode == "tight" else lo * (1 - 0.5 * step)
        if entry == "SM": r, ke = manage(kc + 1, 1.0, C[kc] / MK, stop, kend, nc); out.append((U[j], r / lvl * 100)); ST[out[-1]] = (MOM[kc], DIR[kc]); busy = max(ke, j + B1); nfill += 1; continue
        px = ph if entry == "SB" else (ph + hl) / 2; kf = None
        for k in range(kc + 1, min(N - 1, kc + 144) + 1):
            if L[k] <= px: kf = k; break
        if kf is None: miss.append(H[kc + 1:min(N, kc + B1 * 7)].max() / C[kc] - 1 >= 0.03); busy = max(busy, j + B1); continue
        nfill += 1
        if L[kf] <= stop: r = (min(stop, O[kf]) * MK - px); ke = kf
        else: r, ke = manage(kf + 1, 1.0, px, stop, kend, nc)
        out.append((U[j], r / lvl * 100)); ST[out[-1]] = (MOM[kc], DIR[kc]); busy = max(ke, j + B1)
    return out, f"| setups {nset}, confirmed {nconf / max(nset, 1):.0%}, entered {nfill / max(nconf, 1):.0%} of those" + (f", unfilled that ran +3% {np.mean(miss):.0%}" if miss else "")
def ladder(add):
    out = []; busy = -1; w = (.2, .3, .3, .2); nadd = 0
    for j, lvl, step in setups():
        if j <= busy: continue
        rungs = [lvl * (1 - step * r) for r in range(4)]; stop = rungs[-1] * (1 - step); ii = np.searchsorted(cpi, j + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9
        cf = confirm(j, lvl) if add else None; kc = cf[0] if cf else -1
        qty = cost = pnl = 0.0; part = False; done = [False] * 4; k1 = None; res = None; kend = min(N - 1, j + B1 * 7); k = j
        for k in range(j, kend + 1):
            for r in range(4):
                if not done[r] and k <= j + B1 * 2 and L[k] <= rungs[r]: done[r] = True; qty += w[r]; cost += w[r] * rungs[r]; k1 = k1 if k1 is not None else k
            if qty <= 0:
                if k > j + B1 * 2: break
                continue
            if k == kc and k > k1: qty += 0.5; cost += 0.5 * C[k] / MK; nadd += 1; continue
            avg = cost / qty
            if L[k] <= stop: res = pnl + qty * (min(stop, O[k]) * MK - avg); break
            if k >= nc - 1: res = pnl + qty * (C[k] * MK - avg); break
            if not part and k > k1 and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
            if k > k1 and H[k] >= avg * 1.03: res = pnl + qty * avg * 0.03; break
        if qty <= 0 and res is None: continue
        if res is None: res = pnl + qty * (C[kend] * MK - cost / qty)
        out.append((U[j], res / lvl * 100)); ST[out[-1]] = (MOM[k1], DIR[k1]); busy = max(k, j + B1)
    return out, (f"| add made on {nadd / max(len(out), 1):.0%} of campaigns (up to 1.5x the money)" if add else "")
r = ladder(False); line("BASE paper book (5-min bars)", r[0]); cells("base", r[0])
r = ladder(True); line("ADD  base + half at structural confirmation", r[0], r[1]); cells("add", r[0])
for e, en in (("SM", "SM market at the break of structure"), ("SB", "SB bid at the broken high (retest)"), ("SH", "SH bid midway to the higher low")):
    for sm in ("tight", "wide"):
        r = structural(e, sm); line(f"{en}, {sm} stop", r[0], r[1]); cells(e, r[0])
