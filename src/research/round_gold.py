"""Doc 418, part 2 (22 Dec 2026): GOLD $50 ROUND LEVELS, ride-the-touch as a TRADABLE rule. Written and committed BEFORE the first run.
WHY GOLD: in Test 1 on the 9 SEEN markets (src/research/round_levels.py, 2020-26) gold was the strongest: round $50 levels were rejected 41% v 51.6% at placebo levels
(t -4.5; -7.6 pts at K=1). Gold was picked AFTER seeing that, as the best of 9 markets x 3 K, so this is a LEAD, not a result. The confirmation set (11 other markets,
FX crosses 2012-26 etc.) did NOT reproduce a tradable edge, so gold is not confirmed anywhere else: its verdict can only come from (a) the dose-response check below
(inside the same data, but a different cut: a stronger round number should show a stronger effect), (b) halves/years, (c) forward paper tracking from now.
RULE (all settings fixed): 1-minute gold (Dukascopy mid, data_dukas/XAUUSD_*). Levels every $50. A touch is defined exactly as in round_levels.py (1-min bar high reaches L
from below / low from above; previous 60 min all >= 0.25 b away; no data gap > 30 min; one trade per level per 24 h). b = K x mean 1-hour range of the previous 120 hours.
TRADE: enter in the direction of the touch at L (stop order); target L +/- b; stop L -/+ b; if neither within 1,440 bars (24 h) exit at that bar's close; if a bar hits
BOTH barriers the STOP is taken (conservative); data gap > 60 min inside the trade: exit at the last bar before the gap. UNLIKE round_levels.py nothing is dropped.
COST: IG gold spread 0.65 (the mean of IG's own 5-min quotes Apr-Oct 2026, data_ig_cache/XAUUSD_5m.csv: median 0.62, mean 0.65) charged in full once per trade,
PLUS entry slippage 0.5 x spread because the entry is a stop order. K in {0.5, 1.0} (the two with enough events), both reported; no other settings.
DOSE-RESPONSE: classes: $100-multiples (e.g. 4,100), $50-odd (4,050, 4,150 ...), placebo levels at 0.2/0.35/0.65/0.8 of $50 (10, 17.5, 32.5, 40 above a $50 multiple).
If the mechanism is real, mean net/b should rise $100 > $50-odd > placebo. A monotone order is the check; a reversed order kills the lead.
PASS MARKS (lead -> paper tracking, not a pass to demo): net per trade positive in BOTH halves (2020-22 / 2023-26), >= 100 trades, >= 65% of years positive, t >= 2
(day-clustered), and the dose-response order holds. Nothing here can reach demo: gold is one market chosen after the fact. Event/calendar check via event_check_trades.py.
"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import round_levels as RL
SPREAD = 0.65; SLIP = 0.5 * SPREAD; SP = 50.0

def trades(K):
    d = RL.load("XAUUSD"); ts, h, l, c, gap, rng = RL.prep(d); tsd = d.ts.values; n = len(h); rows = []
    classes = [(0.0, "r100", 100.0), (0.5, "r50odd", 100.0)] + [(o, "placebo", 50.0) for o in RL.PLACEBO]
    for off, cls, per in classes:
        if cls == "r100": L = np.arange(np.ceil(l.min() / 100) * 100, h.max(), 100.0)
        elif cls == "r50odd": L = np.arange(np.ceil((l.min() - 50) / 100) * 100 + 50, h.max(), 100.0)
        else: L = RL.levels(l.min(), h.max(), 50.0, off); L = L[(L > l.min()) & (L < h.max())]
        for lev in L:
            for fb in (True, False):
                hit = (np.flatnonzero((h[1:] >= lev) & (h[:-1] < lev)) + 1) if fb else (np.flatnonzero((l[1:] <= lev) & (l[:-1] > lev)) + 1)
                last = -10**9
                for j in hit:
                    if j < 61 or ts[j] - last < 1440 or gap[j] > 30: continue
                    b = K * rng[j]
                    if not b > 0: continue
                    if fb and h[j - 60:j].max() >= lev - 0.25 * b: continue
                    if (not fb) and l[j - 60:j].min() <= lev + 0.25 * b: continue
                    if gap[j - 60:j + 1].max() > 30: continue
                    s = 1 if fb else -1; entry = lev + s * SLIP
                    e = min(n, j + 1441); hh = h[j + 1:e]; ll = l[j + 1:e]; gg = gap[j + 1:e]
                    if len(hh) < 30: continue
                    stop = (gg > 60).any(); m = int(np.argmax(gg > 60)) if stop else len(hh)
                    hh = hh[:m]; ll = ll[:m]
                    if len(hh) == 0: continue
                    tgt = lev + s * b; stp = lev - s * b
                    ht = (hh >= tgt) if s == 1 else (ll <= tgt); hs = (ll <= stp) if s == 1 else (hh >= stp)
                    it = int(np.argmax(ht)) if ht.any() else 10**9; isx = int(np.argmax(hs)) if hs.any() else 10**9
                    if isx <= it and isx < 10**9: px, why, k = stp, "stop", isx
                    elif it < 10**9: px, why, k = tgt, "target", it
                    else: k = len(hh) - 1; px = c[j + 1 + k]; why = "time" if not stop else "gap"
                    gross = s * (px - entry); net = gross - SPREAD            # spread: half in the entry price rule above is SLIP; full spread charged here
                    rows.append((tsd[j], tsd[min(n - 1, j + 1 + k)], cls, off, lev, s, b, net, net / b, why))
                    last = ts[j]
    T = pd.DataFrame(rows, columns=["t0", "t1", "cls", "off", "level", "side", "b", "net", "netb", "why"]).sort_values("t0").reset_index(drop=True)
    T["year"] = pd.to_datetime(T.t0).dt.year; T["day"] = pd.to_datetime(T.t0).dt.floor("D"); T["bp"] = 1e4 * T.net / T.level
    return T

def ct(x):
    g = x.groupby("day").net.agg(["sum", "count"]); m = x.net.mean(); res = g["sum"] - m * g["count"]; se = np.sqrt((res ** 2).sum()) / g["count"].sum(); return m, m / se if se > 0 else np.nan

if __name__ == "__main__":
    out = []
    for K in (0.5, 1.0):
        T = trades(K); T.to_csv(f"runs/research/round_gold_K{K}.csv", index=False)
        for lab, x in (("round $100", T[T.cls == "r100"]), ("round $50-odd", T[T.cls == "r50odd"]), ("ALL ROUND", T[T.cls.isin(["r100", "r50odd"])]), ("placebo", T[T.cls == "placebo"])):
            m, t = ct(x); yr = x.groupby("year").net.sum()
            out.append(f"K {K} {lab:14s} n {len(x):4d} net {m:+.3f}/trade (net/b {x.netb.mean():+.3f}) t {t:+.2f} bp {x.bp.mean():+.1f} | 2020-22 {x[x.year<=2022].net.mean():+.3f} 2023-26 {x[x.year>=2023].net.mean():+.3f} | years+ {(yr>0).sum()}/{len(yr)} | win {100*(x.net>0).mean():.0f}% exits {x.why.value_counts().to_dict()}")
        x = T[T.cls.isin(["r100", "r50odd"])]; out.append("   by year (all round): " + " ".join(f"{y}:{v.net.sum():+.0f}({len(v)})" for y, v in x.groupby("year")))
    s = "\n".join(out); print(s); open("runs/research/round_gold.txt", "w").write(s)
