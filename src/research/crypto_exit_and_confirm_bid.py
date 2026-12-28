"""Doc 492 - DK 28 Dec 08:11 (Barbados): "Investigate the exit rule, and the idea of bidding on confirmation which I don't think we do at all".
RULES FIXED BEFORE THE RUN. BTC 15-min with taker flow to 28 Dec 2026. Revolut X costs: resting bids/targets free; market orders 0.09% + 0.05%.
Doc 491 bought AT MARKET on the reclaim, which loses. This tests the other reading: wait for the confirmation, then leave a resting BID for the retest.
PART 1 EXIT RULE (found in doc 491: a tap bar that closes under the cluster is the bad case).
 Liquidation ladder (fixed 1% rungs, 10/20/30/40, +3%, stop 4% under, toxic filter on):
   base ; X1 exit at market if the first-fill bar closes below the cluster ; X2 same test, but only cancel the unfilled deeper bids (keep what is filled) ;
   X3 exit at market on ANY bar that closes more than 2% below the cluster (before the 4% stop).
 DK v2 (paper rule, 20/30/30/20): base ; X1 exit if the first-fill bar closes below rung 1 ; X2 cancel deeper bids instead ; X3 exit on any close more than 2 steps below rung 1.
PART 2 BID ON CONFIRMATION. Confirmation = price trades through the level and a later 15-min bar closes back above it (within 48h of the level being set / tapped).
 Then a resting bid, valid 24h:
   R1 full size at the level (the retest).   R2 half at the level, half midway between the level and the sweep low.   R3 full size midway.
 Stop: DK v2 = half a step under the sweep low; cluster book = 1% under the sweep low. Exits as each book (DK v2: third off +1.5%, rest +3%; cluster: +3%), 7 days.
 Reported with the share of confirmations where the bid fills, and what the UNFILLED confirmations did (move to +3% without us = the cost of waiting).
 M  (reference) buy at market on the confirmation close, same stop and exits.
ADDED 28 Dec before its own run (DK 08:11: "I do in my own trading but it's not something we do herein"; record: his confirmation is on the 4-hour chart, and
 doc 270 tested a 4h-close + MACD add at market and dropped it): H1 = confirmation on a 4-HOUR close back above the level, then a resting bid at the level (24h).
 H2 = his way: the base ladder as now, plus an extra half-size resting bid at the level after a 4-hour close back above it (stop unchanged); shown per unit of budget.
PASS (either part): total and total/worst-fall above that book's base in BOTH halves. Results are % of one full budget, so a version that fills less often is not flattered."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib; sys.path.insert(0, "src")
import numpy as np, pandas as pd
TAKER, SLIP = 0.0009, 0.0005; MK = (1 - TAKER) * (1 - SLIP)
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
def line(nm, R, extra=""):
    if len(R) < 5: print(f" {nm}: n{len(R)}"); return
    R = R.sort_index(); mid = pd.Timestamp("2024-01-01", tz=R.index.tz); a, b = R[R.index < mid], R[R.index >= mid]; m = R.groupby(R.index.to_period("M")).sum()
    f = lambda x: (x.sum() / -dd(x)) if len(x) and dd(x) < 0 else 99
    print(f" {nm:40s} n{len(R):5d} mean {R.mean():+.3f} win {(R > 0).mean():.0%} total {R.sum():+7.1f} | to 2023 {a.sum():+6.1f} (tot/fall {f(a):4.1f}) 2024-26 {b.sum():+6.1f} ({f(b):4.1f}) | worst fall {dd(R):+6.1f} month-t {m.mean() / m.std() * len(m) ** .5:+.1f} {extra}", flush=True)
def S_(rows): return pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows]))
d = pd.read_csv("data_binance/BTCUSDT_15m_taker.csv.gz", index_col=0, parse_dates=True); d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index
x = d.loc["2021":]; O, H, L, C = x.open.values, x.high.values, x.low.values, x.close.values; U = x.index; N = len(C)
dl = pd.DataFrame({"h": d.high.resample("1D").max(), "l": d.low.resample("1D").min(), "c": d.close.resample("1D").last()}).dropna()
tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs())); day = U.floor("1D")
ATRP = (tr.rolling(14).mean() / dl.c).shift(1).reindex(day).values; DC = dl.c.shift(1).reindex(day).values
UPT = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1).reindex(day).fillna(False).values; HI20 = dl.h.rolling(20).max().shift(1).reindex(day).values
CPI = pd.DatetimeIndex(sorted(pd.Timestamp(s + " 08:30", tz="America/New_York").tz_convert("UTC") for s in open("data_cpi_dates.txt").read().split())); cpi = np.searchsorted(U.values, CPI.values)
def setups():
    for j in np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]:
        if j < 96 * 30 or j >= N - 96 * 9 or not np.isfinite(ATRP[j]) or not np.isfinite(HI20[j]): continue
        lvl = L[j - 96:j].min() * 0.997
        if C[j - 1] > lvl * 1.03 or not (DC[j] <= HI20[j] * 0.85 or UPT[j]): continue
        yield j, lvl, float(np.clip(0.3 * ATRP[j], 0.006, 0.03))
def manage(k0, qty, cost, stop, kend, nc, pnl=0.0, part=False, fills=None):
    """run a filled DK v2 position from bar k0 (first bar AFTER the fill bar may hit exits); fills = list of (price, weight) still resting until k0+192"""
    for k in range(k0, kend + 1):
        avg = cost / qty
        if L[k] <= stop: return pnl + qty * (min(stop, O[k]) * MK - avg), k
        if k >= nc - 1: return pnl + qty * (C[k] * MK - avg), k
        if not part and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
        if H[k] >= avg * 1.03: return pnl + qty * avg * 0.03, k
    return pnl + qty * (C[kend] * MK - cost / qty), kend
def v2(mode):
    out = []; busy = -1; w = (.2, .3, .3, .2)
    for j, lvl, step in setups():
        if j <= busy: continue
        rungs = [lvl * (1 - step * r) for r in range(4)]; stop = rungs[-1] * (1 - step); ii = np.searchsorted(cpi, j + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9
        qty = cost = pnl = 0.0; part = False; done = [False] * 4; k1 = None; res = None; kend = min(N - 1, j + 96 * 7); live = True; k = j; addk = None; added = False
        for k in range(j, kend + 1):
            for r in range(4):
                if live and not done[r] and k <= j + 192 and L[k] <= rungs[r]: done[r] = True; qty += w[r]; cost += w[r] * rungs[r]; k1 = k1 if k1 is not None else k
            if qty <= 0:
                if k > j + 192: break
                continue
            avg = cost / qty
            if L[k] <= stop: res = pnl + qty * (min(stop, O[k]) * MK - avg); break
            if k >= nc - 1: res = pnl + qty * (C[k] * MK - avg); break
            if mode == "X1" and k == k1 and C[k] < rungs[0]: res = pnl + qty * (C[k] * MK - avg); break
            if mode == "X2" and k == k1 and C[k] < rungs[0]: live = False
            if mode == "X3" and C[k] < rungs[0] * (1 - 2 * step): res = pnl + qty * (C[k] * MK - avg); break
            if mode == "H2":
                if addk is not None and not added and k > addk and k <= addk + 96 and L[k] <= rungs[0]: qty += 0.5; cost += 0.5 * rungs[0]; added = True; avg = cost / qty
                if addk is None and k > k1 and C[k] > rungs[0] and U[k].hour % 4 == 3 and U[k].minute == 45: addk = k
            if not part and k > k1 and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
            if k > k1 and H[k] >= avg * 1.03: res = pnl + qty * avg * 0.03; break
        if qty <= 0 and res is None: continue
        if res is None: res = pnl + qty * (C[kend] * MK - cost / qty)
        out.append((U[j], res / lvl * 100)); busy = max(k, j + 96); ADDS.append(added)
    return S_(out)
ADDS = []
def v2_confirm(mode, h4=False):
    out = []; busy = -1; nconf = nfill = 0; missed = []
    for j, lvl, step in setups():
        if j <= busy: continue
        ii = np.searchsorted(cpi, j + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9; lo = np.inf; kc = None
        for k in range(j, min(N - 1, j + 192) + 1):
            lo = min(lo, L[k])
            if lo <= lvl and C[k] > lvl and (not h4 or (U[k].hour % 4 == 3 and U[k].minute == 45)): kc = k; break
        if kc is None: continue
        nconf += 1; stop = lo * (1 - 0.5 * step); mid = (lvl + lo) / 2; kend = min(N - 1, kc + 96 * 7)
        if mode == "M": r, ke = manage(kc + 1, 1.0, C[kc] / MK, stop, kend, nc); out.append((U[j], r / lvl * 100)); busy = max(ke, j + 96); continue
        bids = {"R1": [(lvl, 1.0)], "R2": [(lvl, .5), (mid, .5)], "R3": [(mid, 1.0)]}[mode]; qty = cost = 0.0; kf = None; dead = False
        for k in range(kc + 1, min(N - 1, kc + 96) + 1):
            if L[k] <= stop: dead = True
            for b in list(bids):
                if L[k] <= b[0]: qty += b[1]; cost += b[1] * b[0]; bids.remove(b); kf = kf if kf is not None else k
            if qty > 0 or dead: break
        if qty <= 0:
            fw = H[kc + 1:min(N, kc + 96 * 7)].max() / C[kc] - 1; missed.append(fw >= 0.03); busy = max(busy, j + 96); continue
        nfill += 1
        if L[kf] <= stop: r = qty * (min(stop, O[kf]) * MK - cost / qty); ke = kf
        else:
            # remaining bid (R2) can still fill for 24h from the confirmation; approximate by adding it if touched before any exit
            r, ke = manage(kf + 1, qty, cost, stop, kend, nc)
            if bids and (L[kf + 1:min(ke, kc + 96) + 1] <= bids[0][0]).any():
                q2 = bids[0][1]; k2 = kf + 1 + int(np.argmax(L[kf + 1:min(ke, kc + 96) + 1] <= bids[0][0])); r2, ke2 = manage(k2 + 1, q2, q2 * bids[0][0], stop, kend, nc); r += r2; ke = max(ke, ke2)
        out.append((U[j], r / lvl * 100)); busy = max(ke, j + 96)
    return S_(out), nconf, nfill, (np.mean(missed) if missed else np.nan)
print("PART 1a exit rule, DK v2 (% of a ladder)")
for nm, m in (("base 20/30/30/20", "base"), ("X1 exit if fill bar closes under rung 1", "X1"), ("X2 cancel deeper bids instead", "X2"), ("X3 exit on a close 2 steps under", "X3")): line(nm, v2(m))
print("PART 2a bid on confirmation, DK v2 levels (% of a ladder; full size on the confirmation bid)")
line("base (four resting bids, no waiting)", v2("base"))
for nm, m in (("M  market on the confirmation close", "M"), ("R1 bid at the level (retest)", "R1"), ("R2 half at level, half midway", "R2"), ("R3 bid midway to the sweep low", "R3")):
    r = v2_confirm(m)
    if m == "M": line(nm, r[0])
    else: line(nm, r[0], f"| confirmations {r[1]}, bid filled {r[2] / r[1]:.0%}, unfilled that ran +3% without us {r[3]:.0%}")
r = v2_confirm("R1", h4=True); line("H1 4h-close confirmation, bid at level", r[0], f"| confirmations {r[1]}, bid filled {r[2] / r[1]:.0%}, unfilled that ran +3% without us {r[3]:.0%}")
ADDS.clear(); r = v2("H2"); line("H2 base ladder + half-size add bid (raw)", r, f"| add filled on {np.mean(ADDS):.0%} of campaigns")
# ---------------- cluster book
with contextlib.redirect_stdout(io.StringIO()): import liq_book as LB
H2, L2, C2, O2, N2 = LB.H, LB.L, LB.C, LB.O, LB.N; U2 = pd.DatetimeIndex(LB.IX).tz_localize("UTC"); E = LB.events(cpi=True)
def lad(j, lvl, mode):
    rungs = [lvl, lvl * .99, lvl * .98, lvl * .97]; stop = lvl * .96; w = (.1, .2, .3, .4); end = min(N2 - 1, j + 96 * 7); qty = cost = 0.0; f = [False] * 4; live = True; k1 = None
    for k in range(j, end + 1):
        for r in range(4):
            if live and not f[r] and L2[k] <= rungs[r] and k <= j + 192: f[r] = True; qty += w[r]; cost += w[r] * rungs[r]; k1 = k1 if k1 is not None else k
        if qty == 0:
            if k > j + 192: return None
            continue
        avg = cost / qty
        if L2[k] <= stop: return qty * (stop * MK / avg - 1) * 100
        if mode == "X1" and k == k1 and C2[k] < lvl: return qty * (C2[k] * MK / avg - 1) * 100
        if mode == "X2" and k == k1 and C2[k] < lvl: live = False
        if mode == "X3" and C2[k] < lvl * 0.98: return qty * (C2[k] * MK / avg - 1) * 100
        if k > j and H2[k] >= avg * 1.03: return qty * 3.0
    return qty * (C2[end] * MK / (cost / qty) - 1) * 100
def clus_confirm(j, lvl, mode):
    lo = np.inf; kc = None
    for k in range(j, min(N2 - 1, j + 192) + 1):
        lo = min(lo, L2[k])
        if C2[k] > lvl and lo <= lvl: kc = k; break
    if kc is None: return None
    stop = lo * 0.99; end = min(N2 - 1, kc + 96 * 7); mid = (lvl + lo) / 2
    def run(k0, e):
        for k in range(k0, end + 1):
            if L2[k] <= stop: return (min(stop, O2[k]) * MK / e - 1) * 100
            if H2[k] >= e * 1.03: return 3.0
        return (C2[end] * MK / e - 1) * 100
    if mode == "M": return run(kc + 1, C2[kc] / MK), True, None
    px = lvl if mode == "R1" else mid
    for k in range(kc + 1, min(N2 - 1, kc + 96) + 1):
        if L2[k] <= px:
            if L2[k] <= stop: return (min(stop, O2[k]) * MK / px - 1) * 100, True, None
            return run(k + 1, px), True, None
        if L2[k] <= stop: break
    return None, False, H2[kc + 1:min(N2, kc + 96 * 7)].max() / C2[kc] - 1 >= 0.03
def runE(fn):
    rows = []; busy = -1; conf = fill = 0; miss = []
    for j, lvl, tgt, near in E.values:
        j = int(j)
        if j <= busy or j >= N2 - 96 * 9: continue
        r = fn(j, lvl)
        if r is None: continue
        if isinstance(r, tuple):
            conf += 1
            if not r[1]: miss.append(r[2]); busy = j + 96; continue
            fill += 1; r = r[0]
        rows.append((U2[j], r)); busy = j + 96
    return S_(rows), conf, fill, (np.mean(miss) if miss else np.nan)
print("PART 1b exit rule, liquidation ladder (toxic filter on)")
for nm, m in (("base fixed ladder", "base"), ("X1 exit if fill bar closes under cluster", "X1"), ("X2 cancel deeper bids instead", "X2"), ("X3 exit on a close 2% under", "X3")): line(nm, runE(lambda j, l, m=m: lad(j, l, m))[0])
print("PART 2b bid on confirmation, liquidation clusters (% of one trade; +3%, stop 1% under the sweep low)")
for nm, m in (("M  market on the confirmation close", "M"), ("R1 bid at the cluster (retest)", "R1"), ("R3 bid midway to the sweep low", "R3")):
    r = runE(lambda j, l, m=m: clus_confirm(j, l, m)); line(nm, r[0], f"| confirmations {r[1]}, filled {r[2] / max(r[1], 1):.0%}, unfilled that ran +3% {r[3]:.0%}")
