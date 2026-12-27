"""Doc 482 (27 Dec 2026) - the whipsaw trade done fast.  FIXED BEFORE THE RUN.
DK 27 Dec 09:00, after the 90-minute test (doc 481) showed fishing both sides loses: "I feel like the whipsaw trade is achievable but difficult. It requires extremely
fast trades." That test let trades run to a target back at the pre-release price, up to 90 minutes. This one uses ONE-SECOND prices and gets out fast.
DATA: Binance one-second bars for Bitcoin and Ether, 5 minutes before to 30 minutes after each Fed decision and US CPI release, 2020-Nov 2026 (src/get_event_seconds.py).
P0 = last price before the release second. S = median 30-minute range after the previous 8 releases of that kind (as doc 481), from the 5-minute files.
PART 1 - what the first minutes look like (description): size of the move at 10 s, 1 min, 5 min in units of S; how often price goes half an S both ways within 5 and
 30 minutes (the whipsaw); once it has moved half an S one way, how often it comes back a quarter of an S within 60 s / 5 min before going another half S.
PART 2 - FAST FADE, resting orders placed before the release (our only fast tool: no code of ours can react in seconds): sell at P0 + a*S, buy at P0 - a*S,
 a = 0.5 or 1.0, live for the first 10 minutes. Take profit after a retrace of r = 0.25 S or 0.5 S; stop 0.5 S beyond the entry; anything left is closed after
 H = 5 or 15 minutes. Eight versions.
PART 3 - FAST BREAK (the mirror): stop orders at the same levels, in the direction of the move; target 0.5 S, stop 0.25 S, closed after 5 or 15 minutes. Four versions.
FILLS against us: a resting order fills only if the second's range goes THROUGH its level by 0.02%; in the second it fills, a stop can trigger but a target cannot;
 afterwards the stop is checked before the target; stop-type fills (stop-losses, break entries) are 0.05% of price worse.
COST: 0.05% a trade closed at its target (resting orders both sides), 0.15% otherwise (crossing the spread to get out, or in for a break).
 Not modelled and against us in real life: the order book thins and spreads jump for the first seconds; an exchange can reject or delay orders in the burst.
Halves 2020-23, 2024-26. One figure per event = sum of its trades on the two coins / 2.
PASS: for one version, net positive in both halves with t of at least 2.0 on the per-event figures. Twelve versions x two kinds of event are tried: a lone pass at
t 2 is what luck gives about once; the result says how many pass."""
import glob, os, sys, numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
A5 = pd.read_csv("runs/research/event_whipsaw_events.csv.gz", parse_dates=["day"]); A5 = A5[A5.event & A5.mk.isin(["Bitcoin", "Ether"])]
SMAP = {(r.ev, r.mk, r.day.date()): r.S / 100 for r in A5.drop_duplicates(["ev", "mk", "day"]).itertuples()}
EVS = []
for f in sorted(glob.glob("data_binance/events_1s/*.csv.gz")):
    sym, kind, d = os.path.basename(f)[:-7].split("_"); d = pd.Timestamp(d); S = SMAP.get(("Fed decision" if kind == "fed" else "CPI", "Bitcoin" if sym == "BTC" else "Ether", d.date()))
    if S is None: continue
    x = pd.read_csv(f); t0 = pd.Timestamp(f"{d.date()} {'14:00' if kind == 'fed' else '08:30'}", tz="America/New_York").tz_convert("UTC"); x["s"] = (pd.to_datetime(x.t, unit="ms", utc=True) - t0).dt.total_seconds()
    pre = x[x.s < 0]; w = x[(x.s >= 0) & (x.s < 1800)]
    if len(pre) < 30 or len(w) < 1500: continue
    EVS.append(dict(kind=kind, sym=sym, day=d, S=S, P0=float(pre.close.iloc[-1]), s=w.s.values, hi=w.high.values.astype(float), lo=w.low.values.astype(float), cl=w.close.values.astype(float)))
P(f"events with one-second data: " + ", ".join(f"{k} {sum(1 for e in EVS if e['kind'] == k and e['sym'] == 'BTC')}" for k in ("fed", "cpi")))
# ---------- PART 1
for kind, lab in (("fed", "Fed decisions"), ("cpi", "CPI releases")):
    E = [e for e in EVS if e["kind"] == kind]; m = lambda sec: np.median([abs(e["cl"][e["s"] <= sec][-1] / e["P0"] - 1) / e["S"] for e in E])
    def both(e, lim, k=0.5): w = e["s"] < lim; return (e["hi"][w].max() >= e["P0"] * (1 + k * e["S"])) and (e["lo"][w].min() <= e["P0"] * (1 - k * e["S"]))
    def after_touch(e, lim):      # first touch of half an S either way; then: retrace 0.25 S within lim seconds, before a further 0.5 S?
        up = np.where(e["hi"] >= e["P0"] * (1 + 0.5 * e["S"]))[0]; dn = np.where(e["lo"] <= e["P0"] * (1 - 0.5 * e["S"]))[0]; iu = up[0] if len(up) else 10**9; idn = dn[0] if len(dn) else 10**9
        if min(iu, idn) == 10**9 or e["s"][min(iu, idn)] > 600: return None
        side = 1 if iu < idn else -1; i = min(iu, idn); lvl = e["P0"] * (1 + side * 0.5 * e["S"]); ret = lvl * (1 - side * 0.25 * e["S"]); ext = lvl * (1 + side * 0.5 * e["S"])
        for j in range(i + 1, len(e["s"])):
            if e["s"][j] - e["s"][i] > lim: return 0
            if (e["hi"][j] >= ext if side > 0 else e["lo"][j] <= ext): return -1
            if (e["lo"][j] <= ret if side > 0 else e["hi"][j] >= ret): return 1
        return 0
    P(f"\nPART 1 - {lab} ({len(E)} coin-events). Median move from the pre-release price, in units of the usual range S: 10 s {m(10):.2f}, 1 min {m(60):.2f}, 5 min {m(300):.2f}, 30 min {m(1799):.2f}")
    P(f"   went half an S BOTH ways: within 5 min {100 * np.mean([both(e, 300) for e in E]):.0f}%, within 30 min {100 * np.mean([both(e, 1800) for e in E]):.0f}%; a full S both ways within 30 min {100 * np.mean([both(e, 1800, 1.0) for e in E]):.0f}%")
    for lim in (60, 300):
        r = [after_touch(e, lim) for e in E]; r = [x for x in r if x is not None]; P(f"   after the first half-S move (in the first 10 min; {len(r)} cases): within {lim} s it came back a quarter S first {100 * np.mean([x == 1 for x in r]):.0f}%, ran another half S first {100 * np.mean([x == -1 for x in r]):.0f}%, neither {100 * np.mean([x == 0 for x in r]):.0f}%")
# ---------- PARTS 2 and 3
def trade(e, a, style, r, H):
    P0, S = e["P0"], e["S"]; tot = 0.0; n = 0
    for side in (1, -1):
        lvl = P0 * (1 + side * a * S); thr = lvl * (1 + side * 0.0002)
        hit = np.where((e["hi"] >= thr) if side > 0 else (e["lo"] <= thr))[0]
        if not len(hit) or e["s"][hit[0]] >= 600: continue
        i = hit[0]; n += 1
        if style == "FADE": d = -side; ent = lvl; stop = lvl * (1 + side * 0.5 * S); tgt = lvl * (1 - side * r * S)
        else: d = side; ent = lvl * (1 + side * 0.0005); stop = lvl * (1 - side * 0.25 * S); tgt = lvl * (1 + side * 0.5 * S)
        res = None
        if (e["hi"][i] >= stop if d < 0 else e["lo"][i] <= stop) and style == "FADE": res = d * (stop * (1 - d * 0.0005) / ent - 1) * 100 - 0.15
        j = i + 1
        while res is None and j < len(e["s"]):
            if e["s"][j] - e["s"][i] > H * 60: res = d * (e["cl"][j] / ent - 1) * 100 - 0.15; break
            if (e["lo"][j] <= stop if d > 0 else e["hi"][j] >= stop): res = d * (stop * (1 - d * 0.0005) / ent - 1) * 100 - 0.15; break
            if (e["hi"][j] >= tgt if d > 0 else e["lo"][j] <= tgt): res = d * (tgt / ent - 1) * 100 - (0.05 if style == "FADE" else 0.15); break
            j += 1
        if res is None: res = d * (e["cl"][-1] / ent - 1) * 100 - 0.15
        tot += res
    return tot, n
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 5 and x.std() > 0 else np.nan; npass = 0
for kind, lab in (("fed", "Fed decisions"), ("cpi", "CPI releases")):
    E = [e for e in EVS if e["kind"] == kind]; P(f"\nPARTS 2-3 - {lab}: net % of price an event (average of the two coins)")
    P("style  orders at  target      out after | events  net    t   | 2020-23  2024-26 | events with a fill  won | worst event")
    for style, grid in (("FADE", [(a, r, H) for a in (0.5, 1.0) for r in (0.25, 0.5) for H in (5, 15)]), ("BREAK", [(a, 0.5, H) for a in (0.5, 1.0) for H in (5, 15)])):
        for a, r, H in grid:
            R = pd.DataFrame([dict(day=e["day"], sym=e["sym"], **dict(zip(("r", "n"), trade(e, a, style, r, H)))) for e in E]); pe = R.groupby("day").r.mean(); h = pe.index < "2024-01-01"; f = R[R.n > 0]
            ok = pe[h].mean() > 0 and pe[~h].mean() > 0 and tt(pe) >= 2.0; npass += ok
            P(f"{style:5s}  {a:.1f} S     {r:.2f} S {'back' if style == 'FADE' else 'on  '}  {H:2d} min   | {len(pe):4d}  {pe.mean():+.3f} {tt(pe):+5.1f} | {pe[h].mean():+.3f}  {pe[~h].mean():+.3f} | {100 * (R.groupby('day').n.sum() > 0).mean():3.0f}%  {100 * (f.r > 0).mean():3.0f}% | {pe.min():+.2f}  {'PASS' if ok else ''}")
P(f"\nversions passing: {npass} of 24")
open("runs/research/event_whipsaw_fast.txt", "w").write("\n".join(out) + "\n")
