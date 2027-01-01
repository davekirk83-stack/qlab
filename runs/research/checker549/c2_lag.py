import pandas as pd, numpy as np
d = pd.read_csv("/home/claude/qlab/runs/gex/squeezemetrics_dix.csv", parse_dates=["date"]).set_index("date"); c = d.price; r = c.pct_change(); n = d.gex < 0
print(f"SqueezeMetrics {d.index[0].date()} - {d.index[-1].date()}, {len(d)} days, negative {n.mean():.1%}")
print(f"sign of day D differs from day D-1 on {(n != n.shift(1)).iloc[1:].mean():.1%} of days; given D-1 negative, D negative {n[n.shift(1) == True].mean():.0%}; given D negative, D-1 negative {n.shift(1)[n].mean():.0%}")
dn = r < -0.01; print(f"after a close down over 1% (n {int(dn.sum())}): that day's reading negative {n[dn].mean():.0%}, the day before's {n.shift(1)[dn].mean():.0%}")
up = r.clip(lower=0).ewm(alpha=1/4).mean(); dw = (-r.clip(upper=0)).ewm(alpha=1/4).mean(); rsi = 100 - 100/(1 + up/dw)
def dip(mask):
    res = []; i = 0; N = len(d)
    while i < N - 6:
        if rsi.iloc[i] < 20 and mask.iloc[i]:
            for k in range(i+1, min(i+6, N)):
                if rsi.iloc[k] > 55 or k == i+5: res.append(c.iloc[k]/c.iloc[i]-1); i = k; break
        i += 1
    return pd.Series(res)
print("doc 260's own dip test (RSI4<20, buy the signal close S, close to close), by which reading is used:")
for lag, lab in ((1, "reading of S-1 (doc 260 as written)"), (0, "reading of S itself (what live has at the NEXT open when the recorder is on time; replay537's lag)"), (2, "reading of S-2")):
    g = d.gex.shift(lag); ng = g < 0; a = dip(ng); b = dip(~ng & g.notna())
    print(f"  {lab:95s} negative n {len(a):3d} mean {100*a.mean():+.2f}% worst {100*a.min():+.1f}% | positive n {len(b):3d} mean {100*b.mean():+.2f}% worst {100*b.min():+.1f}%")
