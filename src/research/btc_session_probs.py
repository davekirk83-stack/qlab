"""Doc 488 part 2 - DK 27 Dec 23:00: "And consider the trading session movement probabilities too" (his indicator's session rows, e.g. 'London takes the Asia
extreme 89%'). RULES FIXED BEFORE THE RUN. BTC 15-min (Binance), 2021 - Nov 2026, halves 2021-23 / 2024-26. Sessions UTC: Asia 00-08, London 08-13, New York 13-21.
P  the probabilities themselves: London takes the Asia high / low / either / both; New York takes the London high / low / either; and after a sweep of the LOW,
   where the session closes relative to the swept low (reversal or continuation), against the same session on days with no sweep.
T  as trades (maker entry at the level, 0.14% taker exit, same as the DK v2 engine):
   T1 resting bid 0.3% under the Asia low during London; exit at the London close (13:00).   T2 same, exit at the New York close (21:00).
   T3 resting bid 0.3% under the London low during New York; exit 21:00.                     T4 same, exit next day 08:00.
   Each with a stop 2% under the entry. Also split by trend (daily close above / below the 50-day).
   PASS: net > 0 in both halves and t >= 2 overall. A pass goes to the checker and then to a paper book; anything else is recorded as a probability for timing only."""
import pandas as pd, numpy as np
b = pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True); d = b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().loc["2021":]
day = d.index.normalize(); hr = d.index.hour
def ses(a, z): x = d[(hr >= a) & (hr < z)]; g = x.groupby(x.index.normalize()); return pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "n": g.c.size()})
A, L, N = ses(0, 8), ses(8, 13), ses(13, 21); ok = (A.n == 32) & (L.n == 20) & (N.n == 32); A, L, N = A[ok], L[ok], N[ok]
dc = d.c.resample("1D").last(); up = (dc > dc.rolling(50).mean()).shift(1).reindex(A.index).fillna(False)
def pc(x): return f"{x.mean() * 100:4.0f}%"
print(f"P  days {len(A)}")
for nm, m in (("2021-23", A.index < "2024"), ("2024-26", A.index >= "2024")):
    a, l, n = A[m], L[m], N[m]
    print(f" {nm}: London takes Asia high {pc(l.h > a.h)} low {pc(l.l < a.l)} either {pc((l.h > a.h) | (l.l < a.l))} both {pc((l.h > a.h) & (l.l < a.l))} | NY takes London high {pc(n.h > l.h)} low {pc(n.l < l.l)} either {pc((n.h > l.h) | (n.l < l.l))} both {pc((n.h > l.h) & (n.l < l.l))}")
    sw = l.l < a.l; print(f"   London swept the Asia low ({sw.sum()} days): London closes back above the Asia low {pc(l.c[sw] > a.l[sw])}; London close v Asia low {((l.c / a.l - 1)[sw]).mean() * 100:+.2f}%; New York then makes a lower low than London {pc(n.l[sw] < l.l[sw])} (v {pc(n.l[~sw] < l.l[~sw])} on other days); close-to-close London->NY {((n.c / l.c - 1)[sw]).mean() * 100:+.2f}% v {((n.c / l.c - 1)[~sw]).mean() * 100:+.2f}%")
    s2 = n.l < l.l; print(f"   New York swept the London low ({s2.sum()} days): NY closes back above it {pc(n.c[s2] > l.l[s2])}; NY close v London low {((n.c / l.l - 1)[s2]).mean() * 100:+.2f}%")
def trade(levels, a, z, exit_next=False):
    out = {}
    for D0, lv in levels.items():
        e = lv * 0.997; x = d[(d.index >= D0 + pd.Timedelta(hours=a)) & (d.index < D0 + pd.Timedelta(hours=z))]
        if x.empty or x.o.iloc[0] <= e: continue
        hit = np.nonzero(x.l.values <= e)[0]
        if not len(hit): continue
        y = x.iloc[hit[0]:]; st = e * 0.98; s = np.nonzero(y.l.values[1:] <= st)[0]
        if y.l.iloc[0] <= st: px = st
        elif len(s): px = st
        else: px = y.c.iloc[-1]
        out[D0] = px * (1 - 0.0014) / e - 1
    return pd.Series(out)
def rep(nm, r):
    if len(r) < 20: print(f" {nm}: n{len(r)}"); return
    h1, h2 = r[r.index < "2024"], r[r.index >= "2024"]; u = up.reindex(r.index).astype(bool).values
    print(f" {nm:44s} n{len(r):4d} net {r.mean() * 100:+.3f}% t {r.mean() / r.std() * len(r) ** .5:+.1f} win {pc(r > 0)} | halves {h1.mean() * 100:+.3f}/{h2.mean() * 100:+.3f} | above 50-day {r[u].mean() * 100:+.3f} (n{int(u.sum())}) below {r[~u].mean() * 100:+.3f}")
print("T  trades")
rep("T1 bid under Asia low, out 13:00", trade(A.l, 8, 13)); rep("T2 bid under Asia low, out 21:00", trade(A.l, 8, 21))
rep("T3 bid under London low, out 21:00", trade(L.l, 13, 21)); rep("T4 bid under London low, out next 08:00", trade(L.l, 13, 32))
