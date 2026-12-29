"""Doc 515 - MAP (no rule): what separates a real break up out of a range from a false start, using only what is visible at the time?
Docs 513-514: the first 1-hour close above an established range is nearly as reliable as the slow confirmation and far nearer the edge, but as a fixed rule
the better price is paid back by false starts. A trader watching can often tell the two apart. Measure what they would see.
EVENT: first 1-hour close above the top of a live range (scanner v2 ranges, 4-hour), one per range per two days, 18 markets, 15-minute data, 2020-26.
OUTCOME from the event's close, in range-heights: REAL = a whole range-height further before price is back at the old middle; FALSE = back at the middle
first; WIN = 0.3 further before 0.3 back; move after 4 days. For the two 'wait and see' features the outcome is measured again from the later bar.
FEATURES, all known at the breaking hour's close unless stated:
  vol     break-hour volume / average volume of the same hour of day over the last 20 days
  bar     break-hour high-low / average hourly range of the last 4 days;   clo = where the hour closed in its own high-low
  ext     how far beyond the edge the hour closed (range-heights)
  from    where price was 24 hours earlier (position in the range);   base = lowest low of the last 24h as a position in the range
  tries   earlier hourly closes above the top in the last 7 days;   tops = swing highs at the top confirmed BEFORE the event (first run read the range's
          final count, which is hindsight: void);   wid = range height / 4-hour ATR
  sess    UTC hour bucket;   trend = daily EMA50 above EMA200;   d20 = distance above the daily EMA20 in daily ATRs
  pre     move over the 30 days before the range began;  btc24 = Bitcoin over the 24h to the break (altcoins);  others = same-group markets breaking up in the 3 days before
  LATER:  hold1 = the next hour also closes above the top and its low stays above the top (measured from that close)
          retest = within 24h price comes back to within 0.05 of the top; held = the hour that touched closes back above the top (measured from that close)
No stops, targets or costs: this is a map."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S; from map_break_confirmation_speed import M, m15
import builtins
def outcome(H, L, C, k, px, w, mid, N):
    win = full = None
    for q in range(k + 1, min(k + 1537, N)):
        fav = (H[q] - px) / w; adv = (L[q] - px) / w
        if win is None:
            if adv <= -0.3: win = False
            elif fav >= 0.3: win = True
        if full is None:
            if L[q] <= mid: full = False
            elif fav >= 1.0: full = True
        if win is not None and full is not None: break
    return win, full is True, full is False, (C[min(k + 384, N - 1)] - px) / w
if __name__ == "__main__":
    rows = []; b_ = m15("BTCUSDT").close; BTC = b_ / b_.shift(96) - 1
    for name, grp in M.items():
        d = m15(name); d4 = d.resample("4h").agg(S.AGG).dropna(); dd = d.resample("1D").agg(S.AGG).dropna(); cl, cur, X = S.walk(d4); t4 = d4.index; H, L, C, V = d.high.values, d.low.values, d.close.values, d.vol.values; t = d.index; N = len(C)
        e1 = t.minute.values == 45; hr = t.hour.values
        BT = BTC if (grp == "crypto" and name != "BTCUSDT") else None
        hv = pd.Series(V, index=t).rolling(4).sum(); same = hv.groupby([t.hour, t.minute]).transform(lambda s: s.shift(1).rolling(20, min_periods=8).mean()).values; hv = hv.values
        hh = pd.Series(H).rolling(4).max().values; hl = pd.Series(L).rolling(4).min().values; hrng = hh - hl; avr = pd.Series(np.where(e1, hrng, np.nan)).rolling(384, min_periods=40).mean().ffill().shift(4).values
        e50 = dd.close.ewm(span=50, adjust=False).mean(); e200 = dd.close.ewm(span=200, adjust=False).mean(); e20 = dd.close.ewm(span=20, adjust=False).mean(); datr = (dd.high - dd.low).rolling(14).mean()
        day = t.normalize(); up = (e50 > e200).shift(1).reindex(day, method="ffill").fillna(False).values; E20 = e20.shift(1).reindex(day, method="ffill").values; DA = datr.shift(1).reindex(day, method="ffill").values
        print(f"{name}: {len(cl)} ranges", flush=True)
        for r in cl:
            RH, RL = r["RH"], r["RL"]; w = RH - RL; mid = (RH + RL) / 2; a = t.searchsorted(t4[r["det"]] + pd.Timedelta(hours=4)); b = min(t.searchsorted(t4[r["end"]] + pd.Timedelta(hours=4)), N - 1); last = -999
            for k in range(max(a, 700), b + 1):
                if not (e1[k] and C[k] > RH and C[k - 4] <= RH) or k - last < 192 or k + 800 >= N: continue
                last = k; px = C[k]; win, real, false, f4 = outcome(H, L, C, k, px, w, mid, N)
                tries = int(sum(1 for j in range(k - 4, k - 672, -4) if C[j] > RH and C[j - 4] <= RH))
                o = dict(mkt=name, grp=grp, t=t[k], win=win, real=real, false=false, f4=f4, vol=hv[k] / same[k] if same[k] > 0 else np.nan, bar=hrng[k] / avr[k] if avr[k] > 0 else np.nan, clo=(C[k] - hl[k]) / hrng[k] if hrng[k] > 0 else np.nan,
                         ext=(px - RH) / w, frm=(C[k - 96] - RL) / w, base=(L[k - 96:k + 1].min() - RL) / w, tries=tries, tops=int(((X["H"][X["shi"]] >= RH - 0.2 * w) & (X["shi"] >= r["s0"]) & (X["shi"] + S.PIV <= t4.searchsorted(t[k], side="right") - 2)).sum()), wid=w / X["A"][r["det"]], hour=hr[k], trend=bool(up[k]), d20=(px - E20[k]) / DA[k] if DA[k] > 0 else np.nan, age=(t[k] - t4[r["s0"]]).days, pre=(X["C"][r["s0"]] - X["C"][max(r["s0"] - 180, 0)]) / w, btc24=float(BT.asof(t[k])) if BT is not None else np.nan)
                k1 = k + 4; ok = C[k1] > RH and L[k1 - 3:k1 + 1].min() > RH; o["hold1"] = bool(ok)
                w1, r1, fl1, g4 = outcome(H, L, C, k1, C[k1], w, mid, N); o.update(h_win=w1, h_real=r1, h_false=fl1, h_f4=g4, h_ext=(C[k1] - RH) / w)
                rt = None
                for q in range(k + 1, k + 97):
                    if L[q] <= RH + 0.05 * w: rt = q; break
                if rt is None: o["retest"] = "none in 24h"
                else:
                    qe = rt + (3 - (rt % 4 - (k % 4) + 4) % 4 + 0) if False else rt
                    while not e1[qe]: qe += 1
                    held = C[qe] > RH; o["retest"] = "held" if held else "lost"; w2, r2, fl2, g2 = outcome(H, L, C, qe, C[qe], w, mid, N); o.update(r_win=w2, r_real=r2, r_false=fl2, r_f4=g2, r_ext=(C[qe] - RH) / w, r_hours=(qe - k) / 4)
                rows.append(o)
    T = pd.DataFrame(rows); T.to_csv("runs/research/maps/real_vs_false_breaks.csv", index=False)
else: T = None
def show(T):
    T["t"] = pd.to_datetime(T.t, utc=True); P1 = T.t < "2024"
    T["others"] = [int(((T.grp == g) & (T.mkt != m) & (T.t < x) & (T.t >= x - pd.Timedelta(days=3))).groupby(T.mkt).any().sum()) for g, m, x in zip(T.grp, T.mkt, T.t)]
    def ln(g, p=""): return f"{len(g):4d} | REAL {g[p + 'real'].mean():4.0%} FALSE {g[p + 'false'].mean():4.0%} | WIN {g[p + 'win'].mean():4.0%} | 4d {g[p + 'f4'].mean():+.2f} | 2020-23 REAL {g[P1[g.index]][p + 'real'].mean():4.0%} 2024-26 {g[~P1[g.index]][p + 'real'].mean():4.0%} | crypto {g[g.grp == 'crypto'][p + 'real'].mean():4.0%} index {g[g.grp == 'index'][p + 'real'].mean():4.0%} met/oil {g[g.grp == 'metals/oil'][p + 'real'].mean():4.0%}" if len(g) >= 25 else f"{len(g):4d} (too few)"
    print(f"\nHOURLY UP-BREAKS {len(T)}; by group {T.grp.value_counts().to_dict()}\n  ALL                      {ln(T)}")
    def cut(col, edges, labs, title):
        print(f"\n{title}"); b = pd.cut(T[col], edges, labels=labs)
        for l in labs: print(f"  {l:24s} {ln(T[b == l])}")
    inf = np.inf
    cut("vol", [-inf, 0.8, 1.3, 2.0, 3.5, inf], ["under 0.8x usual", "0.8-1.3x", "1.3-2x", "2-3.5x", "over 3.5x"], "VOLUME of the break hour against the usual for that hour")
    cut("bar", [-inf, 0.8, 1.3, 2.0, 3.0, inf], ["small (<0.8)", "0.8-1.3", "1.3-2", "2-3", "very large (>3)"], "SIZE of the break hour against the average hourly range")
    cut("clo", [-inf, 0.5, 0.75, 0.9, inf], ["closed in lower half", "0.5-0.75", "0.75-0.9", "closed at its high (>0.9)"], "WHERE the break hour closed in its own range")
    cut("ext", [-inf, 0.02, 0.05, 0.1, 0.2, inf], ["barely over (<0.02)", "0.02-0.05", "0.05-0.1", "0.1-0.2", "far over (>0.2)"], "HOW FAR beyond the top the hour closed (range-heights)")
    cut("frm", [-inf, 0.5, 0.75, 0.9, inf], ["from the lower half", "0.5-0.75", "0.75-0.9", "already at the top (>0.9)"], "WHERE price was 24 hours earlier")
    cut("base", [-inf, 0.5, 0.7, 0.85, inf], ["low under the middle", "0.5-0.7", "0.7-0.85", "tight under the top (>0.85)"], "LOWEST low of the last 24 hours (position in the range): how tight the base under the top")
    cut("tries", [-1, 0, 1, 3, 99], ["first attempt this week", "second", "third or fourth", "fifth or later"], "ATTEMPTS: earlier hourly closes above the top in the last 7 days")
    cut("tops", [-1, 2, 3, 4, 6, 99], ["top held twice or less", "3 times", "4 times", "5-6", "7 or more"], "HOW OFTEN the top had held before (scanner count)")
    cut("wid", [0, 4, 6, 9, 99], ["narrow (<4 ATR)", "4-6", "6-9", "wide (>9)"], "RANGE HEIGHT in 4-hour ATRs")
    cut("age", [0, 14, 25, 45, 999], ["under 2 weeks", "2-3.5 weeks", "3.5-6 weeks", "over 6 weeks"], "AGE of the range")
    cut("hour", [-1, 6, 12, 15, 20, 23], ["00-06 UTC (Asia)", "07-12 (Europe)", "13-15 (US open)", "16-20 (US afternoon)", "21-23 (late)"], "TIME of the break (UTC)")
    cut("d20", [-inf, 0, 1, 2, 3.5, inf], ["below the daily EMA20", "0-1 ATR above", "1-2", "2-3.5", "stretched (>3.5)"], "DISTANCE above the daily EMA20 in daily ATRs")
    cut("pre", [-inf, -1, -0.25, 0.25, 1, inf], ["fell hard into the range", "fell", "flat", "rose", "rose hard into the range"], "WHAT CAME BEFORE the range: move over the 30 days before it began (range-heights)")
    cut("btc24", [-inf, -0.01, 0.01, 0.03, inf], ["BTC down over 1% on the day", "BTC flat", "BTC up 1-3%", "BTC up over 3%"], "ALTCOINS ONLY: Bitcoin's move over the 24 hours to the break")
    cut("others", [-1, 0, 1, 3, 99], ["alone", "one other", "2-3 others", "4 or more others"], "COMPANY: other markets of the same group with an hourly up-break in the 3 days before")
    print("\nDAILY TREND (EMA50 against EMA200)"); print(f"  up                       {ln(T[T.trend])}"); print(f"  down                     {ln(T[~T.trend])}")
    print("\nWAIT ONE HOUR: does the next hour stay wholly above the top? (outcome measured from that later close)")
    for lab, m in (("next hour held above", T.hold1), ("next hour dipped back", ~T.hold1)): g = T[m]; print(f"  {lab:24s} {ln(g, 'h_')} | entry {g.h_ext.mean():+.2f} beyond")
    print("\nFIRST RETEST of the top within 24 hours (outcome measured from the close of the hour that touched)")
    for lab in ("held", "lost", "none in 24h"):
        g = T[T.retest == lab]; print(f"  {lab:24s} {ln(g, 'r_') if lab != 'none in 24h' else ln(g)}" + (f" | entry {g.r_ext.mean():+.2f} beyond, {g.r_hours.median():.0f}h after" if lab != "none in 24h" else " (measured from the break)"))
    print("\nCOMBINATIONS (chosen before looking, from what traders describe)")
    for lab, m in (("tight base + first/second try", (T.base > 0.7) & (T.tries <= 1)), ("tight base + uptrend", (T.base > 0.7) & T.trend), ("tight base + uptrend + volume >1.3x", (T.base > 0.7) & T.trend & (T.vol > 1.3)),
                   ("spike from below middle, big bar", (T.base < 0.5) & (T.bar > 2)), ("uptrend + volume >2x + closed at high", T.trend & (T.vol > 2) & (T.clo > 0.75)), ("downtrend + fifth try or later", ~T.trend & (T.tries >= 4))):
        print(f"  {lab:36s} {ln(T[m])}")
if __name__ == "__main__": show(T)
