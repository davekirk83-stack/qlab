from common import *
from common import _first, INF
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
B, L, S = (1, -1), (1,), (-1,)
T = {"NQ ORB breakout 30m": ("QQQ", 30, 0, .55, .75, None, None, {0: B, 1: L, 2: B, 3: B, 4: L}, "-0.9 / -1.6"), "NQ ORB breakeven 30m": ("QQQ", 30, 0, .65, .75, .50, .25, {0: B, 1: L, 2: B, 3: B, 4: L}, "-0.3 / -1.1"),
     "NQ IB breakout 30m": ("QQQ", 30, .25, .625, .625, None, None, {0: L, 1: B, 2: B, 3: L, 4: B}, "-1.7 / -1.8"), "NQ IB breakeven 15m": ("QQQ", 15, .20, .625, .625, .375, .15, {0: B, 1: L, 2: B, 3: B, 4: B}, "-2.5 / -2.4"),
     "ES ORB breakout 25m": ("SPY", 25, 0, .55, .25, None, None, {0: B, 1: L, 2: L, 3: B, 4: B}, "-2.1 / -1.8"), "ES ORB high-win-rate 30m": ("SPY", 30, 0, .525, 1.25, None, None, {0: B, 1: S, 2: B, 3: S, 4: L}, "-0.8 / -0.4"),
     "ES ORB breakeven 30m": ("SPY", 30, 0, .50, 1.95, .525, .075, {0: B, 1: S, 2: L, 3: B, 4: L}, "-1.0 / -0.3"), "ES ORB breakeven 10m": ("SPY", 10, 0, .55, 1.95, .65, .025, {0: S, 1: B, 2: L, 3: L, 4: L}, "-2.3 / -1.0"),
     "ES IB breakout 30m": ("SPY", 30, .125, .80, .50, None, None, {0: B, 1: B, 2: S, 3: B, 4: L}, "-1.9 / -1.9")}
P("P3 - the published templates at the midpoints of their setting ranges, my code (both sides every day / published weekday sides)   [proposer both / published]")
for mk in ("QQQ", "SPY"):
    d = load_alpaca(mk); SS = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(d) if ok]
    for nm, (m_, rm, off, tp, sl, tr, lk, wd, prop) in T.items():
        if m_ != mk: continue
        R = {"both": [], "pub": []}
        for day, m, D in SS:
            o, h, l, c = D[:4]; ir = int(np.searchsorted(m, rm)); H, Lo = h[:ir].max(), l[:ir].min(); W = H - Lo
            if W <= 0: continue
            for tag, sides in (("pub", wd[day.weekday()]), ("both", B)):
                iu = _first(h[ir:] > H + off * W) if 1 in sides else INF; idn = _first(l[ir:] < Lo - off * W) if -1 in sides else INF
                if iu == idn: continue
                k, s = (iu + ir, 1) if iu < idn else (idn + ir, -1); lvl = H + off * W if s == 1 else Lo - off * W; e = max(lvl, o[k]) if s == 1 else min(lvl, o[k])
                R[tag].append((day, fast(D, k, s, e, e - s * sl * W, e + s * tp * W, None if tr is None else e + s * tr * W, C1, "stopfirst", None if lk is None else e + s * lk * W)[0] * 1e4))
        for tag in ("both", "pub"):
            df = pd.DataFrame(R[tag], columns=["day", "bp"]); df["y"] = df.day.dt.year; P(f"  {nm:26s} {tag:5s} {fmt(summ(df))}   [{prop}]")
open(HERE + "out_s8.txt", "w").write("\n".join(out))
