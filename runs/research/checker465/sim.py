"""Checker 465: own simulator for the Score pullback-entry claim. Written from the task description, not from score_entry.run()."""
import numpy as np, pandas as pd
class Book:
    def __init__(s, path):
        d = np.load(path); s.__dict__.update({k: d[k] for k in d.files}); s.N = len(s.O); s.tgt_gap = True   # live-faithful: a bar opening beyond the target fills at its open (the original's run() fills at the target)
        fm = s.m + 5; s.sig_blk = np.where((fm >= 600) & (fm < 630), 0, s.SIG); s.sig_plain = s.SIG.copy()

    def manage(s, i, jf, p, sd, lim_fill, fb_ignore=False):
        """position opened in bar jf at price p from signal bar i. Stop/target anchored on the market-entry price O[i+1]. Returns (exit price, exit bar)."""
        O, H, L, C, T = s.O, s.H, s.L, s.C, s.T
        a = s.A[i]; e0 = O[i + 1]; cst = s.cost[i + 1]; stop = e0 - sd * max(45.0, 1.5 * a); want = stop; tgt = e0 + sd * 9 * a; best = p; be = False
        for j in range(jf, s.N):
            k = (T[j] - T[i]) // 300
            if k > 36: return O[j], j
            fb = lim_fill and j == jf
            lo, hi = (L[j], H[j]) if sd == 1 else (H[j], L[j])          # lo = adverse extreme, hi = favourable extreme
            if sd * (lo - stop) <= 0:
                return (O[j] if sd * (O[j] - stop) < 0 else stop), j
            if not fb and sd * (hi - tgt) >= 0: return (O[j] if s.tgt_gap and sd * (O[j] - tgt) > 0 else tgt), j
            if k >= 36: return C[j], j
            fav = (p if fb_ignore else C[j]) if fb else hi                # fill bar of a resting order: only the close (or nothing) may count as favourable
            if sd * (fav - best) > 0: best = fav
            if not be and sd * (best - p) >= 25:
                be = True
                if sd * (p + sd * cst - want) > 0: want = p + sd * cst
            if be and sd * (best - sd * a - want) > 0: want = best - sd * a
            if sd * (C[j] - want) > 0 and sd * (want - stop) > 0: stop = want
        return None, None

    def find_fill(s, i, sd, pull, lo_bar, hi_bar, rule, buf, slip):
        """resting order from signal i, live in bars lo_bar..hi_bar inclusive. Returns (bar, price) or None."""
        lim = s.O[i + 1] - sd * pull * s.A[i]
        for j in range(lo_bar, min(hi_bar, s.N - 1) + 1):
            if (s.T[j] - s.T[i]) // 300 >= 36: return None
            x = s.SP[j] if rule == "spread" else 0.0                      # 'spread': long needs bid low < limit - spread ; short needs bid high > limit + buf
            if sd == 1: thr = lim - x - buf
            else: thr = lim + buf
            if sd * (s.O[j] - thr) < 0: return j, s.O[j] + sd * slip if rule != "spread" or sd == -1 else min(lim, s.O[j] + x) + slip
            ext = s.L[j] if sd == 1 else s.H[j]
            if (sd * (ext - thr) < 0) if rule != "touch" else (sd * (ext - thr) <= 0): return j, lim + sd * slip
        return None

    def run(s, sig=None, pull=None, win=6, delay=0, rule="through", buf=0.0, slip=0.0, pending="multi", fb_ignore=False, only=None):
        """pull None = market order at the open of bar i+1+delay. pending: multi (original: an unfilled order never blocks later signals),
        replace (one working order; next same-side signal replaces it, opposite signal cancels it and starts its own),
        cancel (as replace but the opposite signal only cancels), first (order rests its whole window, signals meanwhile ignored)."""
        sig = s.sig_blk if sig is None else sig; ix = np.flatnonzero(sig); out = []; busy = -1; nsig = 0; skip_until = -1
        for n, i in enumerate(ix):
            if i <= busy or i <= skip_until or i + 1 + delay >= s.N or not np.isfinite(s.A[i]): continue
            if only is not None and i not in only: continue
            nsig += 1; sd = int(sig[i]); f = None
            if pull is None: jf, p = i + 1 + delay, s.O[i + 1 + delay]; f = (jf, p)
            else:
                hi_bar = i + win
                if pending in ("replace", "cancel") and n + 1 < len(ix): hi_bar = min(hi_bar, ix[n + 1])   # signal at bar i2's close acts from bar i2+1
                f = s.find_fill(i, sd, pull, i + 1, hi_bar, rule, buf, slip)
                if f is None:
                    if pending == "first": skip_until = i + win - 1
                    if pending == "cancel" and n + 1 < len(ix) and ix[n + 1] <= i + win and sig[ix[n + 1]] != sd: skip_until = ix[n + 1]
                    out.append((i, sd, np.nan, -1, 0)); continue
            px, jx = s.manage(i, f[0], f[1], sd, pull is not None, fb_ignore)
            if px is None: continue
            busy = jx; out.append((i, sd, sd * (px - f[1]) - s.cost[i + 1], jx, 1))
        d = pd.DataFrame(out, columns=["i", "side", "pts", "jx", "filled"]); d["t"] = s.IDX[d.i.values] if len(d) else []
        d.attrs["nsig"] = nsig; return d

def stats(d, per):
    x = d[d.filled == 1]; r = {}
    for nm, (a, b) in per.items():
        y = x[(x.t >= np.datetime64(a)) & (x.t < np.datetime64(b))]; r[nm] = (len(y), y.pts.sum())
    return r
def worst_month(d, a="2020", b="2026"):
    x = d[(d.filled == 1) & (d.t >= np.datetime64(a)) & (d.t < np.datetime64(b))]; mo = x.groupby(x.t.dt.strftime("%Y-%m")).pts.sum(); return mo.min()
def tstat(x): return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 and x.std() > 0 else float("nan")
def daily(d): x = d[d.filled == 1]; return x.groupby(x.t.dt.normalize()).pts.sum()
def paired_t(v, e, a, b):
    dv, de = daily(v), daily(e); z = dv.sub(de, fill_value=0.0); z = z[(z.index >= a) & (z.index < b)]; return tstat(z), z.sum(), len(z)
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
