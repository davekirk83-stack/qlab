"""Doc 406 - the best indicator combination for a general read on RECENT markets. DK 21 Dec 16:43 (Barbados), after docs 404-405: "That's all fine. I want one
for the last 20 years, or even 5 years, not all time".
So the window is his: the last 20 years for stocks (2006-2026) and the last 5 (2022-2026); Bitcoin 2017-2026 (its whole liquid history) and the last 5 (2022-2026).
Same vote library as doc 404 (src/research/market_read.py: 21 votes for the S&P 500 in five kinds, 19 for Bitcoin), with the two errors the checker found put
right here (the realised-volatility vote; yearly figures now compounded on the right number of days). Target as before: the return over the next 20 trading
days (S&P) / 28 days (Bitcoin), with the next 5 / 7 days as the second look.
For each window:
 FITTED = the best 1-5 vote combination over the WHOLE window (each vote's direction set on that window). This is what he asked for: what has worked lately.
          It is chosen with full sight of the window, so its own figures are flattering and are labelled FITTED.
 HONEST CHECK inside the window = the same search run on the FIRST HALF only, then scored on the SECOND HALF it never saw (20-year window: chosen 2006-2015,
          scored 2016-2026; 5-year window: chosen 2022-mid 2024, scored mid 2024-2026; Bitcoin 2017-2021 then 2022-2026, and 2022-2023 then 2024-2026).
          If the half-window choice holds up on the other half, the full-window choice deserves some trust; if not, it is a description of the past only.
 CARRY-OVER (no fitting) = the FITTED combination's price-only votes on the Nasdaq 100 and 14 other indices / on Ether, same window.
Reported for each: the t-statistic (overlap allowed for), the next-month return and share of rises after bullish (sum above 0), neutral and bearish reads,
and what following it did (in the market only when bullish; 10bp a switch) against always holding: growth a year, worst fall.
Search space: every subset of 1 to 5 votes with at least 150 voting days in the window. Tens of thousands of combinations per window: said plainly."""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import market_read as M
def fix_btc(V, c):
    rv = np.log(c).diff().rolling(30).std(); lo = rv.rolling(365).quantile(0.2); hi = rv.rolling(365).quantile(0.8); V = V.copy(); V["V realised vol"] = M.tri(rv < lo, rv > hi).reindex(V.index).fillna(0.0); return V
def follow(S, c, a, b, ppy):
    r = c.pct_change().reindex(S.index).fillna(0.0); pos = (S > 0).shift(1).fillna(False).astype(float); x = (r * pos - pos.diff().abs().fillna(0.0) * 0.001).loc[a:b]; h = r.loc[a:b]
    def q(z):
        eq = (1 + z).cumprod(); return eq.iloc[-1] ** (ppy / len(z)) - 1, (eq / eq.cummax() - 1).min()
    return q(x), q(h), float(pos.loc[a:b].mean()), float(pos.loc[a:b].diff().abs().sum() / (len(x) / ppy))
def desc(S, c, fw, fm, hw, hm, a, b, ppy, label):
    s = S.loc[a:b]; f = fm.reindex(s.index); bm, tm = M.nwt(s, f, hm); bw, tw = M.nwt(s, fw.reindex(s.index), hw); (g, dd), (gh, ddh), inv, sw = follow(S, c, a, b, ppy)
    part = lambda m: f"{100*m.mean():.0f}% of days -> {100*f[m].mean():+.1f}% (up {100*(f[m]>0).mean():.0f}%)" if m.any() else "never"
    print(f"   {label}: month t {tm:+.2f}, week t {tw:+.2f} | BULLISH {part(s>0)} | neutral {part(s==0)} | BEARISH {part(s<0)} | followed: {100*g:+.1f}%/yr, worst fall {100*dd:.0f}%, in {100*inv:.0f}% of the time, {sw:.0f} switches/yr v always held {100*gh:+.1f}%/yr, {100*ddh:.0f}%")
    return tm
def search(V, fm, hm, a, b):
    sign = {}; cols = []
    for k in V:
        x = V[k].loc[a:b]
        if (x != 0).sum() < 150: continue
        bb, t = M.nwt(x, fm.loc[a:b], hm); sign[k] = 1.0 if bb >= 0 else -1.0; cols.append(k)
    W = V[cols] * pd.Series(sign); Wt = W.loc[a:b]; ft = fm.loc[a:b]; m = Wt.notna().all(axis=1) & ft.notna(); X = Wt[m].values; y = ft[m].values; yc = y - y.mean(); best = {}
    # fast screen on the plain t (no overlap allowance), then the overlap-adjusted t on the 60 best of each size
    for n in range(1, 6):
        sc = []
        for idx in itertools.combinations(range(len(cols)), n):
            s = X[:, idx].sum(axis=1); sv = s - s.mean(); den = (sv ** 2).sum()
            if den == 0: continue
            sc.append(((sv * yc).sum() / np.sqrt(den), idx))
        sc.sort(reverse=True); top = max(sc[:60], key=lambda z: M.nwt(Wt[[cols[i] for i in z[1]]].sum(axis=1), ft, hm)[1]); best[n] = [cols[i] for i in top[1]]
    return W, sign, best, len(cols)
def window(tag, c, V, hw, hm, a, b, mid, ppy):
    fw = c.shift(-hw) / c - 1; fm = c.shift(-hm) / c - 1; V = V.reindex(c.index).fillna(0.0)
    print(f"\n================ {tag}: window {a} to {b} ================")
    W, sign, best, nv = search(V, fm, hm, a, b); print(f" FITTED on the whole window ({nv} votes usable; directions set on the window):")
    tms = {}
    for n, ks in best.items():
        S = W[ks].sum(axis=1); print(f"  best {n}: " + ", ".join(f"{k}{'' if sign[k]>0 else ' (reversed)'}" for k in ks)); tms[n] = desc(S, c, fw, fm, hw, hm, a, b, ppy, "FITTED")
    W1, sign1, best1, _ = search(V, fm, hm, a, mid); print(f" HONEST CHECK: chosen on {a} to {mid}, scored on what follows:")
    for n, ks in best1.items():
        S = W1[ks].sum(axis=1); print(f"  best {n} of the first half: " + ", ".join(f"{k}{'' if sign1[k]>0 else ' (reversed)'}" for k in ks)); desc(S, c, fw, fm, hw, hm, a, mid, ppy, "first half (fitted)"); desc(S, c, fw, fm, hw, hm, pd.Timestamp(mid) + pd.Timedelta(days=1), b, ppy, "SECOND HALF (unseen)")
    ALL = (V[[k for k in sign]] * pd.Series(sign)).sum(axis=1); print(" every usable vote summed (directions from the window):"); desc(ALL, c, fw, fm, hw, hm, a, b, ppy, "FITTED")
    return W, sign, best
if __name__ == "__main__":
    spx = M.ld("SPX"); Vs = M.stock_votes(spx); btc = M.ld("BTC"); Vb = fix_btc(M.btc_votes(btc), btc.close); out = {}
    out["S20"] = window("STOCKS, last 20 years", spx.close, Vs, 5, 20, "2006-01-01", "2026-12-31", "2015-12-31", 252)
    out["S5"] = window("STOCKS, last 5 years", spx.close, Vs, 5, 20, "2022-01-01", "2026-12-31", "2024-06-30", 252)
    out["B10"] = window("BITCOIN, 2017 on", btc.close, Vb, 7, 28, "2017-01-01", "2026-12-31", "2021-12-31", 365)
    out["B5"] = window("BITCOIN, last 5 years", btc.close, Vb, 7, 28, "2022-01-01", "2026-12-31", "2023-12-31", 365)
    for key, names, fn, hw, hm, a, ppy in (("S20", ["NDX", "RUT", "DJI", "DAX", "FTSE", "CAC", "N225", "HSI", "STOXX50", "TSX", "ASX", "KOSPI", "IBEX", "SMI", "AEX"], M.stock_votes, 5, 20, "2006-01-01", 252), ("S5", ["NDX", "RUT", "DJI", "DAX", "FTSE", "CAC", "N225", "HSI", "STOXX50", "TSX", "ASX", "KOSPI", "IBEX", "SMI", "AEX"], M.stock_votes, 5, 20, "2022-01-01", 252), ("B10", ["ETH"], M.btc_votes, 7, 28, "2018-01-01", 365), ("B5", ["ETH"], M.btc_votes, 7, 28, "2022-01-01", 365)):
        W, sign, best = out[key]
        for n in (3, 5):
            ks = best[n]; print(f"\n--- carry-over of {key} best {n} ({', '.join(ks)}) price-only votes, same window, no fitting ---")
            for nm in names:
                d = M.ld(nm); V = fn(d, False); use = [k for k in ks if k in V.columns]
                if not use: print("   ", nm, "no price-only votes in this combination"); break
                S = (V[use] * pd.Series({k: sign[k] for k in use})).sum(axis=1); c = d.close; desc(S, c, c.shift(-hw) / c - 1, c.shift(-hm) / c - 1, hw, hm, a, "2026-12-31", ppy, f"{nm} ({len(use)} of {len(ks)} votes)")
    for key, V, d in (("S20", Vs, spx), ("S5", Vs, spx), ("B10", Vb, btc), ("B5", Vb, btc)):
        W, sign, best = out[key]; last = W.iloc[-1]
        print(f"\n{key} at the data's end ({d.index[-1].date()}): " + " | ".join(f"best {n}: sum {last[best[n]].sum():+.0f} ({', '.join(f'{k} {int(last[k]):+d}' for k in best[n])})" for n in (3, 5)))
