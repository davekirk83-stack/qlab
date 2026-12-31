"""Doc 535 - edgeful's threads and algo article (DK forwarded 31 Dec 2026, 12:31-12:43 London; "Go" 12:45) turned into TRADES on every year held.
Their figures are counts from 2026 ("touched", "held", "reached") and six-month fitted templates. This asks what each entry made with a stop and a target
fixed in advance. RULES FIXED BEFORE THE RUN. Inside a bar the stop is assumed hit before the target; on the entry bar only the stop is checked; a gap
through a stop fills at the bar's open. Everything is flat at the session end.
DATA: New York cash session on QQQ 1-minute, 2016-Nov 2026 (cost 0.87bp a side, IG US Tech 100). Overnight range, London (03:00 New York time) and Asia
(19:00) sessions on Nasdaq futures 5-minute, 2020-Dec 2026 (cost doubled to 1.74bp a side outside New York hours).
A. THEIR ALGOS (article "the 7 best ES & NQ algos"; entries as published, exits NOT published so four plain ones are fixed here):
 RET  range = first N minutes; wait for a break; enter when price comes BACK to the range edge, in the break's direction; no new entry after the cutoff.
      exits: (1) stop midpoint, target 1 range beyond the edge; (2) stop far side, target 1 range; (3) stop midpoint, target 2 ranges ("high reward");
      (4) as 1, stop to breakeven after half a range in favour.  Sessions: NY 30 and 60 minutes (cutoff 12:00); London 15 (cutoff 04:30) and 60 (05:30);
      Asia 60 (cutoff 21:30).
 ORB  range = first N minutes; enter on the break; one trade a session. NY 15, 25, 30 and 60 minutes; London 10; Asia 15. exits: (1) stop far side, to
      the session end; (2) stop far side, target half a range; (3) stop far side, target 1 range, breakeven after half; (4) stop midpoint, target 2 ranges;
      (5) two targets, half off at 0.5 and half at 1.5 ranges, stop far side.
 ENG  30-minute engulfing candle in Asia (19:00-04:00): body covers the previous body, opposite colour. Enter at its close, with it. Stop one candle
      range against; target (1) one range, (2) one and a half.
B. THE THREADS' CLUES AS TRADES (New York, QQQ):
 C15  09:45: first 15-minute candle of 0.2% or more -> with it, stop at the candle's other end, to the close; the same for candles under 0.2%.
 V10  10:00: 0.1% or more from VWAP -> back toward VWAP, target VWAP as it moves, stop the same distance the other way.
 V11  11:00: on the other side of VWAP from 10:00 ("cross"). Inside the 1-deviation band -> back to VWAP, stop at the 2-deviation band.
      Between 1 and 2 -> with the cross to the 2-deviation band, stop VWAP. The same two trades on same-side days as the comparison.
 IBX  first-hour break, stop other side, to the close: first hour under 0.6% / 0.6%+; with the first 15 minutes or against (the lead from doc 534);
      "all trend signals agree" (first 15m 0.2%+ with the break, first hour 0.6%+, opened outside yesterday's range on that side).
 OBX  15-minute range break by candle colour match and range size (under 0.4 / 0.4-0.6 / 0.6%+), stop other side, to the close.
 ON   overnight range 16:00-09:30 (futures): open in the top / bottom quarter -> toward that side's extreme, stop the same distance; middle quarters
      toward the nearer side; first break of the overnight high/low -> target 0.2 of the range beyond, stop 0.2 inside; 0.5 and 0.5; and stop at the
      midpoint held to the close.
For a 1:1 trade a random walk wins half and makes nothing before cost. PASS for a lead worth building: after cost positive in both halves of the years,
t of 2 or more, positive in 60% of years. About 80 lines are being looked at, so three or four will pass by chance alone: a pass here only earns a
proper build and the independent check.ADDED 31 Dec 12:55 after DK sent the prop-firm template slides (which show the exit shapes) and two more threads, before these lines were run:
 ORB exits 6-8 = the published shapes (small target, wide stop, breakeven lock); PDX = first break of yesterday's high/low held to the close;
 GAP = fade the opening gap to yesterday's close by noon."""
import numpy as np, pandas as pd, glob, warnings; warnings.filterwarnings("ignore")
C1 = 0.87e-4; R = []
import os; NEUTRAL = os.environ.get("NEUTRAL") == "1"   # second pass (added after the first run, see doc 535): a bar that touches both stop and target counts half each, and the entry bar is skipped. The first rule ("stop first", entry bar stop only) is harsh on tight trades on 5-minute bars.
def sim(o, h, l, c, i, side, e, stop, tgt=None, be=None, cost=C1):
    arr = isinstance(tgt, np.ndarray)
    for k in range(i, len(c)):
        t = tgt[k] if arr else tgt
        if NEUTRAL and k == i: continue
        hs = (l[k] <= stop) if side == 1 else (h[k] >= stop); ht = k > i and t is not None and ((h[k] >= t) if side == 1 else (l[k] <= t))
        rs = side * ((stop if k == i else (min(stop, o[k]) if side == 1 else max(stop, o[k]))) / e - 1) - 2 * cost
        if ht: tp_ = max(t, e) if side == 1 else min(t, e); rt = side * (tp_ / e - 1) - 2 * cost
        if hs and ht and NEUTRAL: return (rs + rt) / 2, .5
        if hs: return rs, 0
        if ht: return rt, 1
        if be is not None and ((h[k] >= be) if side == 1 else (l[k] <= be)): stop = max(stop, e) if side == 1 else min(stop, e)
    return side * (c[-1] / e - 1) - 2 * cost, np.nan
def add(name, day, ret, won=np.nan): R.append((name, day, day.year, ret * 1e4, won))
def first_break(h, l, o, i0, H, L, i1=None):
    i1 = len(h) if i1 is None else i1; up = np.where(h[i0:i1] > H)[0]; dn = np.where(l[i0:i1] < L)[0]; iu = up[0] + i0 if len(up) else 10 ** 9; idn = dn[0] + i0 if len(dn) else 10 ** 9
    if iu == idn: return None
    return (iu, 1, max(H, o[iu])) if iu < idn else (idn, -1, min(L, o[idn]))
def ret_family(tag, day, o, h, l, c, ir, icut, cost):
    """their IB algo: break of the first ir bars' range, then entry on the return to the edge"""
    H, L = h[:ir].max(), l[:ir].min(); W = H - L
    if W <= 0 or ir >= len(c) - 5: return
    fb = first_break(h, l, o, ir, H, L, icut)
    if not fb: return
    k, s, _ = fb; edge = H if s == 1 else L; back = np.where((l[k + 1:icut] <= edge) if s == 1 else (h[k + 1:icut] >= edge))[0]
    if not len(back): return
    j = back[0] + k + 1; e = min(edge, o[j]) if s == 1 else max(edge, o[j]); mid = (H + L) / 2; far = L if s == 1 else H
    if (s == 1 and e <= mid) or (s == -1 and e >= mid): return
    for nm, st, tg, be in (("1 stop mid, target 1x", mid, edge + s * W, None), ("2 stop far side, target 1x", far, edge + s * W, None), ("3 stop mid, target 2x", mid, edge + s * 2 * W, None), ("4 stop mid, target 1x, breakeven at 0.5x", mid, edge + s * W, edge + s * .5 * W)):
        r, w = sim(o, h, l, c, j, s, e, st, tg, be, cost); add(f"RET {tag} | {nm}", day, r, w)
def orb_family(tag, day, o, h, l, c, ir, cost, extra=None):
    H, L = h[:ir].max(), l[:ir].min(); W = H - L
    if W <= 0 or ir >= len(c) - 5: return None
    fb = first_break(h, l, o, ir, H, L)
    if not fb: return None
    k, s, e = fb; edge = H if s == 1 else L; mid = (H + L) / 2; far = L if s == 1 else H
    r1, _ = sim(o, h, l, c, k, s, e, far, None, None, cost); add(f"ORB {tag} | 1 stop far side, to the end", day, r1)
    r, w = sim(o, h, l, c, k, s, e, far, edge + s * .5 * W, None, cost); add(f"ORB {tag} | 2 stop far side, target 0.5x", day, r, w)
    r, w = sim(o, h, l, c, k, s, e, far, edge + s * W, edge + s * .5 * W, cost); add(f"ORB {tag} | 3 stop far side, target 1x, breakeven at 0.5x", day, r, w)
    r, w = sim(o, h, l, c, k, s, e, mid, edge + s * 2 * W, None, cost); add(f"ORB {tag} | 4 stop mid, target 2x", day, r, w)
    ra, _ = sim(o, h, l, c, k, s, e, far, edge + s * .5 * W, None, cost); rb, _ = sim(o, h, l, c, k, s, e, far, edge + s * 1.5 * W, None, cost); add(f"ORB {tag} | 5 two targets 0.5x and 1.5x, stop far side", day, (ra + rb) / 2)
    for nm, tg, st, tr in (("6 target 0.5x, stop 1.75x, breakeven after 0.3x (their prop-firm template shape)", .5, 1.75, .3), ("7 target 0.35x, stop 1.8x, breakeven after 0.4x (their crude-oil shape)", .35, 1.8, .4), ("8 target 1x, stop 1.1x, breakeven after 0.45x (their Dow Asia shape)", 1.0, 1.1, .45)):
        r, w = sim(o, h, l, c, k, s, e, e - s * st * W, e + s * tg * W, e + s * tr * W, cost); add(f"ORB {tag} | {nm}", day, r, w)
    return k, s, e, r1, W
# ================= New York, QQQ 1-minute
d = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59"); prev = None
for day, g in d.groupby(d.index.date):
    day = pd.Timestamp(day); mins = (g.index.hour * 60 + g.index.minute - 570).values
    if len(g) < 370 or mins[0] != 0: prev = (g.high.max(), g.low.min(), g.close.iloc[-1]) if len(g) > 200 else None; continue
    o, h, l, c, v = g.open.values, g.high.values, g.low.values, g.close.values, g.vol.values.astype(float); tp = (h + l + c) / 3; cv = np.maximum(np.cumsum(v), 1); vw = np.cumsum(tp * v) / cv; sdv = np.sqrt(np.maximum(np.cumsum(tp * tp * v) / cv - vw * vw, 0))
    ix = lambda m: int(np.searchsorted(mins, m)); i15, i25, i30, i60, i90, i150 = ix(15), ix(25), ix(30), ix(60), ix(90), ix(150)
    for nm, ir in (("NY 30m", i30), ("NY 60m", i60)): ret_family(nm, day, o, h, l, c, ir, i150, C1)
    ob = {}
    for nm, ir in (("NY 15m", i15), ("NY 25m", i25), ("NY 30m", i30), ("NY 60m", i60)): ob[nm] = orb_family(nm, day, o, h, l, c, ir, C1)
    # C15
    mv = c[i15 - 1] / o[0] - 1; sd = int(np.sign(mv)); ch, cl_ = h[:i15].max(), l[:i15].min()
    if sd != 0: r, _ = sim(o, h, l, c, i15, sd, o[i15], cl_ if sd == 1 else ch); add("C15 first 15m candle 0.2%+ : with it, stop candle end" if abs(mv) >= .002 else "C15 first 15m candle under 0.2%: with it, stop candle end", day, r)
    # V10
    e = o[i30]; dist = e / vw[i30 - 1] - 1
    if abs(dist) >= .001:
        s2 = -int(np.sign(dist)); r, w = sim(o, h, l, c, i30, s2, e, e * (1 + dist), vw); add("V10 10:00 back to VWAP (" + ("from above" if dist > 0 else "from below") + ")", day, r, w)
    # V11
    e = o[i90]; v10 = np.sign(c[i30 - 1] - vw[i30 - 1]); v11 = np.sign(e - vw[i90 - 1]); sg = sdv[i90 - 1]
    if v10 != 0 and v11 != 0 and sg > 0:
        z = abs(e - vw[i90 - 1]) / sg; cross = "cross" if v10 != v11 else "same side"; s3 = int(v11)
        if z < 1: r, w = sim(o, h, l, c, i90, -s3, e, vw[i90 - 1] + s3 * 2 * sg, vw); add(f"V11 11:00 {cross}, inside 1 dev: back to VWAP, stop 2 dev", day, r, w)
        elif z < 2: r, w = sim(o, h, l, c, i90, s3, e, vw[i90 - 1], vw + s3 * 2 * sdv); add(f"V11 11:00 {cross}, 1-2 dev: on to the 2-dev band, stop VWAP", day, r, w)
    # IBX
    if ob["NY 60m"]:
        k, s, e, r1, W = ob["NY 60m"]; Wp = W / o[0]; add("IBX first-hour break, first hour 0.6%+" if Wp >= .006 else "IBX first-hour break, first hour under 0.6%", day, r1)
        if sd != 0: add("IBX first-hour break WITH the first 15 minutes" if sd == s else "IBX first-hour break AGAINST the first 15 minutes", day, r1)
        if prev and Wp >= .006 and sd == s and abs(mv) >= .002 and ((s == 1 and o[0] > prev[0]) or (s == -1 and o[0] < prev[1])): add("IBX all trend signals agree", day, r1)
    if ob["NY 15m"]:
        k, s, e, r1, W = ob["NY 15m"]; Wp = W / o[0]; add("OBX 15m break " + ("matches" if s == sd else "against") + " the candle colour", day, r1); add("OBX 15m range " + ("under 0.4%" if Wp < .004 else ("0.4-0.6%" if Wp < .006 else "0.6%+")), day, r1)
    if prev and len(prev) == 3:
        PH, PL, PC = prev
        if PL <= o[0] <= PH:
            fbp = first_break(h, l, o, 0, PH, PL)
            if fbp: kk, ss, ee = fbp; add("PDX first break of yesterday's high/low (opened inside): with it, to the close", day, ss * (c[-1] / ee - 1) - 2 * C1); r, w = sim(o, h, l, c, kk, ss, ee, ee * (1 - ss * .004)); add("PDX first break of yesterday's high/low: with it, stop 0.4%, to the close", day, r)
        gp = o[0] / PC - 1
        if abs(gp) >= .001:
            i150 = ix(150); r, w = sim(o[:i150], h[:i150], l[:i150], c[:i150], 0, -int(np.sign(gp)), o[0], o[0] * (1 + gp), PC); add("GAP fade the opening gap to yesterday's close, equal stop, out by noon", day, r, w)
    prev = (g.high.max(), g.low.min(), c[-1])
# ================= Nasdaq futures 5-minute: overnight, London, Asia
C2 = 2 * C1; fs = sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz")) + ["data_nq_cache/nq_5m.csv"]; n = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); n.index = n.index.tz_convert("America/New_York")
n["m"] = n.index.hour * 60 + n.index.minute; n["sess"] = (n.index + pd.Timedelta(hours=8)).normalize().tz_localize(None)     # 16:00 on belongs to the next day
for day, g in n.groupby("sess"):
    if day.weekday() >= 5: continue
    A = lambda x: (x.open.values, x.high.values, x.low.values, x.close.values); m = g.m.values; ev = m >= 960
    asia = g[(ev & (m >= 1140)) | (~ev & (m < 180))]; lon = g[~ev & (m >= 180) & (m < 565)]; ny = g[~ev & (m >= 570) & (m < 960)]; on = g[ev | (m < 570)]
    if len(asia) >= 80:
        o, h, l, c = A(asia); ret_family("Asia 60m", day, o, h, l, c, 12, 30, C2); orb_family("Asia 15m", day, o, h, l, c, 3, C2)
    if len(lon) >= 60:
        o, h, l, c = A(lon); ret_family("London 15m", day, o, h, l, c, 3, 18, C2); ret_family("London 60m", day, o, h, l, c, 12, 30, C2); orb_family("London 10m", day, o, h, l, c, 2, C2)
    # ENG: 30-minute candles 19:00-04:00
    e30 = g[(ev & (m >= 1140)) | (~ev & (m < 240))]
    if len(e30) >= 90:
        o, h, l, c = A(e30); nb = len(c) // 6
        for b in range(1, nb - 1):
            po, pc = o[(b - 1) * 6], c[b * 6 - 1]; co, cc = o[b * 6], c[b * 6 + 5]; hi, lo = h[b * 6:b * 6 + 6].max(), l[b * 6:b * 6 + 6].min(); rg = hi - lo
            if rg > 0 and np.sign(cc - co) == -np.sign(pc - po) != 0 and max(co, cc) >= max(po, pc) and min(co, cc) <= min(po, pc):
                s = int(np.sign(cc - co)); j = b * 6 + 6; e = o[j]
                for nm, x in (("1 target 1 candle range", 1.0), ("2 target 1.5 candle ranges", 1.5)): r, w = sim(o, h, l, c, j, s, e, e - s * rg, e + s * x * rg, None, C2); add(f"ENG Asia 30m engulfing | {nm}, stop 1 range", day, r, w)
    # ON: overnight range
    if len(on) >= 100 and len(ny) >= 70:
        H, L = on.high.max(), on.low.min(); W = H - L; o, h, l, c = A(ny); e = o[0]
        if W > 0 and L <= e <= H:
            q = (e - L) / W
            if q >= .75 and H > e: r, w = sim(o, h, l, c, 0, 1, e, e - (H - e), H); add("ON open in the top quarter: buy to the overnight high, 1:1", day, r, w)
            elif q <= .25 and e > L: r, w = sim(o, h, l, c, 0, -1, e, e + (e - L), L); add("ON open in the bottom quarter: sell to the overnight low, 1:1", day, r, w)
            elif .5 <= q < .75: r, w = sim(o, h, l, c, 0, 1, e, e - (H - e), H); add("ON upper-middle quarter: buy to the overnight high, 1:1", day, r, w)
            elif .25 < q < .5: r, w = sim(o, h, l, c, 0, -1, e, e + (e - L), L); add("ON lower-middle quarter: sell to the overnight low, 1:1", day, r, w)
            fb = first_break(h, l, o, 0, H, L)
            if fb:
                k, s, e2 = fb
                for nm, x in (("target 0.2x, stop 0.2x", .2), ("target 0.5x, stop 0.5x", .5)): r, w = sim(o, h, l, c, k, s, e2, e2 - s * x * W, e2 + s * x * W); add(f"ON first break of the overnight range: {nm}", day, r, w)
                r, w = sim(o, h, l, c, k, s, e2, (H + L) / 2); add("ON first break of the overnight range: stop midpoint, to the close", day, r)
T = pd.DataFrame(R, columns=["trade", "day", "y", "bp", "won"]); T.to_csv("runs/research/maps/edgeful_threads_trades" + ("_neutral" if NEUTRAL else "") + ".csv.gz", index=False)
def ts(x): return x.mean() / (x.std() / len(x) ** .5) if len(x) > 5 and x.std() > 0 else np.nan
rows = []
for nm, X in T.groupby("trade"):
    ys = sorted(X.y.unique()); half = ys[len(ys) // 2]; a, b = X[X.y < half], X[X.y >= half]; yr = X.groupby("y").bp.sum(); w = X.won.dropna(); t = ts(X.bp)
    ok = len(X) >= 60 and X.bp.mean() > 0 and a.bp.mean() > 0 and b.bp.mean() > 0 and t >= 2 and (yr > 0).mean() >= .6
    rows.append(dict(trade=nm, n=len(X), per_year=round(len(X) / len(ys)), bp=X.bp.mean(), t=t, h1=a.bp.mean(), h2=b.bp.mean(), yrs_up=f"{(yr>0).sum()}/{len(yr)}", profitable=(X.bp > 0).mean(), target_hit=w.mean() if len(w) > 20 else np.nan, y2026=X[X.y == 2026].bp.mean(), total_pct=X.bp.sum() / 100, PASS="PASS" if ok else ""))
S = pd.DataFrame(rows); S.to_csv("runs/research/maps/edgeful_threads_summary" + ("_neutral" if NEUTRAL else "") + ".csv", index=False); pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 70)
print(f"{len(S)} trade lines; passes {int((S.PASS=='PASS').sum())}; chance would give about {0.025*len(S):.0f} at t 2 before the other marks\n")
print(S.round({"bp": 1, "t": 1, "h1": 1, "h2": 1, "profitable": 2, "target_hit": 2, "y2026": 1, "total_pct": 0}).to_string(index=False))
