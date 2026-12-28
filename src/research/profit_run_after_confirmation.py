"""Doc 495 - DK 28 Dec 16:25 (Barbados): "Yes and how far the profit runs after confirmation" (yes = read his own recorded entries bar by bar; and measure the run,
not a fixed target). RULES FIXED BEFORE THE RUN. BTC 15-min (Binance spot) to 28 Dec 2026; Revolut X costs.
PART A  DK's own entries on record (doc 234, Nov 2026; prices from his messages, times found as the first 15-min bar in the stated window that trades at his price;
        his venue is a perp, so a few dollars of difference is expected). For each: the 4-hour bias at entry (swing definition of doc 494), how far price ran in his
        favour over the next 24h, 72h and 7 days, how far it went against him, whether his stated stop was hit before the best point, and time to the best point.
PART B  The run after the standard confirmation (doc 494: 4-hour bias up, 15-min pullback under a swing low, close above the last swing high), entered with a
        resting bid at the broken high; R = entry minus stop (0.1% under the pullback low).
   B1 the run itself: of all trades, the share whose best point before the stop was at least 1R, 2R, 3R, 5R, 8R, 12R; median and mean best point; time to it.
   B2 ways of taking it (all with the same entry and initial stop; net of costs; halves to 2023 / 2024-26):
      fixed targets 1R, 2R, 3R, 5R, 8R;
      TRAIL15  no target: once 1R up, the stop moves up under each new confirmed 15-min swing low (never down); exit on the stop;
      TRAIL4H  no target: once 1R up, the stop moves under each new confirmed 4-hour swing low;
      THIRDS   a third off at 1R, a third at 3R, the last third on TRAIL4H; stop to entry after the first third;
      BE+RUN   stop to entry at 1R, then TRAIL4H;
      TIME     no target, exit after 3 days / 7 days unless stopped.
      30-day limit on the trailing versions.
   PASS: net R > 0 in both halves with month-clustered t >= 2 on BTC, and positive pooled on ETH, SOL, XRP, LINK. A pass goes to the independent checker.
   Also against-bias and no-bias for the best version, as the contrast."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("src/research/mtf_structure_basic.py").read().split("def run(P")[0]; exec(src)
P = prep(load("BTCUSDT")); O, H, L, C, U, N = (P[k] for k in ("O", "H", "L", "C", "U", "N"))
print("PART A  DK's recorded entries (Nov 2026)")
ENT = [("long 66,800 (bid under the overnight low)", 1, 66800, 66456, "2026-11-14 00:00", "2026-11-14 17:00"), ("long 65,614 (re-entry)", 1, 65614, 64861, "2026-11-14 12:00", "2026-11-14 18:15"),
       ("long 64,900 (after the 20:50 flush)", 1, 64900, 64293, "2026-11-14 20:45", "2026-11-14 23:59"), ("long 62,700 (after the weekend low)", 1, 62700, None, "2026-11-15 01:30", "2026-11-16 12:00"),
       ("short 64,792", -1, 64792, None, "2026-11-17 00:00", "2026-11-17 23:59"), ("short 64,600", -1, 64600, 64300, "2026-11-18 00:00", "2026-11-18 23:59"), ("short ~63,700 (NY range break)", -1, 63700, 64081, "2026-11-19 14:45", "2026-11-19 15:30")]
for nm, sd, px, stp, a, b in ENT:
    w = np.where((U >= pd.Timestamp(a, tz="UTC")) & (U <= pd.Timestamp(b, tz="UTC")) & (L <= px) & (H >= px))[0]
    if not len(w): print(f" {nm}: price not found in window"); continue
    k = w[0]; out = f" {nm:42s} {U[k].strftime('%d %b %H:%M')} 4h bias {'UP' if P['bull'][k] else ('DOWN' if P['bear'][k] else 'mixed')}"
    for hrs in (24, 72, 168):
        e = min(N - 1, k + hrs * 4); seg_h, seg_l = H[k + 1:e + 1], L[k + 1:e + 1]
        fav = (seg_h.max() / px - 1) if sd == 1 else (1 - seg_l.min() / px); adv = (1 - seg_l.min() / px) if sd == 1 else (seg_h.max() / px - 1); out += f" | {hrs}h best {fav * 100:+.1f}% worst {-adv * 100:.1f}%"
    e = min(N - 1, k + 672); seg = H[k + 1:e + 1] if sd == 1 else -L[k + 1:e + 1]; kb = k + 1 + int(np.argmax(seg))
    if stp:
        hit = np.where((L[k + 1:kb + 1] <= stp) if sd == 1 else (H[k + 1:kb + 1] >= stp))[0]; r = abs(px - stp) / px
        out += f" | stop {stp:,} ({r * 100:.1f}%) {'HIT ' + str(round((hit[0] + 1) / 4, 1)) + 'h in, before the best point' if len(hit) else 'held to the 7-day best point'}; best = {abs((H[kb] if sd == 1 else L[kb]) / px - 1) / r:.1f}R"
    print(out + f" | best point {round((kb - k) / 4)}h after entry")
def trades(Q, bias="bull"):
    O, H, L, C, U, N, SH, SL = (Q[k] for k in ("O", "H", "L", "C", "U", "N", "SH", "SL")); ok = Q["bull"] if bias == "bull" else (~Q["bull"] & ~Q["bear"] if bias == "none" else Q["bear"]); out = []; k = 500; pb = None
    while k < N - 96 * 31:
        if pb is None:
            if ok[k] and np.isfinite(SL[k]) and L[k] < SL[k] and np.isfinite(SH[k]): pb = dict(lo=L[k], start=k)
            k += 1; continue
        pb["lo"] = min(pb["lo"], L[k])
        if not ok[k] or k - pb["start"] > 96: pb = None; k += 1; continue
        if not (C[k] > SH[k]): k += 1; continue
        px = SH[k]; lo = pb["lo"]; kc = k; pb = None; ke = None
        for q in range(kc + 1, min(N - 1, kc + 24) + 1):
            if L[q] <= px: ke = q; break
            if L[q] < lo: break
        if ke is None: k = kc + 1; continue
        stop = lo * 0.999; risk = px - stop
        if risk / px < 0.004 or risk / px > 0.05 or L[ke] <= stop: k = kc + 1; continue
        out.append((ke, px, stop)); k = ke + 1
    return out
def swing_series(Q):
    L, H = Q["L"], Q["H"]; ls = pd.Series(L); pl = (ls == ls.rolling(5, center=True).min()).values; sl15 = pd.Series(np.where(pl, L, np.nan)).shift(2).ffill().values
    d = pd.DataFrame({"low": L}, index=Q["U"]); g = d.low.resample("4h").min().dropna(); p4 = g.where(g == g.rolling(5, center=True).min()).shift(3).ffill(); return sl15, p4.reindex(Q["U"], method="ffill").values
def sim(Q, T, mode, sl15, sl4):
    O, H, L, C, U, N = (Q[k] for k in ("O", "H", "L", "C", "U", "N")); rows = []; busy = -1; C_OUT = 0.0014
    for ke, e, stop0 in T:
        if ke <= busy: continue
        R = e - stop0; stop = stop0; qty = 1.0; pnl = 0.0; got1 = got3 = False; kx = ke; lim = ke + 96 * 30
        if mode.startswith("TIME"): lim = ke + 96 * int(mode[4:])
        tgt = e + float(mode[:-1]) * R if mode[-1] == "R" and mode[0].isdigit() else None
        for kx in range(ke + 1, min(N - 1, lim) + 1):
            if L[kx] <= stop: pnl += qty * ((min(stop, O[kx]) - e) / R - C_OUT * e / R); qty = 0; break
            if tgt is not None and H[kx] >= tgt: pnl += qty * (tgt - e) / R; qty = 0; break
            up1 = H[kx] >= e + R
            if mode == "THIRDS":
                if not got1 and up1: pnl += (1 / 3) * 1.0; qty -= 1 / 3; got1 = True; stop = max(stop, e)
                if got1 and not got3 and H[kx] >= e + 3 * R: pnl += (1 / 3) * 3.0; qty -= 1 / 3; got3 = True
            if mode == "BE+RUN" and up1: got1 = True; stop = max(stop, e)
            if mode == "TRAIL15" and (got1 or up1): got1 = True; stop = max(stop, sl15[kx] * 0.999) if np.isfinite(sl15[kx]) and sl15[kx] < C[kx] else stop
            if mode in ("TRAIL4H", "THIRDS", "BE+RUN") and (got1 or up1): got1 = True; stop = max(stop, sl4[kx] * 0.999) if np.isfinite(sl4[kx]) and sl4[kx] < C[kx] else stop
        if qty > 0: pnl += qty * ((C[kx] - e) / R - C_OUT * e / R)
        rows.append((U[ke], pnl)); busy = kx
    return pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows]))
def line2(nm, S):
    mid = pd.Timestamp("2024-01-01", tz="UTC"); a, b = S[S.index < mid], S[S.index >= mid]; m = S.groupby(S.index.to_period("M")).sum(); cs = S.cumsum()
    print(f"  {nm:34s} n{len(S):5d} win {(S > 0).mean():.0%} mean {S.mean():+.3f}R total {S.sum():+7.1f}R | to 2023 {a.sum():+7.1f}R  2024-26 {b.sum():+7.1f}R | worst fall {(cs - cs.cummax()).min():+.1f}R month-t {m.mean() / m.std() * len(m) ** .5:+.1f} | best trade {S.max():+.1f}R, top 5 = {S.nlargest(5).sum():+.0f}R", flush=True)
T = trades(P); sl15, sl4 = swing_series(P)
print(f"PART B1  the run after confirmation (BTC, with the 4-hour bias; {len(T)} entries, every one counted, overlapping allowed)")
mfe = []; tt = []
for ke, e, stop in T:
    R = e - stop; end = min(N - 1, ke + 96 * 30); h = np.nonzero(L[ke + 1:end + 1] <= stop)[0]; end = ke + 1 + h[0] if len(h) else end
    seg = H[ke + 1:end + 1]; mfe.append((seg.max() - e) / R if len(seg) else 0); tt.append((int(np.argmax(seg)) + 1) / 4 if len(seg) else 0)
mfe = np.array(mfe); print("  share whose best point before the stop reached: " + " | ".join(f"{x}R {np.mean(mfe >= x):.0%} (coin-flip line {1 / (1 + x):.0%})" for x in (1, 2, 3, 5, 8, 12, 20)))
print(f"  best point before the stop: median {np.median(mfe):.2f}R, mean {mfe.mean():.2f}R, top 10% above {np.quantile(mfe, .9):.1f}R, top 1% above {np.quantile(mfe, .99):.1f}R; median time to it {np.median(tt):.1f}h; for runs of 5R+ {np.median(np.array(tt)[mfe >= 5]):.0f}h")
print("PART B2  ways of taking the run (BTC, with the 4-hour bias, one trade at a time, net)")
for mode in ("1R", "2R", "3R", "5R", "8R", "TRAIL15", "TRAIL4H", "THIRDS", "BE+RUN", "TIME3", "TIME7"): line2(mode, sim(P, T, mode, sl15, sl4))
print("  contrast, TRAIL4H and THIRDS: no clear bias / against the bias")
for bs in ("none", "bear"):
    T2 = trades(P, bs)
    for mode in ("TRAIL4H", "THIRDS"): line2(f"{mode} ({'no bias' if bs == 'none' else 'against'})", sim(P, T2, mode, sl15, sl4))
print("  breadth: other coins, with the bias")
for sym in ("ETHUSDT", "SOLUSDT", "XRPUSDT", "LINKUSDT"):
    Q = prep(load(sym)); TQ = trades(Q); a15, a4 = swing_series(Q)
    for mode in ("3R", "TRAIL4H", "THIRDS"): line2(f"{sym[:-4]} {mode}", sim(Q, TQ, mode, a15, a4))
