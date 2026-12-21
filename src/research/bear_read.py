"""Doc 405 - a general read that has to survive history's bear markets. DK 21 Dec 16:38-16:39 (Barbados), on doc 404: "This basically just says stocks go up,
which is hopeless advice and disproven by history" / "And you saying that combinations of indicators are pointless is not helpful".
HE IS RIGHT ON BOTH. Doc 404 asked the wrong question of the right data: it scored combinations on whether they forecast next month's return, on a test
period (2013-2026) that was one long bull market. In such a window "up" always wins and every warning indicator looks wrong. A read is for telling a bull
market from a bear market and getting the big turns roughly right. That needs many bear markets, so this uses 1928-2026: 1929-32, 1937, the 1940s, 1957,
1962, 1966, 1969-70, 1973-74, 1980-82, 1987, 2000-02, 2007-09, 2020, 2022.
QUESTION: which COMBINATION of indicators best separates bull from bear, judged by what it would have done to someone who followed it - how much of each
bear market it avoided, how much of each recovery it kept, and what it cost in the bull markets - choosing the combination only from the past at each point.
DATA: S&P 500 daily 1928-Nov 2026 (data_hist + data_daily), month-end decisions. Shiller monthly (earnings, inflation, 10-year yield, CAPE) to 2023, lagged
for publication. Yield curve from 1977, credit spread from 1987, VIX from 1990.
THIRTEEN WARNING FLAGS (1 = bearish), fixed now:
 PRICE  F1 close below its 10-month average; F2 12-month return negative; F3 50-day average below the 200-day; F4 more than 10% below the 12-month high;
        F5 6-month return negative; F6 21-day volatility above the 80th percentile of the last ten years.
 VALUE  F7 CAPE above the 80th percentile of all history to date.
 MONEY  F8 10-year yield up more than 1 point in 12 months; F9 inflation above 5%; F10 yield curve inverted at any time in the last 12 months;
        F11 credit spread above its 12-month average; F12 VIX above 25.
 PROFITS F13 real earnings lower than 12 months before.
A COMBINATION = a set of 1 to 4 flags and a number k: the read is BEARISH when at least k of the set are on, else BULLISH. Following it = hold the index
when bullish, hold cash (no return counted) when bearish; 10bp per switch; decided at a month-end, acted on from the next month. Dividends and interest are
left out on both sides.
SCORE = annual growth divided by the worst fall (so a combination must both keep the gains and avoid the collapses; pure "always in" scores low).
HONEST CHOICE (walk-forward): at the start of each decade from 1950 the best-scoring combination on ALL data before that date is chosen (flags need 20 years
of history to be eligible; registered as 25, which left nothing eligible in 1950 - corrected before any result was seen) and followed for the next ten years. The stitched 1950-2026 record never uses a combination chosen with knowledge of the years
it is judged on. Beside it, for comparison and fixed in advance: always holding; F1 alone (the well-known 10-month rule); MAJORITY of the six price flags;
"TWO KINDS" = bearish when a price flag (F1) AND at least one non-price flag (F7-F13) are both on.
REPORTED: growth, worst fall, score, share of time invested, switches per decade; for every market fall of 20% or more (month-end), what the follower
lost over the same months, and what he made in the 12 months after the low against the market; the average 12-month market return after bullish and after
bearish reads. Then the combination chosen at 2020 is run unchanged on 15 other stock indices 2000-2026 and on Bitcoin (price flags only where the others
do not exist). PASS = the walk-forward record beats always-holding on score AND avoids at least half of the average bear-market loss AND is invested at
least 60% of the time. Not final until independently rebuilt."""
import itertools, numpy as np, pandas as pd
def spx_daily():
    h = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True)["Close"].astype(float); d = pd.read_csv("data_daily/SPX.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize()
    s = pd.concat([h, d.close.astype(float)[d.index > h.index[-1]]]); return s[~s.index.duplicated()].dropna()
def price_flags(c):
    m = c.resample("ME").last().dropna(); F = pd.DataFrame(index=m.index)
    F["F1 below 10-month avg"] = m < m.rolling(10).mean(); F["F2 12m return < 0"] = m < m.shift(12); F["F3 50d below 200d"] = (c.rolling(50).mean() < c.rolling(200).mean()).resample("ME").last().reindex(m.index)
    F["F4 >10% off 12m high"] = m < 0.9 * c.rolling(252).max().resample("ME").last().reindex(m.index); F["F5 6m return < 0"] = m < m.shift(6)
    v = np.log(c).diff().rolling(21).std(); F["F6 volatility high"] = (v > v.rolling(2520, min_periods=1260).quantile(0.8)).resample("ME").last().reindex(m.index)
    ok = pd.DataFrame({k: True for k in F}, index=m.index); ok.iloc[:14] = False; ok.loc[:m.index[min(72, len(m) - 1)], "F6 volatility high"] = False
    return m, F.fillna(False).astype(bool), ok
def all_flags(c):
    m, F, ok = price_flags(c); sh = pd.read_csv("data_hist/shiller_monthly.csv"); sh = sh[pd.to_numeric(sh.Date, errors="coerce").notna()].copy()
    d = sh.Date.astype(float); sh.index = pd.to_datetime(dict(year=d.astype(int), month=((d - d.astype(int)) * 100).round().astype(int).clip(1, 12), day=1)) + pd.offsets.MonthEnd(0)
    num = lambda k: pd.to_numeric(sh[k], errors="coerce"); cape = num("CAPE").shift(1); gs = num("Rate GS10").shift(1); cpi = num("CPI").shift(2); re = (num("E") / num("CPI")).shift(3)
    X = pd.DataFrame(index=m.index); al = lambda s: s.reindex(m.index)
    X["F7 CAPE high"] = al(cape > cape.expanding(min_periods=240).quantile(0.8)); X["F8 10y yield +1pt"] = al(gs - gs.shift(12) > 1.0); X["F9 inflation > 5%"] = al(cpi / cpi.shift(12) - 1 > 0.05); X["F13 earnings falling"] = al(re < re.shift(12))
    okx = pd.DataFrame({k: al(pd.Series(True, index=sh.index)).fillna(False) & X[k].notna() for k in X}, index=m.index)
    fr = lambda n: pd.to_numeric(pd.read_csv(f"data_macro/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
    yc = fr("T10Y2Y"); X["F10 curve inverted <12m"] = (yc < 0).resample("ME").max().rolling(12).max().reindex(m.index) > 0; okx["F10 curve inverted <12m"] = pd.Series(m.index >= yc.index[0] + pd.DateOffset(months=12), index=m.index)
    ba = fr("BAA10Y").resample("ME").last(); X["F11 credit widening"] = (ba > ba.rolling(12).mean()).reindex(m.index); okx["F11 credit widening"] = pd.Series(m.index >= ba.index[0] + pd.DateOffset(months=12), index=m.index)
    vx = fr("VIXCLS").resample("ME").last(); X["F12 VIX > 25"] = (vx > 25).reindex(m.index); okx["F12 VIX > 25"] = pd.Series(m.index >= vx.index[0], index=m.index)
    for k in ("F7 CAPE high", "F8 10y yield +1pt", "F9 inflation > 5%", "F13 earnings falling"):      # Shiller file ends 2023: carry the last reading forward and say so
        X[k] = X[k].ffill()
        okx[k] = okx[k] | (m.index > sh.index[-1])
    F = pd.concat([F, X.fillna(False).astype(bool)], axis=1); ok = pd.concat([ok, okx.fillna(False).astype(bool)], axis=1); return m, F, ok
def follow(m, bear):
    r = m.pct_change().fillna(0.0); pos = (~bear).shift(1).fillna(True).astype(float); return r * pos - pos.diff().abs().fillna(0.0) * 0.001, pos
def score(x):
    if len(x) < 24: return (0, 0, 0)
    eq = (1 + x).cumprod(); g = eq.iloc[-1] ** (12 / len(x)) - 1; dd = (eq / eq.cummax() - 1).min(); return g, dd, (g / abs(dd) if dd < 0 else 0)
def combos(F, ok, upto, minyears=20):
    elig = [k for k in F if ok[k].loc[:upto].sum() >= 12 * minyears]; out = []
    for n in range(1, 5):
        for s in itertools.combinations(elig, n):
            for k in range(1, n + 1): out.append((s, k))
    return out
def bear_of(F, ok, s, k): return (F[list(s)] & ok[list(s)]).sum(axis=1) >= k
if __name__ == "__main__":
    c = spx_daily(); m, F, ok = all_flags(c); m = m.loc["1928":]; F = F.loc[m.index]; ok = ok.loc[m.index]; r = m.pct_change().fillna(0.0)
    print("months", len(m), m.index[0].date(), m.index[-1].date(), "| share of months each flag is on:", {k.split()[0]: round(float((F[k] & ok[k]).sum() / max(ok[k].sum(), 1)), 2) for k in F})
    chosen = {}; wf = pd.Series(dtype=float); wfpos = pd.Series(dtype=float); wfbear = pd.Series(dtype=bool)
    for y in range(1950, 2030, 10):
        cut = pd.Timestamp(f"{y-1}-12-31"); best = None
        for s, k in combos(F, ok, cut):
            b = bear_of(F, ok, s, k); x, _ = follow(m.loc[:cut], b.loc[:cut]); sc = score(x.iloc[24:])
            if best is None or sc[2] > best[0]: best = (sc[2], s, k, sc)
        chosen[y] = best; b = bear_of(F, ok, best[1], best[2]); x, p = follow(m, b); seg = slice(f"{y}-01-01", f"{y+9}-12-31"); wf = pd.concat([wf, x.loc[seg]]); wfpos = pd.concat([wfpos, p.loc[seg]]); wfbear = pd.concat([wfbear, b.loc[seg]])
        print(f"chosen for {y}s (on data to {y-1}): bearish when at least {best[2]} of [{', '.join(best[1])}] | on its own past: growth {100*best[3][0]:+.1f}%/yr, worst fall {100*best[3][1]:.0f}%, score {best[3][2]:.2f}")
    price = [k for k in F if k.split()[0] in ("F1", "F2", "F3", "F4", "F5", "F6")]; nonp = [k for k in F if k not in price]
    fixed = {"ALWAYS HOLD": pd.Series(False, index=m.index), "F1 alone (10-month rule)": F["F1 below 10-month avg"], "MAJORITY of six price flags (4+)": (F[price] & ok[price]).sum(axis=1) >= 4,
             "TWO KINDS (F1 and any non-price flag)": F["F1 below 10-month avg"] & ((F[nonp] & ok[nonp]).sum(axis=1) >= 1)}
    lines = {"WALK-FORWARD chosen combination": (wf, wfpos, wfbear)}
    for nm, b in fixed.items(): x, p = follow(m, b); lines[nm] = (x.loc["1950":], p.loc["1950":], b.loc["1950":])
    print("\n=== 1950 - Nov 2026, following each read ===")
    for nm, (x, p, b) in lines.items():
        g, dd, sc = score(x); sw = p.diff().abs().sum() / (len(p) / 120); f12 = (m.shift(-12) / m - 1).reindex(b.index)
        print(f"{nm:40s} growth {100*g:+.1f}%/yr | worst fall {100*dd:.0f}% | score {sc:.2f} | invested {100*p.mean():.0f}% of the time | {sw:.1f} switches a decade | market's next 12 months: after BULLISH {100*f12[~b].mean():+.1f}% (up {100*(f12[~b]>0).mean():.0f}%), after BEARISH {100*f12[b].mean():+.1f}% (up {100*(f12[b]>0).mean():.0f}%)" if b.any() else f"{nm:40s} growth {100*g:+.1f}%/yr | worst fall {100*dd:.0f}% | score {sc:.2f} | invested 100%")
    for a, z in (("1950", "1979"), ("1980", "1999"), ("2000", "2012"), ("2013", "2026")):
        print(f"   {a}-{z}: " + " | ".join(f"{nm.split(' (')[0][:22]} {100*score(x.loc[a:z])[0]:+.1f}%/yr, worst {100*score(x.loc[a:z])[1]:.0f}%" for nm, (x, p, b) in lines.items()))
    # bear markets (month-end peak-to-trough of 20%+) from 1950
    mm = m.loc["1950":]; peak = mm.iloc[0]; pk = mm.index[0]; tr = None; bears = []; i = 0; idx = mm.index
    run_max = mm.cummax()
    j = 0
    while j < len(mm):
        if mm.iloc[j] <= 0.8 * run_max.iloc[j]:
            pk = mm.loc[:idx[j]].idxmax(); k = j
            while k + 1 < len(mm) and mm.iloc[k + 1] < mm.loc[pk]: k += 1
            tr = mm.loc[pk:idx[k]].idxmin(); bears.append((pk, tr)); j = k + 1
        else: j += 1
    print("\n=== every fall of 20%+ since 1950 (month-end): market v each read over the same months, and the 12 months after the low ===")
    tot = {nm: [] for nm in lines}
    for pk, tr in bears:
        seg = slice(pk + pd.offsets.MonthEnd(1), tr); rec = slice(tr + pd.offsets.MonthEnd(1), tr + pd.offsets.MonthEnd(12)); mk = mm.loc[tr] / mm.loc[pk] - 1; mr = (1 + r.loc[rec]).prod() - 1; line = f"{pk.date()} to {tr.date()}: market {100*mk:.0f}%, then {100*mr:+.0f}%"
        for nm, (x, p, b) in lines.items():
            if nm == "ALWAYS HOLD": continue
            fl = (1 + x.loc[seg]).prod() - 1; fr_ = (1 + x.loc[rec]).prod() - 1; tot[nm].append((mk, fl, mr, fr_)); line += f" | {nm.split(' (')[0][:14]} {100*fl:.0f}%, then {100*fr_:+.0f}%"
        print(line)
    for nm, v in tot.items():
        if v: a = np.array(v); print(f"   average: {nm:40s} fall {100*a[:,1].mean():.0f}% v market {100*a[:,0].mean():.0f}% (avoided {100*(1-a[:,1].mean()/a[:,0].mean()):.0f}% of it); recovery year {100*a[:,3].mean():+.0f}% v market {100*a[:,2].mean():+.0f}%")
    x, p, b = lines["WALK-FORWARD chosen combination"]; g, dd, sc = score(x); gh, ddh, sch = score(lines["ALWAYS HOLD"][0]); a = np.array(tot["WALK-FORWARD chosen combination"])
    print(f"\nPASS: {sc > sch and (1 - a[:,1].mean()/a[:,0].mean()) >= 0.5 and p.mean() >= 0.6} (score {sc:.2f} v {sch:.2f}; avoided {100*(1-a[:,1].mean()/a[:,0].mean()):.0f}%; invested {100*p.mean():.0f}%)")
    s20, k20 = chosen[2020][1], chosen[2020][2]; pf = [k for k in s20 if k in price]
    print(f"\n=== the 2020 choice ({k20} of {list(s20)}) carried unchanged to other markets, 2000-2026, price flags only where others do not exist ({len(pf)} of {len(s20)} usable) ===")
    if pf:
        kk = min(k20, len(pf))
        for n in ["NDX", "RUT", "DJI", "DAX", "FTSE", "CAC", "N225", "HSI", "STOXX50", "TSX", "ASX", "KOSPI", "IBEX", "SMI", "AEX", "BTC", "ETH"]:
            d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); cc = d.close.astype(float).dropna(); cc = cc[~cc.index.duplicated()]
            mo, Fo, oko = price_flags(cc); bo = (Fo[pf] & oko[pf]).sum(axis=1) >= kk; xo, po = follow(mo, bo); st = max(mo.index[24], pd.Timestamp("2001-01-31")); a1 = score(xo.loc[st:]); a0 = score(mo.pct_change().fillna(0).loc[st:])
            print(f"   {n:8s} read: {100*a1[0]:+5.1f}%/yr, worst fall {100*a1[1]:.0f}%, score {a1[2]:.2f} | always held: {100*a0[0]:+5.1f}%/yr, {100*a0[1]:.0f}%, {a0[2]:.2f} | invested {100*po.loc[st:].mean():.0f}%")
    print(f"\nflags on at the last month ({m.index[-1].date()}; Shiller-based flags carried from Sep 2023): " + ", ".join(k for k in F if F[k].iloc[-1] and ok[k].iloc[-1]) + f" | walk-forward read: {'BEARISH' if bear_of(F, ok, s20, k20).iloc[-1] else 'BULLISH'}")
    pd.DataFrame({nm: x for nm, (x, p, b) in lines.items()}).to_csv("runs/research/bear_read_monthly.csv")
