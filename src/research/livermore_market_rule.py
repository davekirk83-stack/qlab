"""Doc 402 - Livermore's GENERAL-MARKET rule as a filter on our dip-buying books. DK 21 Dec 14:55 (Barbados): "I knew this but wanted you to. Do the study."
Doc 401: his Market Key is not a book (slow trend following, loses after IG financing). His first rule, though, is to trade only in tune with the general
market. Our live daily books all BUY DIPS (RSI4, IBS, Connors stack, Turnaround Tuesday) and lost in Nov-Dec 2026 while the S&P's Key state was DOWN (since
19 Nov). QUESTION: do these books earn their money only while the market's own Key state is UP, and should they sit out when it is DOWN?
Opposite view on record: doc 295/S3 notes say dip-buying is "strongest when the S&P is below its 200-day". So this can go either way; that is why it is run.
DATA: 16 stock indices, daily, 2000-Dec 2026 (data_daily). Focus lines for the two markets the live books trade: S&P 500 and Nasdaq 100.
BOOKS (rules as in src/ig_daily_books.py and checker 369's core.py; fills at the close, one position per book per market):
 RSI4: close above its 200-day average and RSI(4) < 25 -> buy; sell when RSI(4) > 55 or after 10 days.
 IBS: close in the bottom 20% of the day's range -> buy; sell at the first close above the previous day's high or after 5 days.
 CON: Connors stack - in while any of five published dip sleeves is on (Double 7s, cumulative RSI, 3 lower highs and lows, R3, Turnaround Tuesday).
 TT: Monday closes down -> buy the close, sell Tuesday's close.
COST: 3bp a round trip and 7% a year financing per night held (IG).
STATE (known at the close BEFORE the entry day): KEY = that market's own Livermore Key state from livermore_key.key_state (swing 4 x 20-day ATR; UP / DOWN);
 KEYSPX = the S&P 500's Key state applied to every market ("the general market"); MA200 = close above the 200-day average (the filter we already use in
 places), printed for comparison.
PERIODS: 2000-09, 2010-17, 2018-26.
MEASURES per book: trades and average net result per trade in UP and in DOWN; the difference and its t; the book's net % a year and worst fall, unfiltered
 and with DOWN-state entries skipped.
PASS for a filter on a book (goes to the independent checker; any change to a live book is DK's decision and config/live_pot.json is not touched):
 pooled over the 16 indices, UP entries beat DOWN entries per trade in ALL THREE periods; skipping DOWN entries does not lower the book's net % a year by
 more than a tenth while the worst fall is smaller; and the sign of UP-minus-DOWN is the same on the S&P 500 and Nasdaq 100 taken together.
 Four books x two states (KEY, KEYSPX) = eight lines counted; one pass in eight is weak and is said so. Money first. Not final until rebuilt."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); from livermore_key import key_state
IDX = ["AEX", "ASX", "CAC", "DAX", "DJI", "FTSE", "HSI", "IBEX", "KOSPI", "N225", "NDX", "RUT", "SMI", "SPX", "STOXX50", "TSX"]
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna(subset=["close"]).astype(float)
def rsi(c, n):
    x = c.diff(); up = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def hold(E, X, maxd):
    n = len(E); o = np.zeros(n, bool); inn = False; k = 0
    for i in range(n):
        if inn:
            k += 1
            if X[i] or k >= maxd: inn = False
        elif E[i]: inn = True; k = 0
        o[i] = inn
    return o
def books(d):
    c, h, l = d.close, d.high, d.low; ma200 = c.rolling(200).mean(); ma5 = c.rolling(5).mean(); r2 = rsi(c, 2); r4 = rsi(c, 4); up = c > ma200
    ibs = (c - l) / (h - l).replace(0, np.nan); f = lambda s: s.fillna(False).values
    lh = (h < h.shift(1)) & (h.shift(1) < h.shift(2)) & (h.shift(2) < h.shift(3)); ll = (l < l.shift(1)) & (l.shift(1) < l.shift(2)) & (l.shift(2) < l.shift(3))
    mon = pd.Series(c.index.dayofweek == 0, index=c.index) & (c < c.shift(1)); T = pd.Series(True, index=c.index)
    P = {"RSI4": hold(f(up & (r4 < 25)), f(r4 > 55), 10), "IBS": hold(f(ibs < 0.2), f(c > h.shift(1)), 5), "TT": hold(f(mon), f(T), 1)}
    sl = [hold(f(up & (c == c.rolling(7).min())), f(c == c.rolling(7).max()), 9999), hold(f(up & ((r2 + r2.shift(1)) < 35)), f(r2 > 65), 9999), hold(f(up & (c < ma5) & lh & ll), f(c > ma5), 9999),
          hold(f(up & (r2 < r2.shift(1)) & (r2.shift(1) < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)), f(r2 > 70), 9999), P["TT"]]
    P["CON"] = np.logical_or.reduce(sl); return P, up
def trades(d, pos, states):
    c = d.close.values; idx = d.index; p = pos; out = []; i = 1; n = len(p)
    while i < n:
        if p[i] and not p[i - 1]:
            j = i
            while j + 1 < n and p[j]: j += 1
            nights = (idx[j] - idx[i]).days; out.append((idx[i], c[j] / c[i] - 1 - 0.0003 - 0.07 * nights / 365.0, nights) + tuple(s[i - 1] for s in states)); i = j
            if p[j]: break
        else: i += 1
    return out
def per(t): return "2000-09" if t.year <= 2009 else "2010-17" if t.year <= 2017 else "2018-26"
def curve(T, mask=None):
    x = T if mask is None else T[mask]; s = x.groupby(x.t.dt.to_period("M")).r.sum() / T.mkt.nunique(); s = s.reindex(pd.period_range(T.t.min().to_period("M"), T.t.max().to_period("M"), freq="M"), fill_value=0.0)
    eq = s.cumsum(); return 12 * s.mean(), (eq - eq.cummax()).min()
if __name__ == "__main__":
    spx = load("SPX"); ks = pd.Series(key_state(spx.close.values, spx.high.values, spx.low.values)[0], index=spx.index); rows = []
    for n in IDX:
        d = load(n); P, up = books(d); k = key_state(d.close.values, d.high.values, d.low.values)[0]; kspx = ks.reindex(d.index).ffill().fillna(0).values
        for b, pos in P.items(): rows += [(b, n) + x for x in trades(d, pos, (k, kspx, up.astype(float).values))]
    T = pd.DataFrame(rows, columns=["book", "mkt", "t", "r", "nights", "KEY", "KEYSPX", "MA200"]); T["per"] = T.t.map(per); T.to_csv("runs/research/livermore_market_rule.csv.gz", index=False)
    print("Key state share of entry days (all books pooled): UP %.0f%%, DOWN %.0f%%, none yet %.0f%%" % (100 * (T.KEY > 0).mean(), 100 * (T.KEY < 0).mean(), 100 * (T.KEY == 0).mean()))
    for b in ("RSI4", "IBS", "CON", "TT"):
        B = T[T.book == b]; a0, d0 = curve(B); print(f"\n=== {b}: {len(B)} trades on 16 indices; unfiltered net {100*a0:+.2f}%/yr per market, worst fall {100*d0:+.1f}% ===")
        for st in ("KEY", "KEYSPX", "MA200"):
            lo = 0.5 if st == "MA200" else 0; U = B[B[st] > lo]; D = B[B[st] < lo] if st != "MA200" else B[B[st] <= lo]
            if len(D) < 20: print(f"  {st}: too few DOWN-state trades ({len(D)})"); continue
            se = np.sqrt(U.r.var() / len(U) + D.r.var() / len(D)); tt = (U.r.mean() - D.r.mean()) / se; a1, d1 = curve(B, ~((B[st] < lo) if st != "MA200" else (B[st] <= lo)))
            pp = []
            okp = True
            for p in ("2000-09", "2010-17", "2018-26"):
                u = U[U.per == p].r; dn = D[D.per == p].r; pp.append(f"{p} UP {1e4*u.mean():+.0f}bp (n{len(u)}) DOWN {1e4*dn.mean():+.0f}bp (n{len(dn)})"); okp &= (len(dn) > 0 and u.mean() > dn.mean())
            F = B[B.mkt.isin(["SPX", "NDX"])]; fu = F[F[st] > lo].r.mean(); fd = (F[F[st] < lo] if st != "MA200" else F[F[st] <= lo]).r.mean()
            ok = okp and a1 >= 0.9 * a0 and d1 > d0 and (fu > fd) == (U.r.mean() > D.r.mean()) and fu > fd
            print(f"  {st}: UP {1e4*U.r.mean():+.1f}bp a trade (n{len(U)}, won {(U.r>0).mean():.0%}) | DOWN {1e4*D.r.mean():+.1f}bp (n{len(D)}, won {(D.r>0).mean():.0%}) | difference t {tt:+.2f}")
            print("       " + " | ".join(pp))
            print(f"       skip DOWN entries: net {100*a1:+.2f}%/yr (was {100*a0:+.2f}), worst fall {100*d1:+.1f}% (was {100*d0:+.1f}) | S&P+Nasdaq: UP {1e4*fu:+.0f}bp DOWN {1e4*fd:+.0f}bp" + ("" if st == "MA200" else f" | PASS: {ok}"))
    L = T[(T.t >= "2026-10-01") & T.mkt.isin(["SPX", "NDX"])]; print("\nS&P and Nasdaq entries since 1 Oct 2026 (to data end):"); print(L[["book", "mkt", "t", "r", "KEY", "KEYSPX"]].assign(r=lambda x: (1e4 * x.r).round(0)).to_string(index=False))
