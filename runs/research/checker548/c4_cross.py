"""Checker 548 step 4: (a) the PROPOSAL'S OWN signal days (runs/research/eu_minute/eu_minute.csv, column kind) re-priced with my strict prices;
(b) where inside 07:55-08:10 the move sits, minute by minute (price change over each single minute, sell days minus buy days);
(c) placebo: non-signal days, and ALL days split by the sign of yesterday's move (is this a general open effect?)."""
import pandas as pd, numpy as np
P = pd.read_csv("runs/research/checker548/minute_prices.csv", parse_dates=["day"]); K = pd.read_csv("runs/research/eu_minute/eu_minute.csv", parse_dates=["day"])
K = K[K.grp == "eu"][["market", "day", "kind", "08:02", "08:04"]]; M = P.merge(K, on=["market", "day"], how="inner")
def ms(v):
    v = v.dropna(); n = len(v); se = v.std() / n ** .5; return v.mean(), se, n
def rt(M, a, b, pre_a="s", pre_b="s", bk="entry", sk="exit"):
    f = lambda X: ((X[pre_a + a] / X[pre_b + b] - 1) * 1e4).groupby(X.day).mean()
    B, S_ = ms(f(M[M.kind == bk])), ms(f(M[M.kind == sk])); return S_[0] - B[0], (S_[0] - B[0]) / (S_[1] ** 2 + B[1] ** 2) ** .5, B, S_
print("(a) PROPOSAL'S OWN signal days (entry", int((M.kind == "entry").sum()), "market-days, exit", int((M.kind == "exit").sum()), "), my prices")
chk = ((M["c08:02"] / M["c08:05"] - 1) * 1e4 - M["08:02"]).abs().max(); print(f"    my 'close of bar' prices against the proposal's own csv column 08:02: largest difference {chk:.4f} bp (0 = identical prices)")
for lab, a, pa, b, pb in (("proposal's reading: close of bar 08:02 v close of bar 08:05 (= 08:03:00 v 08:06:00)", "08:02", "c", "08:05", "c"),
                          ("STRICT job at 08:02:00 v job at 08:05:00", "08:02", "s", "08:05", "s"), ("STRICT job at 08:03:00 v job at 08:05:00", "08:03", "s", "08:05", "s"),
                          ("STRICT job at 08:01:00 v 08:05:00", "08:01", "s", "08:05", "s"), ("STRICT job at 08:00:00 v 08:05:00", "08:00", "s", "08:05", "s"), ("STRICT 07:59:00 v 08:05:00", "07:59", "s", "08:05", "s"),
                          ("the single minute 08:05:00 -> 08:06:00 (08:05:00 v 08:06:00)", "08:05", "s", "08:06", "s"),
                          ("live fill ~3 s after 08:05:00 is inside this bar: bar 08:05 OPEN v its CLOSE", "08:05", "s", "08:05", "c")):
    r, t, B, S_ = rt(M, a, b, pa, pb); print(f"    {lab:86s}: buy {B[0]:+5.2f}  sell {S_[0]:+5.2f}  round trip {r:+5.2f} bp (t {t:+4.1f})")
print("\n(b) single-minute moves (price at the end of the minute / at its start), bp: buy days, sell days, sell-buy... proposal's days | my rebuilt days")
S = pd.read_csv("runs/research/checker548/signals.csv", parse_dates=["day"]); S = S[S.book.isin(["RSI4", "RSI4L"])].drop_duplicates(["market", "day", "act"]); N = P.merge(S[["market", "day", "act"]], on=["market", "day"])
N["kind"] = N.act.map({"BUY": "entry", "SELL": "exit"}); T = ["07:58", "07:59", "08:00", "08:01", "08:02", "08:03", "08:04", "08:05", "08:06", "08:07", "08:08", "08:09", "08:10"]
for a, b in zip(T[:-1], T[1:]):
    r1 = rt(M, b, a); r2 = rt(N, b, a); print(f"    {a}:00 -> {b}:00   proposal days: buy {r1[2][0]:+5.2f} sell {r1[3][0]:+5.2f} diff {r1[0]:+5.2f} (t {r1[1]:+4.1f})  |  my days: buy {r2[2][0]:+5.2f} sell {r2[3][0]:+5.2f} diff {r2[0]:+5.2f} (t {r2[1]:+4.1f})")
print("\n(c) PLACEBO")
O = M[M.kind == "other"]
for lab, a, b in (("08:02:00 v 08:05:00", "08:02", "08:05"), ("08:03:00 v 08:05:00", "08:03", "08:05"), ("08:05:00 v 08:06:00", "08:05", "08:06")):
    v = ms(((O["s" + a] / O["s" + b] - 1) * 1e4).groupby(O.day).mean()); print(f"    non-signal days (n {v[2]} dates) {lab}: {v[0]:+5.2f} bp (t {v[0]/v[1]:+4.1f})")
A = P.copy(); A["dn"] = A.prev_ret < 0
for lab, a, b in (("08:02:00 v 08:05:00", "08:02", "08:05"), ("08:03:00 v 08:05:00", "08:03", "08:05"), ("08:05:00 v 08:06:00", "08:05", "08:06"), ("08:00:00 v 08:05:00", "08:00", "08:05")):
    f = lambda X: ms(((X["s" + a] / X["s" + b] - 1) * 1e4).groupby(X.day).mean()); d_, u_ = f(A[A.dn]), f(A[~A.dn])
    big_d, big_u = f(A[A.prev_ret < -0.01]), f(A[A.prev_ret > 0.01])
    print(f"    ALL days {lab}: after a DOWN day {d_[0]:+5.2f} (n {d_[2]}), after an UP day {u_[0]:+5.2f} (n {u_[2]}), up-down {u_[0]-d_[0]:+5.2f} (t {(u_[0]-d_[0])/(u_[1]**2+d_[1]**2)**.5:+4.1f}) | after -1% or worse {big_d[0]:+5.2f} (n {big_d[2]}), after +1% or better {big_u[0]:+5.2f} (n {big_u[2]}), diff t {(big_u[0]-big_d[0])/(big_u[1]**2+big_d[1]**2)**.5:+4.1f}")
# noise size: sd of the 3-minute move
v = ((P["s08:02"] / P["s08:05"] - 1) * 1e4).dropna(); print(f"\n    size of the ordinary 08:02:00->08:05:00 move on any day: sd {v.std():.1f} bp. With ~120-160 signal dates a side the standard error of a round trip is ~{(2*v.std()**2/140)**.5:.1f} bp: a true 1 bp effect cannot be seen in this sample.")
