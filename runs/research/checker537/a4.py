import sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
from math import sqrt
gxf = pd.read_csv("runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date"); gx = gxf.gex
def neg(d):
    x = gx[gx.index < d]; return bool(len(x) and (d - x.index[-1]).days <= 5 and x.iloc[-1] < 0)
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean(); d["r4"] = rsi(d.close, 4); return d
SP = load("SPX"); spbear = (SP.close < SP.close.rolling(200).mean())
def trades(d, th, stop=True, bearf=True):
    out = []; idx = d.index; i = 201; n = len(d)
    while i < n - 1:
        t = idx[i]   # entry day (open); signal on bar i-1
        b = d.iloc[i - 1]
        if not (pd.Timestamp("2011-06-01") <= t <= pd.Timestamp("2026-11-20")): i += 1; continue
        if bearf:
            s = spbear[spbear.index < t]
            if len(s) and s.iloc[-1]: i += 1; continue
        if b.close > b.ma200 and b.r4 < th:
            e = d.open.iloc[i]; stp = e - 3 * b.atr; x = None; j = i
            while True:
                if stop and d.low.iloc[j] <= stp: x = min(stp, d.open.iloc[j]) if j > i else stp; break
                held = j - i
                if j + 1 >= n: x = d.close.iloc[j]; break
                if d.r4.iloc[j] > 55 or held >= 10: x = d.open.iloc[j + 1]; j += 1; break   # decided on the final close, sold next open
                j += 1
            out.append((t, x / e - 1, neg(t), b.r4)); i = j + 1 if j > i else i + 1
        else: i += 1
    return pd.DataFrame(out, columns=["t", "r", "g", "r4"])
def rep(lab, T):
    a, b = T[T.g].r * 100, T[~T.g].r * 100
    if len(a) < 2: print(f"{lab}: gamma-neg n {len(a)}"); return
    t = (a.mean() - b.mean()) / sqrt(a.var() / len(a) + b.var() / len(b)); t0 = a.mean() / (a.std() / sqrt(len(a)))
    h1 = T[T.g & (T.t < "2019-01-01")].r.mean() * 100; h2 = T[T.g & (T.t >= "2019-01-01")].r.mean() * 100
    print(f"{lab:38s} NEG n {len(a):3d} mean {a.mean():+.2f}% med {a.median():+.2f} win {(a>0).mean():.0%} worst {a.min():+.1f}% (t vs 0 {t0:+.2f}; 2011-18 {h1:+.2f} / 2019-26 {h2:+.2f}) | POS n {len(b):3d} mean {b.mean():+.2f}% win {(b>0).mean():.0%} worst {b.min():+.1f}% | diff {a.mean()-b.mean():+.2f}% Welch t {t:+.2f}")
print("== runner-style rule: close above 200-day, RSI(4) below th on the final close, buy next open; sell the open after RSI(4)>55 or 10 days; gamma = last reading before entry day")
allT = {}
for f, nm in (("SPX", "US 500"), ("NDX", "US Tech 100"), ("DAX", "Germany 40"), ("FTSE", "FTSE 100"), ("DJI", "Wall Street")):
    d = load(f)
    for th in (35, 25):
        for stop in (True, False):
            T = trades(d, th, stop); allT[(nm, th, stop)] = T; rep(f"{nm} RSI4<{th} {'3ATR stop' if stop else 'no stop'}", T)
    T = trades(d, 35, True, bearf=False); rep(f"{nm} RSI4<35 stop, no bear filter", T)
for th in (35, 25):
    P = pd.concat([allT[(nm, th, True)] for nm in ("US 500", "US Tech 100")]); rep(f"US 500 + US Tech 100 pooled RSI4<{th}", P)
    P = pd.concat([allT[(nm, th, True)] for nm in ("US 500", "US Tech 100", "Germany 40", "FTSE 100", "Wall Street")]); rep(f"all five pooled RSI4<{th}", P)
    # clustered by entry date: average per date then test
    Pd = P.groupby(["t", "g"]).r.mean().reset_index(); rep(f"  five pooled, one obs per entry date <{th}", Pd)
# how many gamma days are blocked by trend
days = SP.index[(SP.index >= "2011-06-01") & (SP.index <= "2026-11-20")]; g = pd.Series([neg(t) for t in days], index=days); bear = pd.Series([bool(spbear[spbear.index < t].iloc[-1]) for t in days], index=days)
sig = {}
for f in ("SPX", "NDX"):
    d = load(f); s_ = ((d.close > d.ma200) & (d.r4 < 35)).shift(1).reindex(days).fillna(False).astype(bool); sig[f] = s_
print(f"\nUS days {len(days)}: gamma-neg {g.sum()} ({g.mean():.1%}); of those US 500 below its 200-day (dip books sit out) {int((g&bear).sum())} ({(g&bear).sum()/g.sum():.0%}); gamma-neg & not bear {int((g&~bear).sum())}; of those with an RSI4<35 signal on US 500 {int((g&~bear&sig['SPX']).sum())}, on US Tech 100 {int((g&~bear&sig['NDX']).sum())}, on either {int((g&~bear&(sig['SPX']|sig['NDX'])).sum())}")
print(f"positive days: bear share {(bear[~g]).mean():.0%}; signal share on non-bear positive days US500 {(sig['SPX'][~g&~bear]).mean():.1%}; on non-bear negative days {(sig['SPX'][g&~bear]).mean():.1%}")
# doc 260 original rule re-run
c = gxf.price; r = c.pct_change(); gg = gxf.gex.shift(1); ng = gg < 0
up = r.clip(lower=0).ewm(alpha=1/4).mean(); dn = (-r.clip(upper=0)).ewm(alpha=1/4).mean(); rs = 100 - 100/(1 + up/dn)
def dip(mask, th=20):
    res = []; i = 0; n = len(c)
    while i < n - 6:
        if rs.iloc[i] < th and mask.iloc[i]:
            for k in range(i+1, min(i+6, n)):
                if rs.iloc[k] > 55 or k == i+5: res.append((c.index[i], c.iloc[k]/c.iloc[i]-1)); i = k; break
        i += 1
    return pd.Series([x for _, x in res], index=[t for t, _ in res]) * 100
print("\n== doc 260's own rule (RSI4<20 on the SqueezeMetrics price, no trend filter, close to close, 5 days max; gamma = the day BEFORE the signal close)")
A, B = dip(ng), dip(~ng & gg.notna()); t = (A.mean() - B.mean()) / sqrt(A.var()/len(A) + B.var()/len(B))
print(f"negative n {len(A)} mean {A.mean():+.2f}% win {(A>0).mean():.0%} worst {A.min():+.1f}% t vs 0 {A.mean()/(A.std()/sqrt(len(A))):+.2f} | positive n {len(B)} mean {B.mean():+.2f}% win {(B>0).mean():.0%} worst {B.min():+.1f}% | diff Welch t {t:+.2f}")
ng0 = gxf.gex < 0; A, B = dip(ng0), dip(~ng0); t = (A.mean() - B.mean()) / sqrt(A.var()/len(A) + B.var()/len(B))
print(f"same, gamma of the signal day itself (what an entry at the close/next open would know after the close): negative n {len(A)} mean {A.mean():+.2f}% win {(A>0).mean():.0%} worst {A.min():+.1f}% | positive n {len(B)} mean {B.mean():+.2f}% | Welch t {t:+.2f}")
print(f"next-day |move|: neg {100*r.shift(-1)[ng0].abs().mean():.2f}% pos {100*r.shift(-1)[~ng0].abs().mean():.2f}%; next-day mean: neg {100*r.shift(-1)[ng0].mean():+.3f}% pos {100*r.shift(-1)[~ng0].mean():+.3f}%")
