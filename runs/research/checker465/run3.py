"""Part 3: a TRUE several-orders-at-once book (every signal while flat places its own 30-minute order; whichever order is hit first in time wins,
the rest are cancelled) - the only realisable reading of the original's 'unfilled orders do not block later signals'. Plus fill-bar counts and order sizes."""
from sim import *
B = Book("/tmp/c465_long.npz"); G = Book("/tmp/c465_ig.npz"); IG0 = np.datetime64("2026-11-18")
def run_multi(s, sig, pull=.25, win=6, buf=0.0, slip=0.0, prio="time"):
    ix = np.flatnonzero(sig); ix = ix[np.isfinite(s.A[ix]) & (ix + 1 < s.N)]; out = []; busy = -1; n = 0; nsig = 0
    while n < len(ix):
        i = ix[n]
        if i <= busy: n += 1; continue
        best = None; q = n
        while q < len(ix) and (best is None or ix[q] < best[0]):      # an order from signal q exists only if that signal bar closed before the winning fill bar
            iq = ix[q]; sd = int(sig[iq]); f = s.find_fill(iq, sd, pull, iq + 1, iq + win, "through", buf, slip)
            if f is not None:
                lim = s.O[iq + 1] - sd * pull * s.A[iq]
                if best is None or f[0] < best[0] or (f[0] == best[0] and sd == best[3] and sd * (lim - best[4]) > 0): best = (f[0], f[1], iq, sd, lim)
            q += 1
        nsig += 1
        if best is None: n += 1; out.append((i, int(sig[i]), np.nan, -1, 0, -1)); continue
        jf, p, iq, sd, _ = best; px, jx = s.manage(iq, jf, p, sd, True)
        if px is None: break
        busy = jx; out.append((iq, sd, sd * (px - p) - s.cost[iq + 1], jx, 1, jf))
    d = pd.DataFrame(out, columns=["i", "side", "pts", "jx", "filled", "jf"]); d["t"] = s.IDX[d.i.values]; d.attrs["nsig"] = nsig; return d
def igf(d): return d[d.t >= IG0]
def L3(d): return " ".join(f"{v[1]:+6.0f}" for v in stats(d, PER).values())
E = B.run(); EG = igf(G.run()); E2 = B.run(sig=B.sig_plain)
def row(lab, d, g, e=E, eg=EG):
    x = d[d.filled == 1]; I = x[x.t < np.datetime64("2026")]
    print(f"{lab:52s} {L3(d)} | n {len(x)} | wm {worst_month(d):+5.0f} | t {tstat(I.pts):+.2f} | IG {g[g.filled==1].pts.sum():+6.0f} | paired daily t v live: " +
          " ".join(f"{paired_t(d, e, np.datetime64(a), np.datetime64(b))[0]:+.2f}" for a, b in PER.values()) + f" all {paired_t(d, e, np.datetime64('2020'), np.datetime64('2027'))[0]:+.2f}" + (f" IG {paired_t(g, eg, IG0, np.datetime64('2027'))[0]:+.2f}" if eg is not None else ""), flush=True)
print(f"{'E0 live market':52s} {L3(E)} | n {len(E)} | wm {worst_month(E):+5.0f} | IG {EG.pts.sum():+6.0f}")
row("P1 as the original models it", B.run(pull=.25), igf(G.run(pull=.25)))
for b_, sl in ((0, 0), (0.5, 0), (1, 0), (2, 0)):
    row(f"TRUE several orders, first hit wins, {b_} pt through", run_multi(B, B.sig_blk, buf=b_, slip=sl), igf(run_multi(G, G.sig_blk, buf=b_, slip=sl)))
for b_ in (0, 0.5, 1, 2):
    row(f"ONE order (replace), {b_} pt through", B.run(pull=.25, pending="replace", buf=b_), igf(G.run(pull=.25, pending="replace", buf=b_)))
for p_, w in ((.15, 6), (.35, 6), (.5, 6), (.25, 12), (.5, 12)):
    row(f"ONE order (replace) pull {p_} {w*5}m", B.run(pull=p_, win=w, pending="replace"), igf(G.run(pull=p_, win=w, pending="replace")))
    row(f"TRUE several orders      pull {p_} {w*5}m", run_multi(B, B.sig_blk, pull=p_, win=w), igf(run_multi(G, G.sig_blk, pull=p_, win=w)))
print("no 10:00 block:")
print(f"{'E0 live market, no block':52s} {L3(E2)}")
row("P1 original mechanics, no block", B.run(sig=B.sig_plain, pull=.25), igf(G.run(sig=G.sig_plain, pull=.25)), E2, None)
row("ONE order (replace), no block", B.run(sig=B.sig_plain, pull=.25, pending="replace"), igf(G.run(sig=G.sig_plain, pull=.25, pending="replace")), E2, None)
row("TRUE several orders, no block", run_multi(B, B.sig_plain), igf(run_multi(G, G.sig_plain)), E2, None)
# how often does a later order get hit before an earlier one that the original would have used?
M = run_multi(B, B.sig_blk); P = B.run(pull=.25); pm = set(P[P.filled == 1].i); mm = set(M[M.filled == 1].i)
print(f"original P1 trades {len(pm)}, true-multi trades {len(mm)}, same signal bar in both {len(pm & mm)}")
# signal runs: how many signals follow within 6 bars of an unfilled order
ix = np.flatnonzero(B.sig_blk); gap = np.diff(ix); print(f"signals: {len(ix)}; next signal within 1 bar {100*(gap==1).mean():.0f}%, within 6 bars {100*(gap<=6).mean():.0f}%")
x = M[M.filled == 1]; print(f"true-multi: trades whose exit bar = fill bar (stopped in the fill bar) {(x.jx == x.jf).sum()}")
d = 0.25 * B.A[ix]; d = d[np.isfinite(d)]; print(f"order distance 0.25 ATR in points: median {np.median(d):.1f}, 10th pct {np.percentile(d,10):.1f}, 1st pct {np.percentile(d,1):.1f}, share under 4 pts {100*(d<4).mean():.1f}%")
