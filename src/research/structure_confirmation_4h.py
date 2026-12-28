"""Doc 493 part 2 - registered follow-up to the split in part 1 (structural entries were positive only when the 4-hour direction was up; about 55 trades, found by
looking, so not evidence). DK 28 Dec 08:18: "Confirmations happen in real time and based on price structures" / "The 4hr chart is better for establishing the swing
directions and momentum". RULES FIXED BEFORE THE RUN.
Same engine and structure definition as structure_confirmation.py, but WITHOUT the DK v2 daily context filter (so the sample is wider than the one the split was
seen on): every 07:00 / 13:00 UTC level (24h low x 0.997, price within 3% above). Take the structural confirmation only when, at that moment, the 4-hour direction
is UP (last completed 4h close above its 20-bar EMA). Mirror (direction DOWN) shown for contrast.
Entries: SM market at the break; SB bid at the broken high (12h); SH bid midway to the higher low. Stops tight (0.2% under the higher low) and wide (half a step
under the sweep low). Exits: a third at +1.5%, rest +3%, CPI flat, 7 days. % of one full budget per trade.
PASS: direction-UP net > 0 in both halves, month-clustered t >= 2, and better than direction-DOWN in both halves. A pass goes to the independent checker, then a
shadow paper book."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib, numpy as np, pandas as pd
src = open("src/research/structure_confirmation.py").read().split('r = ladder(False)')[0]; exec(src)
def setups_all():
    for j in np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]:
        if j < B1 * 30 or j >= N - B1 * 9 or not np.isfinite(ATRP[j]): continue
        lvl = L[j - B1:j].min() * 0.997
        if C[j - 1] > lvl * 1.03: continue
        yield j, lvl, float(np.clip(0.3 * ATRP[j], 0.006, 0.03))
def run(entry, stopmode, want_up):
    out = []; busy = -1
    for j, lvl, step in setups_all():
        if j <= busy: continue
        cf = confirm(j, lvl)
        if cf is None: continue
        kc, ph, hl, lo = cf
        if bool(DIR[kc]) != want_up: continue
        ii = np.searchsorted(cpi, kc + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9; kend = min(N - 1, kc + B1 * 7); stop = hl * 0.998 if stopmode == "tight" else lo * (1 - 0.5 * step)
        if entry == "SM": r, ke = manage(kc + 1, 1.0, C[kc] / MK, stop, kend, nc); out.append((U[j], r / lvl * 100)); busy = max(ke, j + B1); continue
        px = ph if entry == "SB" else (ph + hl) / 2; kf = None
        for k in range(kc + 1, min(N - 1, kc + 144) + 1):
            if L[k] <= px: kf = k; break
        if kf is None: busy = max(busy, j + B1); continue
        if L[kf] <= stop: r = (min(stop, O[kf]) * MK - px); ke = kf
        else: r, ke = manage(kf + 1, 1.0, px, stop, kend, nc)
        out.append((U[j], r / lvl * 100)); busy = max(ke, j + B1)
    return out
for e, en in (("SM", "market at the break"), ("SB", "bid at the broken high"), ("SH", "bid midway")):
    for sm in ("tight", "wide"):
        line(f"4h UP   {en}, {sm}", run(e, sm, True)); line(f"4h DOWN {en}, {sm}", run(e, sm, False))
