"""Doc 324 part 2 - the $2.0M Nasdaq trader's execution template (doc 322: account 0x888e, 40 positions in 90 days) applied to our US dip signal, no tuning.
His medians: ~29 entry clips, bids spread down to 1.3% under the first fill, built within ~2 hours, held ~54 h, first exit +1.7%, 26 exit clips spread over 2.4%.
Daily-bar translation (fixed now):
  Signal: IBS < 0.2 at the close (the demo dip book). T = template:
    entry  : 20% at the signal close; resting bids of 20% each at -0.33%, -0.65%, -1.0%, -1.3% under the signal close, valid for the NEXT session only
             (filled if that session's low trades there; an open below a bid fills at the open).
    exit   : resting sells of 25% of the built position each at +1.7%, +2.5%, +3.3%, +4.1% above the average entry (filled if a session's high trades there;
             an open above fills at the open). No profit exits on a session in which a bid filled (conservative ordering). Whatever is left is sold at the close
             of the 5th session. Disaster stop: a close 5 ATR(20) under the average entry -> all out at that close.
  A = all-in at the signal close, all-out at the first close above the prior day's high or after 5 sessions (as doc 306).
  C = A with half out at the first up close (doc 322, now on demo).
Costs 0.5bp per unit per fill, funding 1.9bp/night. One position at a time. NDX and SPX daily, 2000-Nov 2026; train 2000-15 shown, VERDICT on hold-out 2016-26.
PASS (fixed now): on BOTH indices T's hold-out Sharpe >= A's + 0.05 AND T scaled to A's volatility earns more per year than A. Else FAIL."""
import numpy as np, pandas as pd
FEE = 0.5e-4; FUND = 1.9e-4; BIDS = (0.0033, 0.0065, 0.010, 0.013); EXITS = (0.017, 0.025, 0.033, 0.041)
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).normalize(); d = d[["open", "high", "low", "close"]].astype(float).dropna(); d = d[d.high > d.low]
    pc = d.close.shift(); tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1); d["atr"] = tr.rolling(20).mean(); return d
def run(d, mode):
    o, h, l, c, atr = (d[k].values for k in ("open", "high", "low", "close", "atr")); n = len(d); ibs = (c - l) / (h - l); pnl = np.zeros(n); i = 21
    while i < n - 1:
        if ibs[i] >= 0.2: i += 1; continue
        sig = c[i]; q = 0.2 if mode == "T" else 1.0; cost = q * sig; pnl[i] -= q * FEE; built = q; ex_left = list(EXITS); halved = False; j = i + 1
        while j < n:
            p = q * (o[j] / c[j - 1] - 1) * 0 + 0.0; held_val = q                                    # q is in units of notional at entry prices; mark by price ratio
            p += q * (c[j] - c[j - 1]) / sig - q * FUND; filled = False
            if mode == "T":
                if j == i + 1:
                    for b in BIDS:
                        lvl = sig * (1 - b)
                        if l[j] <= lvl: f = min(lvl, o[j]); p += 0.2 * (c[j] - f) / sig - 0.2 * FEE; q += 0.2; cost += 0.2 * f; built = q; filled = True
                avg = cost / built if built else sig
                if not filled:
                    for e in list(ex_left):
                        lvl = avg * (1 + e)
                        if h[j] >= lvl and q > 1e-9:
                            f = max(lvl, o[j]); sell = min(0.25 * built, q); p += sell * (f - c[j]) / sig - sell * FEE; q -= sell; ex_left.remove(e)
                done = (j - i >= 5) or (c[j] <= avg - 5 * atr[j]) or q <= 1e-9
            else:
                done = (c[j] > h[j - 1]) or (j - i >= 5)
                if mode == "C" and not halved and not done and c[j] > c[j - 1]: p -= 0.5 * q * FEE; q *= 0.5; halved = True
            pnl[j] += p
            if done: pnl[j] -= q * FEE; break
            j += 1
        i = j + 1
    return pd.Series(pnl, index=d.index)
def st(s):
    eq = (1 + s).cumprod(); return eq.iloc[-1] ** (252 / len(s)) - 1, (eq / eq.cummax() - 1).min(), s.mean() / s.std() * np.sqrt(252)
ok = True
for nm in ("NDX", "SPX"):
    d = load(nm); R = {m: run(d, m) for m in "ACT"}; print(f"\n== {nm}")
    for lab, f in (("train 2000-15", lambda s: s[s.index < "2016-01-01"]), ("HOLD-OUT 2016-26", lambda s: s[s.index >= "2016-01-01"])):
        for m in "ACT": cg, dd, sh = st(f(R[m])); print(f"{m} {lab:17s} CAGR {cg*100:5.1f}%  maxDD {dd*100:6.1f}%  Sharpe {sh:4.2f}")
    ho = lambda s: s[s.index >= "2016-01-01"]; k = ho(R["A"]).std() / ho(R["T"]).std(); tv = st(ho(R["T"]) * k); a = st(ho(R["A"]))
    print(f"T at A's volatility (x{k:.2f}): CAGR {tv[0]*100:.1f}% maxDD {tv[1]*100:.1f}%   A: {a[0]*100:.1f}% / {a[1]*100:.1f}%")
    ok &= (st(ho(R["T"]))[2] >= a[2] + 0.05) and (tv[0] > a[0])
print("\nPRE-REGISTERED VERDICT (template vs all-in/all-out, both indices):", "PASS" if ok else "FAIL")
