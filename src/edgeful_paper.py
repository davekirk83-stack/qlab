"""Paper ledger for three leads from the edgeful work (docs 535, 535b, 536; DK 31 Dec 2026 "Kill kill kill": made money but unproven goes to paper).
PAPER ONLY: reads data_nq_cache/nq_yf_5m.csv.gz (Yahoo NQ=F 5-minute bars, kept current by nq-yf-volume.yml); places nothing anywhere.
Rebuilt from scratch on every run; counted from sessions on or after START. Full New York sessions only (09:30-15:55, 70+ bars). Cost 0.87bp a side.
 A  ENGULFING: 30-minute candles 09:30-16:00; body covers the previous body, opposite colour, candle range 0.5%-3% of price; long only on Monday,
    short only Tuesday-Friday (the published sides); enter at the next bar's open; target 1.375x and stop 1.125x the candle's range; flat at the close.
 B  OVERNIGHT BREAK: range of 16:00 yesterday to 09:30; if the open is inside it, the first break of its high or low after 09:30, with the break;
    stop at the range midpoint; flat at the close.
 C  OPENING RANGE, REFIT (checker 536 version from 1 Jan 2027): opening-range breakout whose setting (range 15/30/60 min, side, target, stop: 378 cells) is
    re-picked every 10 sessions as the best total on the trailing 252 sessions (all weekdays together; fewer while the file is young, minimum 40), and traded for
    the next 10 ONLY IF that total is above zero AND the plain setup (30 minutes, first break, no target, stop 1x the range) is above zero on the same window.
 D  ENGULFING, REFIT (checker 536): first qualifying 30-minute engulfing candle of the day (candles starting 10:00-15:00); 180 cells (candle range at least
    0 / 0.3% / 0.5% of price; bullish only / bearish only / both; target 0.5/1/1.5/2 x the candle range or none; stop 0.5/1/1.5/2 x); every 10 sessions the cell
    with the best profit factor on the previous 63 sessions (at least 9 trades), traded for the next 10 only if that profit factor is above 1.
History (weak): A +5.2bp a trade 2016-26 (t 1.6, negative 2025-26); B +2.6 to +3.7bp 2020-26 (t 1.1-1.6); C +3.0bp 2017-26 (t 1.4; it is the noise-momentum
bet: loses on days that book sits out); D +2.1bp (t 0.9; lost 2024 and 2025).
Judged at 60 trades each against those figures."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import edgeful_walkforward as W
START = pd.Timestamp(os.environ.get("EDGEFUL_START", "2026-12-31")); C = 0.87e-4; OUT = "runs/edgeful_paper"; os.makedirs(OUT, exist_ok=True)
d = pd.read_csv("data_nq_cache/nq_yf_5m.csv.gz", parse_dates=["ts"]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = d.index.tz_convert("America/New_York")
m = d.index.hour * 60 + d.index.minute; d["sess"] = (d.index + pd.Timedelta(hours=8)).normalize().tz_localize(None); rows = []; days = []; cells = []; ecells = []
EF = (0, .003, .005); ES = (1, -1, 0); ET = (.5, 1, 1.5, 2, None); EL = (.5, 1, 1.5, 2)
def stop_tgt(o, h, l, c, i, s, e, stop, tgt=None):
    for k in range(i, len(c)):
        if (l[k] <= stop) if s == 1 else (h[k] >= stop): return s * ((stop if k == i else (min(stop, o[k]) if s == 1 else max(stop, o[k]))) / e - 1) - 2 * C, "stop"
        if tgt is not None and k > i and ((h[k] >= tgt) if s == 1 else (l[k] <= tgt)): return s * (tgt / e - 1) - 2 * C, "target"
    return s * (c[-1] / e - 1) - 2 * C, "close"
for day, g in d.groupby("sess"):
    if day.weekday() >= 5: continue
    gm = g.index.hour * 60 + g.index.minute; ev = np.asarray(g.index.hour >= 16); ny = g[(~ev) & (gm >= 570) & (gm < 960)]; on = g[ev | (gm < 570)]
    if len(ny) < 70 or ny.index[0].strftime("%H:%M") != "09:30": continue
    o, h, l, c = ny.open.values, ny.high.values, ny.low.values, ny.close.values; mins = (ny.index.hour * 60 + ny.index.minute - 570).values; days.append(day); cells.append(W.day_cells(o, h, l, c, mins))
    cand = []                   # D: every engulfing candle of the day (start 10:00-15:00), in order
    for b in range(1, 11):
        cur = np.where((mins >= b * 30) & (mins < b * 30 + 30))[0]; prv = np.where((mins >= b * 30 - 30) & (mins < b * 30))[0]; nxt = np.where(mins >= b * 30 + 30)[0]
        if len(cur) < 6 or len(prv) < 6 or not len(nxt): continue
        po, pc, co, cc = o[prv[0]], c[prv[-1]], o[cur[0]], c[cur[-1]]; s = int(np.sign(cc - co))
        if s != 0 and s == -np.sign(pc - po) and max(co, cc) >= max(po, pc) and min(co, cc) <= min(po, pc): cand.append((s, (h[cur].max() - l[cur].min()), co, nxt[0]))
    ec = np.full((3, 3, 5, 4), np.nan)
    for fi, f in enumerate(EF):
        for si, sd in enumerate(ES):
            q = [x for x in cand if x[1] / x[2] >= f and (sd == 0 or x[0] == sd)]
            if not q: continue
            s, rg, _, j = q[0]; e = o[j]
            for ti, t in enumerate(ET):
                for li, sl in enumerate(EL): ec[fi, si, ti, li] = stop_tgt(o, h, l, c, j, s, e, e - s * sl * rg, None if t is None else e + s * t * rg)[0]
    ecells.append(ec.ravel())
    if day < START: continue
    for b in range(1, 12):      # A: 30-minute candles by the clock
        cur = np.where((mins >= b * 30) & (mins < b * 30 + 30))[0]; prv = np.where((mins >= b * 30 - 30) & (mins < b * 30))[0]; nxt = np.where(mins >= b * 30 + 30)[0]
        if len(cur) < 6 or len(prv) < 6 or not len(nxt): continue
        po, pc, co, cc = o[prv[0]], c[prv[-1]], o[cur[0]], c[cur[-1]]; rg = h[cur].max() - l[cur].min(); s = int(np.sign(cc - co))
        if s != 0 and .005 <= rg / co <= .03 and s == -np.sign(pc - po) and max(co, cc) >= max(po, pc) and min(co, cc) <= min(po, pc) and ((day.weekday() == 0 and s == 1) or (day.weekday() > 0 and s == -1)):
            j = nxt[0]; e = o[j]; r, why = stop_tgt(o, h, l, c, j, s, e, e - s * 1.125 * rg, e + s * 1.375 * rg); rows.append(dict(line="A engulfing", day=day.date(), time=ny.index[j].strftime("%H:%M"), side=s, entry=round(e, 2), exit=why, bp=round(r * 1e4, 1)))
    if len(on) >= 100:          # B
        H, L = on.high.max(), on.low.min()
        if H > L and L <= o[0] <= H:
            up = np.where(h > H)[0]; dn = np.where(l < L)[0]; iu = up[0] if len(up) else 10 ** 9; idn = dn[0] if len(dn) else 10 ** 9
            if iu != idn:
                k, s = (iu, 1) if iu < idn else (idn, -1); e = max(H, o[k]) if s == 1 else min(L, o[k]); r, why = stop_tgt(o, h, l, c, k, s, e, (H + L) / 2); rows.append(dict(line="B overnight break", day=day.date(), time=ny.index[k].strftime("%H:%M"), side=s, entry=round(e, 2), exit=why, bp=round(r * 1e4, 1)))
M = np.array(cells); days = pd.DatetimeIndex(days); note = ""; PLAIN = int(np.ravel_multi_index((W.RNG.index(30), 2, len(W.TP) - 1 if W.TP[-1] is None else W.TP.index(None), W.SL.index(1.0)), (3, 3, 7, 6)))
if len(days) >= 41:             # C: refit every 10 sessions on the trailing window (up to 126), anchored so the schedule does not move as the file grows
    first = int(np.searchsorted(days, START)); t0 = max(first, 40)
    while t0 < len(days):
        X = M[max(0, t0 - 252):t0]; sc = np.where(np.sum(~np.isnan(X), 0) >= max(15, int(.147 * len(X))), np.nansum(X, 0), -np.inf); plain = np.nansum(X[:, PLAIN]); j = int(np.argmax(sc)); ri, si, ti, li = np.unravel_index(j, (3, 3, 7, 6))
        lab = f"range {W.RNG[ri]}m, {('long only', 'short only', 'both sides')[si]}, target {W.TP[ti]}, stop {W.SL[li]}"; note = f"C setting from {days[t0].date()}: {lab} (fitted on {len(X)} sessions)"
        note += "" if plain > 0 else " - plain setup negative on the window: standing aside"
        if np.isfinite(sc[j]) and sc[j] > 0 and plain > 0:
            for i in range(t0, min(t0 + 10, len(days))):
                if not np.isnan(M[i, j]): rows.append(dict(line="C opening range refit", day=days[i].date(), time="", side="", entry="", exit=lab, bp=round(M[i, j] * 1e4, 1)))
        t0 += 10
E = np.array(ecells); noteD = ""
if len(days) >= 41:             # D: engulfing refit, profit factor on the previous 63 sessions
    first = int(np.searchsorted(days, START)); t0 = max(first, 40)
    while t0 < len(days):
        X = E[max(0, t0 - 63):t0]; n = np.sum(~np.isnan(X), 0); g = np.nansum(np.where(X > 0, X, 0), 0); ls = -np.nansum(np.where(X < 0, X, 0), 0); pf = np.where((n >= 9) & (ls > 0), g / np.where(ls > 0, ls, 1), -np.inf); j = int(np.argmax(pf)); fi, si, ti, li = np.unravel_index(j, (3, 3, 5, 4))
        lab = f"range >= {EF[fi]:.1%}, {('bullish only', 'bearish only', 'both')[si]}, target {ET[ti]}, stop {EL[li]}"; noteD = f"D setting from {days[t0].date()}: {lab} (profit factor {pf[j]:.2f} on {len(X)} sessions)"
        if np.isfinite(pf[j]) and pf[j] > 1:
            for i in range(t0, min(t0 + 10, len(days))):
                if not np.isnan(E[i, j]): rows.append(dict(line="D engulfing refit", day=days[i].date(), time="", side="", entry="", exit=lab, bp=round(E[i, j] * 1e4, 1)))
        t0 += 10
T = pd.DataFrame(rows, columns=["line", "day", "time", "side", "entry", "exit", "bp"]); T.to_csv(f"{OUT}/ledger.csv", index=False)
with open(f"{OUT}/latest.md", "w") as f:
    f.write(f"# edgeful leads: paper ledger (from {START.date()}; Yahoo NQ=F 5-minute; paper only)\n\nSessions in the file: {len(days)} (last {days[-1].date() if len(days) else '-'}). {note}. {noteD}\n\n| Line | Trades | Per trade, bp | Total, bp | Won | History |\n|---|---|---|---|---|---|\n")
    for ln, hist in (("A engulfing", "+5.2"), ("B overnight break", "+2.6 to +3.7"), ("C opening range refit", "+3.0"), ("D engulfing refit", "+2.1")):
        x = T[T.line == ln].bp; f.write(f"| {ln} | {len(x)} | {x.mean():+.1f} | {x.sum():+.0f} | {(x > 0).mean():.0%} | {hist} |\n" if len(x) else f"| {ln} | 0 | - | - | - | {hist} |\n")
print(open(f"{OUT}/latest.md").read()); print(T.tail(8).to_string(index=False))
