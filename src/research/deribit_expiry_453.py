"""Doc 453 -- BTC OPTIONS EXPIRY: PIN AND RELEASE (new idea, 25 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: option dealers hedge by trading the coin against their option book. Into a large expiry, open interest sits on round strikes; dealers long gamma
sell rallies and buy dips (pins price, compresses range); once the options die the hedges are removed and the range should expand (release). Deribit: weekly
expiry every Friday 08:00 UTC, monthly = last Friday, quarterly = last Friday of Mar/Jun/Sep/Dec (largest). Dailies exist but are small.
Account: IG BTC spread bet, one day holds. Also usable as a gate for the BTC range/coil books if vol really compresses then expands.
DATA: data_binance/BTCUSDT_5m.csv.gz (t = ms UTC), 2020-2026. TRAIN 2020-2023 events, TEST 2024-2026 events (by event date).
EVENTS E: every Friday 08:00 UTC; class Q (quarterly), M (monthly non-quarterly), W (other). PLACEBO P: Mon-Thu 08:00 UTC (small daily expiries only).
T1 PIN/RELEASE (vol): pre = 5-minute bars in [E-12h,E), post = [E,E+12h). Metric = realised vol (sqrt of sum of squared 5m log returns). Ratio post/pre per event;
  report median ratio per class and for placebo. Pass: Q+M median ratio > placebo median ratio AND >1 in BOTH halves; also pre-window vol of Q+M below placebo pre-window vol (same hours, in % of price) in both halves.
T2 ROUND-STRIKE PIN: d = |price at E (open of the 08:00 bar) - nearest multiple of 5,000| / 5,000 (uniform = mean 0.25). Compare class mean d with placebo mean d; pass: Q+M mean d below placebo in both halves.
  Also the same at E-1h for a drift-toward-strike check (reported, not in verdict).
T3 TRADES (the money question, primary cells): net of costs 20bp round trip + 3.5bp per calendar night (assumed IG-like, as doc 451). Entry at the open of the 08:00 bar of E, exit E+24h bar open.
  (a) LONG on Q+M expiries; (b) LONG on all Fridays; (c) FADE: trade opposite to the E-24h->E move on Q+M expiries (short if pre-move up).
  Baseline: same trade on every day 08:00 (unconditional), net of the same cost. M1 = n>=12, mean net>0, both halves >0, still >0 without the two best events. M2 (reported, never decisive) = above the 95th percentile of 10,000 random-date draws and t>=2.
VERDICT: a T3 cell meeting M1 -> paper tracking; T1 pass -> propose as a gate (to be confirmed on ETH next, unseen). Mean<=0 -> closed for that cell. Event check (event_check_trades.py) run on the T3 trade list that makes money.
"""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = "runs/research/deribit453"; os.makedirs(OUT, exist_ok=True)
SYM = os.environ.get("SYM", "BTCUSDT")
x = pd.read_csv(f"data_binance/{SYM}_5m.csv.gz"); x.index = pd.to_datetime(x.t.astype("int64"), unit="ms")
x = x[~x.index.duplicated()].sort_index()
c = x.c.astype(float); o = x.o.astype(float); lr = np.log(c).diff()
days = pd.date_range(x.index[0].normalize() + pd.Timedelta(days=1), x.index[-1].normalize() - pd.Timedelta(days=2))
def cls(d):
    if d.weekday() != 4: return "P" if d.weekday() < 4 else "X"
    nxt = d + pd.Timedelta(days=7)
    if nxt.month == d.month: return "W"
    return "Q" if d.month in (3, 6, 9, 12) else "M"
rows = []
for d in days:
    k = cls(d)
    if k == "X": continue
    E = d + pd.Timedelta(hours=8)
    pre = lr[E - pd.Timedelta(hours=12): E - pd.Timedelta(minutes=5)]; post = lr[E: E + pd.Timedelta(hours=12) - pd.Timedelta(minutes=5)]
    if len(pre) < 130 or len(post) < 130 or E not in o.index or E + pd.Timedelta(hours=24) not in o.index or E - pd.Timedelta(hours=24) not in o.index: continue
    p0 = o[E]; p1 = o[E + pd.Timedelta(hours=24)]; pm = o[E - pd.Timedelta(hours=24)]
    rvp = np.sqrt((pre ** 2).sum()); rvq = np.sqrt((post ** 2).sum())
    dd = lambda p: abs(p - 5000 * round(p / 5000)) / 5000
    cost = (20 + 3.5) / 1e4
    rows.append(dict(E=E, k=k, half="TRAIN" if E.year <= 2023 else "TEST", pre=rvp, post=rvq, ratio=rvq / rvp, d=dd(p0), d1=dd(o.get(E - pd.Timedelta(hours=1), np.nan)),
                     ret=p1 / p0 - 1 - cost, pre24=p0 / pm - 1))
R = pd.DataFrame(rows); R.to_csv(f"{OUT}/events_{SYM}.csv", index=False)
R["QM"] = R.k.isin(["Q", "M"]); L = []
def P(*a):
    s = " ".join(str(v) for v in a); print(s); L.append(s)
P(f"== {SYM} events", len(R), R.k.value_counts().to_dict(), R.E.min(), R.E.max())
for h in ("TRAIN", "TEST", "ALL"):
    S = R if h == "ALL" else R[R.half == h]
    P(f"-- T1 {h}")
    for k, g in [("P", S[S.k == "P"]), ("W", S[S.k == "W"]), ("M", S[S.k == "M"]), ("Q", S[S.k == "Q"]), ("QM", S[S.QM])]:
        P(f"  {k:3s} n={len(g):4d} median ratio post/pre {g.ratio.median():.3f}  pre vol {g.pre.median()*1e4:.1f}bp post vol {g.post.median()*1e4:.1f}bp  T2 mean d {g.d.mean():.3f} (d1h {g.d1.mean():.3f})")
P("-- T3 trades (net)")
rng = np.random.default_rng(1)
def cell(name, S, sign=None):
    r = S.ret if sign is None else sign * (S.ret + 0.00235) - 0.00235
    out = {}
    for h in ("TRAIN", "TEST"):
        g = r[S.half == h]; out[h] = g.mean() * 1e4
    t = r.mean() / (r.std() / np.sqrt(len(r))) if len(r) > 2 else np.nan
    top2 = r.drop(r.nlargest(2).index).mean() * 1e4
    base = R.ret if sign is None else None
    P(f"  {name:28s} n={len(r):4d} mean {r.mean()*1e4:7.1f}bp  TRAIN {out['TRAIN']:7.1f} TEST {out['TEST']:7.1f} ex-top2 {top2:7.1f} hit {(r>0).mean():.0%} t {t:.2f}")
    return r
allday = R[R.k == "P"]
cell("baseline Mon-Thu long", allday)
cell("(a) LONG Q+M", R[R.QM]); cell("(b) LONG all Fridays", R[R.k != "P"]); cell("LONG Q only", R[R.k == "Q"]); cell("LONG M only", R[R.k == "M"]); cell("LONG W only", R[R.k == "W"])
S = R[R.QM]; sg = -np.sign(S.pre24)
fade = sg * (S.ret + 0.00235) - 0.00235; F = S.assign(ret=fade); cell("(c) FADE pre-24h move Q+M", F)
F2 = R[R.k != "P"]; f2 = -np.sign(F2.pre24) * (F2.ret + 0.00235) - 0.00235; cell("FADE pre-24h all Fridays", F2.assign(ret=f2))
F3 = R[R.k == "P"]; f3 = -np.sign(F3.pre24) * (F3.ret + 0.00235) - 0.00235; cell("baseline FADE Mon-Thu", F3.assign(ret=f3))
# permutation for (a),(c)
for name, S0, vals in [("(a)", R[R.QM], R[R.QM].ret), ("(c)", F, F.ret)]:
    pool = R.ret.values if name == "(a)" else (-np.sign(R.pre24) * (R.ret + 0.00235) - 0.00235).values
    perm = [rng.choice(pool, len(vals), replace=False).mean() for _ in range(10000)]
    P(f"  perm {name}: event mean {vals.mean()*1e4:.1f}bp percentile {np.mean(np.array(perm) < vals.mean())*100:.0f}")
open(f"{OUT}/results_{SYM}.txt", "w").write("\n".join(L))
