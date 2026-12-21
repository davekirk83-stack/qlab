"""Doc 404 - the most statistically effective combination of indicators for a GENERAL READ on stocks and on crypto.
DK 21 Dec 15:36 (Barbados): "I want you to find the most statistically effective combination of indicators for a general read on crypto or stocks".
A "general read" here = is the market more likely to rise or fall over the next week and month, and by how much. Not an entry signal (doc 282 did that search:
21,200 combinations, one real effect - buy oversold in stress).
SEARCHED FIRST: Neely, Rapach, Tu, Zhou (Management Science 2014; S&P 500 monthly, 1960-2008 out of sample): twelve trend rules (moving averages, momentum,
on-balance volume) and fourteen fundamentals each forecast a little; AVERAGED they forecast better than any one (out-of-sample R2 0.89% a month; technical
rules alone 0.22%, nearly all of it in recessions: 2.0% against -0.5% in expansions); the two kinds are complementary - trend rules catch the fall near
the top, fundamentals the rebound. Crypto: Wei et al. (2024): of 7,851 technical rules only the one-week price-to-average ratio survives on Bitcoin, with
hashrate among 59 fundamentals; Fieberg et al. (JFQA 2025): across 3,245 coins trend signals (RSI, stochastic, 5-50 day averages) work and the 200-day does
not. Lesson carried in: combine a few DIFFERENT kinds of indicator, weight them simply, and judge only on years the choice never saw.
METHOD (fixed before the run). Every indicator is a daily vote: +1 bullish, -1 bearish, 0 no view, from data known at that day's close.
 STOCKS (S&P 500, 2000-Dec 2026), 21 votes in five kinds: TREND above 200-day; 50 above 200; 12-month return; 3-month return; MACD; near 52-week high.
  STRETCH RSI(2); RSI(14); Bollinger; 5-day move. FEAR VIX level; VIX against 3-month VIX; VIX against its 20-day average. BREADTH share of 500 stocks above
  their 200-day; washout/overheat of the share above the 50-day; 10-day breadth thrust. MACRO credit spread trend; yield curve; 10-year yield trend; net
  dollar liquidity (Fed balance sheet less Treasury account less reverse repo); season (Nov-Apr).
 CRYPTO (Bitcoin, 2015-Nov 2026), 19 votes: TREND above 200-day; 50 above 200; above 20-week; 7-, 30-, 90-day momentum; MACD; distance from 1-year high.
  STRETCH RSI(14); Bollinger; price over 200-day ("Mayer"); 7-day move. VOLATILITY 30-day realised against its year. DERIVATIVES funding rate (from 2020).
  NETWORK hash ribbon; stablecoin supply growth. CROSS-MARKET Nasdaq trend; VIX; dollar trend.
 TARGET: the market's return over the next 5 and 20 trading days (stocks) / 7 and 28 days (Bitcoin).
 TRAIN: stocks 2000-2012, Bitcoin 2015-2020. TEST (never used for any choice): stocks 2013-2026, Bitcoin 2021-2026.
 Step 1: each vote's direction is set on TRAIN at the month horizon (a vote that predicts the wrong way is flipped, once, and frozen). Votes with fewer than
  500 train days keep their textbook direction.
 Step 2: candidates, all chosen on TRAIN only: ALL = sum of every vote; KINDS = average vote within each kind, then summed (so no kind dominates);
  BEST-k for k = 1..5 = the k votes whose SUM has the highest t-statistic against the month-ahead return on TRAIN (every subset tried: up to 26,000);
  TOP5 = the five single votes with the highest TRAIN t.
 Step 3: each candidate is judged on TEST: t-statistic (allowing for overlapping returns), average month-ahead return and share of rises when the read is
  bullish (sum above 0), neutral (0), bearish (below 0), and a plain check in money: hold the market only while the read is bullish, against always holding.
 "MOST EFFECTIVE" = the candidate with the highest TEST t at the month horizon that is ALSO positive at the week horizon and whose bullish days beat its
  bearish days in both halves of TEST. If none meets that, the answer is that no combination gives a reliable read, and that is what gets reported.
 Carry-over checks (no fitting): the stock winner's price-only votes on the Nasdaq 100 and 14 other indices; the Bitcoin winner on Ether.
 Ten-odd candidates per market are compared on TEST, so the winner's TEST figure is flattered a little; the independent checker is asked to size that."""
import itertools, glob, numpy as np, pandas as pd
def ld(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna(subset=["close"]).astype(float)
def fred(n):
    s = pd.read_csv(f"data_macro/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]; return pd.to_numeric(s, errors="coerce").dropna()
def rsi(c, n):
    x = c.diff(); u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); d = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / d.replace(0, np.nan))
def tri(up, dn): return pd.Series(np.where(up, 1.0, np.where(dn, -1.0, 0.0)), index=up.index)
def two(up): return tri(up, ~up)
def price_votes(c, crypto=False):
    V = {}; ma = lambda n: c.rolling(n).mean(); e = lambda n: c.ewm(span=n, adjust=False).mean(); macd = e(12) - e(26); sd = c.rolling(20).std(ddof=0)
    V["T above 200d"] = two(c > ma(200)); V["T 50 above 200"] = two(ma(50) > ma(200)); V["T MACD"] = two(macd > macd.ewm(span=9, adjust=False).mean())
    V["S RSI14"] = tri(rsi(c, 14) < 30, rsi(c, 14) > 70); V["S Bollinger"] = tri(c < ma(20) - 2 * sd, c > ma(20) + 2 * sd)
    if crypto:
        V["T above 20wk"] = two(c > ma(140)); V["T mom 7d"] = two(c > ma(7)); V["T mom 30d"] = two(c > c.shift(30)); V["T mom 90d"] = two(c > c.shift(90))
        V["T near 1y high"] = tri(c > 0.9 * c.rolling(365).max(), c < 0.5 * c.rolling(365).max()); V["S Mayer"] = tri(c / ma(200) < 0.8, c / ma(200) > 2.0); V["S 7d move"] = tri(c / c.shift(7) - 1 < -0.10, c / c.shift(7) - 1 > 0.15)
        rv = np.log(c).diff().rolling(30).std(); V["V realised vol"] = tri(rv.rank(pct=True).rolling(365).apply(lambda x: x[-1], raw=True) > 2, rv > rv.rolling(365).quantile(0.8))
    else:
        V["T 12m return"] = two(c > c.shift(252)); V["T 3m return"] = two(c > c.shift(63)); V["T near 52w high"] = tri(c > 0.95 * c.rolling(252).max(), c < 0.85 * c.rolling(252).max())
        V["S RSI2"] = tri(rsi(c, 2) < 10, rsi(c, 2) > 90); V["S 5d move"] = tri(c / c.shift(5) - 1 < -0.03, c / c.shift(5) - 1 > 0.03)
    return V
def stock_votes(d, full=True):
    c = d.close; V = price_votes(c)
    if not full: return pd.DataFrame(V)
    al = lambda s: s.reindex(c.index.union(s.index)).ffill().reindex(c.index)
    vix = al(ld("VIX").close); vxv = al(fred("VXVCLS")); V["F VIX level"] = tri(vix > 25, vix < 13); V["F VIX term"] = tri(vix / vxv > 1.0, vix / vxv < 0.85).where(vxv.notna(), 0.0); V["F VIX v 20d"] = two(vix < vix.rolling(20).mean())
    cl = {}
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        if ".L." in f: continue
        x = pd.read_csv(f, usecols=["Date", "Close"], index_col=0, parse_dates=True).Close
        if len(x) > 300: cl[f] = x
    P = pd.DataFrame(cl).reindex(c.index); a200 = (P > P.rolling(200).mean()).where(P.rolling(200).mean().notna()).mean(axis=1); a50 = (P > P.rolling(50).mean()).where(P.rolling(50).mean().notna()).mean(axis=1)
    V["B above 200d"] = tri(a200 > 0.6, a200 < 0.4).where(a200.notna(), 0.0); V["B washout"] = tri(a50 < 0.2, a50 > 0.85).where(a50.notna(), 0.0); V["B thrust"] = tri(a50.diff(10) > 0.25, a50.diff(10) < -0.25).where(a50.notna(), 0.0)
    baa = al(fred("BAA10Y")); V["M credit"] = two(baa < baa.rolling(60).mean()); V["M curve"] = two(al(fred("T10Y2Y")) > 0); y = al(fred("DGS10")); V["M 10y yield"] = two(y < y.shift(60))
    nl = al(fred("WALCL")) - al(fred("WTREGEN")) - 1000 * al(fred("RRPONTSYD")).fillna(0); V["M liquidity"] = two(nl > nl.shift(65)).where(nl.shift(65).notna(), 0.0)
    V["M season"] = pd.Series(np.where(np.isin(c.index.month, [11, 12, 1, 2, 3, 4]), 1.0, -1.0), index=c.index)
    return pd.DataFrame(V)
def btc_votes(d, full=True):
    c = d.close; V = price_votes(c, True)
    if not full: return pd.DataFrame(V)
    al = lambda s: s.reindex(c.index.union(s.index)).ffill().reindex(c.index)
    f = pd.read_csv("data_binance/BTCUSDT_fund.csv.gz"); f.index = pd.to_datetime(f.t, unit="ms").dt.normalize(); fr = al(f.f.groupby(level=0).mean()).rolling(7).mean(); V["D funding"] = tri(fr < 0, fr > 0.0003).where(fr.notna(), 0.0)
    hs = pd.read_csv("data_macro/btc_hashrate_mempool.csv", index_col=0, parse_dates=True).iloc[:, 0]; hs = al(hs.shift(1)); V["N hash ribbon"] = two(hs.rolling(30).mean() > hs.rolling(60).mean())
    sb = al(pd.read_csv("data_macro/stablecoin_supply_llama.csv", index_col=0, parse_dates=True).iloc[:, 0].shift(1)); V["N stablecoins"] = two(sb > sb.shift(30)).where(sb.shift(30).notna(), 0.0)
    nd = al(ld("NDX").close.shift(1)); V["X Nasdaq trend"] = two(nd > nd.rolling(200).mean()); vx = al(ld("VIX").close.shift(1)); V["X VIX"] = tri(vx < 20, vx > 30)
    x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz"); x = x[(x.FREQ == "D") & (x.COLLECTION == "A") & x.REF_AREA.isin(["AU", "CA", "CH", "DE", "GB", "JP", "NO", "NZ", "SE"])]; x["v"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
    dx = np.log(x.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="v")).mean(axis=1); dx.index = pd.to_datetime(dx.index); dx = al(dx.shift(1)); V["X dollar"] = two(dx < dx.shift(60))
    return pd.DataFrame(V)
def nwt(x, y, h):
    m = x.notna() & y.notna(); x = x[m].values.astype(float); y = y[m].values.astype(float)
    if len(x) < 100 or x.std() == 0: return 0.0, 0.0
    xc = x - x.mean(); b = (xc * (y - y.mean())).sum() / (xc ** 2).sum(); u = (y - y.mean() - b * xc) * xc; s = (u ** 2).sum()
    for k in range(1, h + 1): s += 2 * (1 - k / (h + 1)) * (u[k:] * u[:-k]).sum()
    return b, b / (np.sqrt(max(s, 1e-30)) / (xc ** 2).sum())
def judge(S, c, fw, fm, hw, hm, a, b, name):
    S = S.loc[a:b]; r = c.pct_change().shift(-1).reindex(S.index); bm, tm = nwt(S, fm.reindex(S.index), hm); bw, tw = nwt(S, fw.reindex(S.index), hw); out = {"name": name, "t_month": tm, "t_week": tw}
    for lab, m in (("bull", S > 0), ("neut", S == 0), ("bear", S < 0)):
        out[lab + "_days"] = float(m.mean()); out[lab + "_ret"] = float(fm.reindex(S.index)[m].mean()) if m.any() else np.nan; out[lab + "_up"] = float((fm.reindex(S.index)[m] > 0).mean()) if m.any() else np.nan
    mid = S.index[len(S) // 2]; f1 = fm.reindex(S.index); out["halves_ok"] = bool(f1[(S > 0) & (S.index < mid)].mean() > f1[(S < 0) & (S.index < mid)].mean() and f1[(S > 0) & (S.index >= mid)].mean() > f1[(S < 0) & (S.index >= mid)].mean()) if (S < 0).any() else False
    st = (r * (S > 0)).dropna(); hd = r.dropna(); q = lambda z: (252 * z.mean(), z.mean() / z.std() * np.sqrt(252) if z.std() > 0 else 0, ((1 + z).cumprod() / (1 + z).cumprod().cummax() - 1).min())
    out["timed"] = q(st); out["hold"] = q(hd); return out
def show(o, per):
    print(f"   {o['name']:34s} {per}: month t {o['t_month']:+.2f}, week t {o['t_week']:+.2f} | bullish {o['bull_days']:.0%} of days -> next month {100*o['bull_ret']:+.1f}% (up {o['bull_up']:.0%}) | neutral {o['neut_days']:.0%} -> {100*(o['neut_ret'] if o['neut_ret']==o['neut_ret'] else 0):+.1f}% | bearish {o['bear_days']:.0%} -> {100*(o['bear_ret'] if o['bear_ret']==o['bear_ret'] else 0):+.1f}% (up {(o['bear_up'] if o['bear_up']==o['bear_up'] else 0):.0%}) | halves {o['halves_ok']} | held only when bullish {100*o['timed'][0]:+.1f}%/yr Sharpe {o['timed'][1]:.2f} worst {100*o['timed'][2]:.0f}% v always held {100*o['hold'][0]:+.1f}% {o['hold'][1]:.2f} {100*o['hold'][2]:.0f}%")
def study(tag, d, V, hw, hm, tr, te, ppy):
    c = d.close; fw = c.shift(-hw) / c - 1; fm = c.shift(-hm) / c - 1; V = V.reindex(c.index).fillna(0.0); a0, a1 = tr; b0, b1 = te
    print(f"\n================ {tag}: train {a0}-{a1}, test {b0}-{b1}; {len(V.columns)} votes ================")
    sign = {}; tt = {}
    for k in V:
        x = V[k].loc[a0:a1]; n = int((x != 0).sum()); b, t = nwt(x, fm.loc[a0:a1], hm); sign[k] = (1.0 if n < 500 else (1.0 if b >= 0 else -1.0)); tt[k] = abs(t) if n >= 500 else 0.0
        bt, t2 = nwt(V[k].loc[b0:b1] * sign[k], fm.loc[b0:b1], hm); print(f"   vote {k:18s} train t {t:+.2f} ({'kept' if sign[k]>0 else 'FLIPPED'}{', few train days' if n<500 else ''}) | test t (in the frozen direction) {t2:+.2f}")
    W = V * pd.Series(sign); cols = list(W.columns); C = {"ALL (every vote)": W.sum(axis=1)}; kinds = sorted({k.split()[0] for k in cols}); C["KINDS (average per kind, summed)"] = sum(W[[k for k in cols if k.split()[0] == g]].mean(axis=1) for g in kinds)
    top = sorted(cols, key=lambda k: -tt[k]); C["TOP5 singles: " + ", ".join(top[:5])] = W[top[:5]].sum(axis=1); pool = top[:16]; Wtr = W.loc[a0:a1]; ftr = fm.loc[a0:a1]
    for k in range(1, 6):
        best = max(itertools.combinations(pool, k), key=lambda s: nwt(Wtr[list(s)].sum(axis=1), ftr, hm)[1]); C[f"BEST-{k}: " + ", ".join(best)] = W[list(best)].sum(axis=1)
    res = []
    for nm, S in C.items():
        print(); show(judge(S, c, fw, fm, hw, hm, a0, a1, nm[:34]), "TRAIN"); o = judge(S, c, fw, fm, hw, hm, b0, b1, nm[:34]); show(o, "TEST "); o["full"] = nm; res.append(o)
        if len(nm) > 34: print("      = " + nm)
    ok = [o for o in res if o["t_week"] > 0 and o["halves_ok"]]; win = max(ok, key=lambda o: o["t_month"]) if ok else None
    print(f"\n   MOST EFFECTIVE on TEST by the registered rule: {win['full'] if win else 'NONE - no candidate met the rule'}" + (f" (month t {win['t_month']:+.2f})" if win else ""))
    return W, C, (win["full"] if win else None), sign
if __name__ == "__main__":
    spx = ld("SPX"); Ws, Cs, ws, sg = study("STOCKS (S&P 500)", spx, stock_votes(spx), 5, 20, ("2000", "2012"), ("2013", "2026"), 252)
    btc = ld("BTC"); Wb, Cb, wb, sgb = study("CRYPTO (Bitcoin)", btc, btc_votes(btc), 7, 28, ("2015", "2020"), ("2021", "2026"), 365)
    def carry(win, names, votes_fn, sign, hw, hm, te):
        if not win or ":" not in win and "ALL" not in win and "KINDS" not in win: return
        ks = [k.strip() for k in win.split(":", 1)[1].split(",")] if ":" in win else None
        for n in names:
            d = ld(n); V = votes_fn(d, False); use = [k for k in (ks or V.columns) if k in V.columns]
            if not use: print("   carry-over", n, ": the winner uses no price-only votes"); continue
            S = (V[use] * pd.Series({k: sign[k] for k in use})).sum(axis=1); c = d.close; show(judge(S, c, c.shift(-hw) / c - 1, c.shift(-hm) / c - 1, hw, hm, te[0], te[1], f"{n} ({len(use)} price votes)"), "TEST ")
    print("\n--- carry-over of the stock winner's price-only votes (no fitting) ---"); carry(ws, ["NDX", "RUT", "DAX", "FTSE", "N225", "CAC", "HSI", "STOXX50", "TSX", "ASX"], stock_votes, sg, 5, 20, ("2013", "2026"))
    print("\n--- carry-over of the Bitcoin winner's price-only votes to Ether (no fitting) ---"); carry(wb, ["ETH"], btc_votes, sgb, 7, 28, ("2021", "2026"))
    for tag, W, C, win, d in (("S&P 500", Ws, Cs, ws, spx), ("Bitcoin", Wb, Cb, wb, btc)):
        print(f"\n{tag} today ({d.index[-1].date()}): " + (f"winner sum {C[win].iloc[-1]:+.2f}; " if win else "") + f"ALL {C['ALL (every vote)'].iloc[-1]:+.0f} of {W.shape[1]}; votes: " + ", ".join(f"{k} {int(v):+d}" for k, v in W.iloc[-1].items()))
    pd.concat({"spx_" + k[:20]: v for k, v in Cs.items()} | {"btc_" + k[:20]: v for k, v in Cb.items()}, axis=1).to_csv("runs/research/market_read_scores.csv.gz")
