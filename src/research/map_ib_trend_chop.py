"""Doc 534 - MAP: the first hour's range ("initial balance", IB) on the Nasdaq: trend day or chop day? DK 31 Dec 2026 12:31 forwarded edgeful's post
("how to tell if $NQ will trend or chop by 10:30 am", 2026 only: 238 of 255 sessions broke one side of the 60-minute IB; in 204 of the 238 the other
side held; opened outside yesterday's range (118): the far side of yesterday's range held 89%; opened inside (137): broke only one side 73.7%).
RECORD FIRST: not in the record. Doc 518/288 = the 5-minute opening range (weak, +0.08R). Doc 504 = named price levels. This is the 60-minute range.
Rules fixed before the run. QQQ 1-minute (Alpaca, clean file), New York cash hours, full sessions only, 2016-Nov 2026. Cost 0.87bp a side (IG US Tech 100).
PART 1 - reproduce the counts, every year: IB = high/low of 09:30-10:29. After 10:30: did price trade beyond the IB high or low; which side first; did
 the other side also break (a "chop" day) or hold ("trend"). Open against yesterday's cash-hours high/low: outside or inside; what broke.
PART 2 - is it money? A count of "the other side held" is not a profit: the far side is a full range away. Trades, all exit 15:59:
 A. IB BREAKOUT: stop order at the IB high and low from 10:30; first one hit is the trade (fill at the level, or the bar's open if it gaps through);
    stop at the other side of the IB. Variant A2: stop at the IB midpoint. One trade a day.
 B. Control: same entry time and stop distance, direction by coin flip (200 draws).
 C. FADE THE FIRST BREAK: sell the IB high / buy the IB low break instead, stop one IB-width beyond, exit at the IB midpoint or 15:59 (the "it is usually
    a range" view), to see which side of the level the money is on.
 Splits known at entry (the post's five clues, as far as they can be read from the picture): open outside / inside yesterday's range, and break in the
 direction of the gap or against it; IB width against its own 14-day average (narrow under 0.75x, wide over 1.25x); time of the break (before noon /
 after); where 10:30 closed inside the IB (upper / lower third) against the break side; the first 15-minute candle's direction against the break side.
 Periods: 2016-22 and 2023-26, and 2026 alone (the post's sample).
PASS MARKS for a lead worth building: after cost, positive in both periods, t of 2 or more on daily results, better than the coin flip by 2 standard
 errors, and at least 6 of 11 years positive. A map: anything that passes is then built properly and sent to the independent checker."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
d = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59"); COST = 0.87e-4
rng = np.random.default_rng(11); rows = []; prev = None
for day, g in d.groupby(d.index.date):
    if len(g) < 370 or g.index[0].strftime("%H:%M") != "09:30": prev = None if len(g) < 200 else (g.high.max(), g.low.min(), g.close.iloc[-1]); continue
    ib = g.between_time("09:30", "10:29"); r = g.between_time("10:30", "15:59")
    if len(ib) < 55 or len(r) < 300: prev = (g.high.max(), g.low.min(), g.close.iloc[-1]); continue
    H, L = ib.high.max(), ib.low.min(); W = H - L; o = g.open.iloc[0]; c1030 = ib.close.iloc[-1]; cl = g.close.iloc[-1]
    hi = (r.high.values > H); lo = (r.low.values < L); ih = hi.argmax() if hi.any() else -1; il = lo.argmax() if lo.any() else -1
    if ih >= 0 and il >= 0 and ih == il: first = 0; both = True; ie = ih      # same minute: unknowable order
    elif ih >= 0 and (il < 0 or ih < il): first = 1; ie = ih; both = il >= 0
    elif il >= 0: first = -1; ie = il; both = ih >= 0
    else: first = None; both = False; ie = -1
    x = dict(day=pd.Timestamp(day), y=pd.Timestamp(day).year, W=W / o, H=H, L=L, first=first, both=both, broke=first is not None, f15=np.sign(ib.close.iloc[14] - o), pos1030=(c1030 - L) / W if W > 0 else .5)
    if prev: x.update(gap_out=1 if o > prev[0] else (-1 if o < prev[1] else 0), y_hi_broke=g.high.max() > prev[0], y_lo_broke=g.low.min() < prev[1], gapdir=np.sign(o - prev[2]))
    if first in (1, -1) and W > 0:
        s = first; lvl = H if s == 1 else L; bar = r.iloc[ie]; e = bar.open if (s == 1 and bar.open > lvl) or (s == -1 and bar.open < lvl) else lvl; rest = r.iloc[ie:]; x["t_break"] = rest.index[0].hour + rest.index[0].minute / 60
        def run(sd, e, stop, tgt=None):
            risk = abs(e - stop); px = cl
            for k in range(len(rest)):
                b = rest.iloc[k]
                if k > 0 or True:
                    if (sd == 1 and b.low <= stop) or (sd == -1 and b.high >= stop):
                        if k == 0 and ((sd == 1 and b.close > stop) or (sd == -1 and b.close < stop)) and not ((sd == 1 and b.low <= stop and b.open <= e) or (sd == -1 and b.high >= stop and b.open >= e)): pass
                        px = min(stop, b.open) if (sd == 1 and k > 0) else (max(stop, b.open) if (sd == -1 and k > 0) else stop); break
                    if tgt is not None and ((sd == 1 and b.high >= tgt) or (sd == -1 and b.low <= tgt)): px = tgt; break
            ret = sd * (px / e - 1) - 2 * COST; return ret, ret / (risk / e)
        x["A_bp"], x["A_R"] = run(s, e, L if s == 1 else H); x["A_bp"] *= 1e4
        mid = (H + L) / 2; a2 = run(s, e, mid); x["A2_bp"] = a2[0] * 1e4; x["A2_R"] = a2[1]
        cf = [run(sd, e, e - sd * W)[0] for sd in rng.choice([1, -1], 20)]; x["B_bp"] = np.mean(cf) * 1e4
        c = run(-s, e, e + s * W, tgt=mid); x["C_bp"] = c[0] * 1e4; x["C_R"] = c[1]
        x["to_close_bp"] = s * (cl / e - 1) * 1e4
    rows.append(x); prev = (g.high.max(), g.low.min(), g.close.iloc[-1])
T = pd.DataFrame(rows); T["Wrel"] = T.W / T.W.rolling(14).mean().shift(1); T.to_csv("runs/research/maps/ib_trend_chop.csv", index=False)
def ts(x): x = x.dropna(); return x.mean() / (x.std() / len(x) ** .5) if len(x) > 5 else np.nan
print("PART 1 - counts by year (QQQ)");
for y, g in list(T.groupby("y")) + [("all", T)]:
    b = g[g.broke]; one = b[~b.both]; ins = g[g.get("gap_out") == 0]; out = g[g.get("gap_out").isin([1, -1])]
    far = ((out.gap_out == 1) & ~out.y_lo_broke) | ((out.gap_out == -1) & ~out.y_hi_broke); oneside = (ins.y_hi_broke ^ ins.y_lo_broke)
    print(f"  {y}: sessions {len(g)} | broke an IB side {len(b)} ({len(b)/len(g):.0%}) | other side held {len(one)} of {len(b)} ({len(one)/max(len(b),1):.0%}) | opened outside yesterday {len(out)}: far side held {far.mean():.0%} | inside {len(ins)}: one side only {oneside.mean():.0%}, neither {(~ins.y_hi_broke & ~ins.y_lo_broke).mean():.0%}")
B = T[T.first.isin([1, -1])].copy()
def line(lab, X):
    if len(X) < 30: return
    a, b_ = X[X.y <= 2022], X[X.y >= 2023]; yrs = X.groupby("y").A_bp.sum();
    print(f"  {lab:46s} n {len(X):4d} | A breakout {X.A_bp.mean():+5.1f}bp ({X.A_R.mean():+.3f}R, won {(X.A_bp>0).mean():.0%}, t {ts(X.A_bp):+.1f}; 16-22 {a.A_bp.mean():+5.1f} / 23-26 {b_.A_bp.mean():+5.1f}; yrs+ {(yrs>0).sum()}/{len(yrs)}) | A2 mid-stop {X.A2_bp.mean():+5.1f} | coin {X.B_bp.mean():+5.1f} (diff t {ts(X.A_bp-X.B_bp):+.1f}) | C fade {X.C_bp.mean():+5.1f} (won {(X.C_bp>0).mean():.0%}; {a.C_bp.mean():+.1f}/{b_.C_bp.mean():+.1f}) | break-to-close {X.to_close_bp.mean():+5.1f}")
print("\nPART 2 - trades, after cost, bp of price per trade"); line("ALL first breaks", B); line("2026 only (the post's sample)", B[B.y == 2026])
line("other side held (hindsight, not tradeable)", B[~B.both]); line("other side broke too (hindsight)", B[B.both])
print(" by clue (known at entry):")
line("opened outside yesterday, break WITH the gap", B[(B.gap_out != 0) & (B.gap_out == B["first"])]); line("opened outside yesterday, break AGAINST the gap", B[(B.gap_out != 0) & (B.gap_out == -B["first"])]); line("opened inside yesterday's range", B[B.gap_out == 0])
line("narrow IB (under 0.75x its 14-day average)", B[B.Wrel < .75]); line("normal IB", B[(B.Wrel >= .75) & (B.Wrel <= 1.25)]); line("wide IB (over 1.25x)", B[B.Wrel > 1.25])
line("break before noon", B[B.t_break < 12]); line("break noon to 14:00", B[(B.t_break >= 12) & (B.t_break < 14)]); line("break after 14:00", B[B.t_break >= 14])
line("10:30 close in the third nearest the break", B[((B["first"] == 1) & (B.pos1030 > 2 / 3)) | ((B["first"] == -1) & (B.pos1030 < 1 / 3))]); line("10:30 close in the far third", B[((B["first"] == 1) & (B.pos1030 < 1 / 3)) | ((B["first"] == -1) & (B.pos1030 > 2 / 3))])
line("first 15 minutes WITH the break", B[B.f15 == B["first"]]); line("first 15 minutes AGAINST the break", B[B.f15 == -B["first"]])
line("up breaks", B[B["first"] == 1]); line("down breaks", B[B["first"] == -1])
print("\n by year, all first breaks: " + " | ".join(f"{y} {g.A_bp.mean():+.1f}bp n{len(g)}" for y, g in B.groupby("y")))
print(" how often the other side held, by clue: " + " | ".join(f"{k} {(~X.both).mean():.0%}" for k, X in (("all", B), ("with gap", B[(B.gap_out != 0) & (B.gap_out == B['first'])]), ("against gap", B[(B.gap_out != 0) & (B.gap_out == -B['first'])]), ("inside", B[B.gap_out == 0]), ("narrow IB", B[B.Wrel < .75]), ("wide IB", B[B.Wrel > 1.25]), ("before noon", B[B.t_break < 12]), ("after 14:00", B[B.t_break >= 14]))))
