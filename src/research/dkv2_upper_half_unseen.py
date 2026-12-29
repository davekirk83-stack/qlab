"""Doc 520 - the DK v2 "upper half of a live range" lead (doc 519), judged on coins it was not found on. RULE AND PASS MARKS FIXED BEFORE THE RUN.
RULE (frozen): DK v2 longs takes no campaign when its first rung sits in the upper half (position 0.5 or more) of a live 4-hour range
  (structure scanner v2, last completed 4-hour bar before the first fill). Found on BTC: 51 of 277 campaigns, -0.13 each against +0.33 for all.
TEST: the same DK v2 backtest (dk_v2_review.run, weights 20/30/30/20, 15-minute bars from 2021) on every other coin with data: ETH SOL XRP BNB DOGE ADA
  LINK AVAX LTC. Each campaign tagged exactly as in src/research/map_bids_by_structure.py.
PASS MARKS, pooled over the unseen coins:  (1) upper-half campaigns average below the rest in BOTH halves of the record (split by date at the pooled
  median);  (2) removing them raises the pooled total;  (3) at least 6 coins have upper-half below their own rest.  All three = goes to the independent
  check, then a paper-book change is proposed. Otherwise: recorded, no change.
Also shown for information (not part of the marks): the bottom fifth and lower middle of a range, and no range."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, os, re, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "src"); sys.path.insert(0, "src/research")
m = open("src/research/map_bids_by_structure.py").read(); exec(m[m.index("import structure_scanner as S"):m.index("def feats")].replace("sys.path.insert(0, \"src/research\"); ", ""))
s2 = open("src/research/dk_v2_review.py").read().split('d = A.coin("BTCUSDT")')[0].split("import os, sys, re, numpy as np, pandas as pd")[1]
a = 'out.append((U[j], res / lvl * 100, sum(done), U[k1].hour if k1 is not None else -1))'; assert a in s2; s2 = s2.replace(a, 'out.append((U[j], res / lvl * 100, sum(done), k1 if k1 is not None else -1, rungs[0]))')
a = 'columns=["t", "r", "n", "fh"]'; assert a in s2; s2 = s2.replace(a, 'columns=["t", "r", "n", "k1", "px"]')
with contextlib.redirect_stdout(io.StringIO()): exec(s2)
rows = []
for c in ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC"):
    if not os.path.exists(f"data_binance/{c}USDT_5m.csv.gz"): print("no data", c); continue
    d = A.coin(c + "USDT"); T = run(d, wts=(.2, .3, .3, .2)); U, H, L, C = d.index, d.high.values, d.low.values, d.close.values
    T["zone"] = [zone(U, H, L, C, int(k), p) if k >= 0 else "no fill" for k, p in zip(T.k1, T.px)]; T["coin"] = c; rows.append(T.reset_index()); print(c, len(T), "campaigns", flush=True)
A_ = pd.concat(rows, ignore_index=True); A_ = A_[A_.zone != "no fill"]; A_.to_csv("runs/research/maps/dkv2_upper_half_unseen.csv", index=False); A_["up"] = A_.zone == "range: upper half"
tc = "t" if "t" in A_ else A_.columns[0]; A_[tc] = pd.to_datetime(A_[tc], utc=True)
def ln(g): return f"{len(g):4d} | {g.r.mean():+.3f} each | total {g.r.sum():+7.1f} | won {(g.r > 0).mean():3.0%}" if len(g) else "   0"
print("\nPER COIN (upper half of a live range | everything else)")
ok = 0
for c, g in A_.groupby("coin", sort=False):
    u, r = g[g.up], g[~g.up]; worse = len(u) >= 5 and u.r.mean() < r.r.mean(); ok += worse and c != "BTC"; print(f"  {c:5s} upper half {ln(u)}  ||  rest {ln(r)}  ||  {'upper half worse' if worse else 'not worse'}" + ("   (found here)" if c == "BTC" else ""))
N = A_[A_.coin != "BTC"]; h = N[tc].median(); print(f"\nPOOLED, nine unseen coins: {len(N)} campaigns, halves split at {h:%b %Y}")
for lab, g in (("all", N), ("first half", N[N[tc] < h]), ("second half", N[N[tc] >= h])):
    print(f"  {lab:12s} upper half {ln(g[g.up])}  ||  rest {ln(g[~g.up])}")
print("\n  by zone, pooled unseen:"); [print(f"    {z:32s} {ln(g)} | first half {g[g[tc] < h].r.mean():+.3f} second half {g[g[tc] >= h].r.mean():+.3f}") for z, g in sorted(N.groupby("zone"), key=lambda q: q[0])]
m1 = all(g[g.up].r.mean() < g[~g.up].r.mean() for g in (N[N[tc] < h], N[N[tc] >= h])); m2 = N[N.up].r.sum() < 0; print(f"\nMARKS: (1) below the rest in both halves: {m1}  (2) removing them raises the total: {m2} (their total {N[N.up].r.sum():+.1f})  (3) coins pointing the same way: {ok} of {N.coin.nunique()} (need 6)\nPASS: {m1 and m2 and ok >= 6}")
x = N[N.up].sort_values("r"); print("\nEXAMPLES, upper-half campaigns (worst three, best two):"); [print(f"    {r_.coin} {getattr(r_, tc):%d %b %Y %H:%M}  first rung {r_.px:.6g}  rungs filled {int(r_.n)}  result {r_.r:+.2f}") for r_ in list(x.head(3).itertuples()) + list(x.tail(2).itertuples())]
