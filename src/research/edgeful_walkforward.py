"""Doc 536 - edgeful's METHOD built as they describe it (DK 31 Dec 2026 13:25 "Kill kill kill": I had tested fixed settings, a literal first version).
Their article: "every 2 weeks, we run the optimizer for each ticker, strategy and session on the most recent 6 months of data"; settings found "for each
weekday and combine[d] into one strategy"; found "on the first 80% of the data, then ... an out-of-sample validation on the last 20%".
BUILD (rules fixed before the run):
 Strategy = opening-range breakout, New York. For each day every cell of a grid is simulated once:
   range 15 / 30 / 60 minutes; side long-only / short-only / both (first break); target 0.25, 0.5, 0.75, 1, 1.5, 2 ranges or none (hold to the close);
   stop 0.25, 0.5, 0.75, 1, 1.5, 2 ranges from the entry. 3 x 3 x 7 x 6 = 378 cells, plus "do not trade".
 Every 10 trading days, for EACH WEEKDAY separately, pick the cell with the highest total net profit over the trailing 126 trading days (that weekday's
 days only, at least 8 trades), then trade that cell on that weekday for the next 10 trading days. Roll forward through the whole history.
 Variants: WF-A as above. WF-B their 80/20: pick on the first 80% of the window, trade it only if it also made money on the last 20%.
           WF-C one cell for all weekdays (no weekday tuning), to see what the weekday tuning adds. WF-D pick by profit factor instead of profit.
 Comparisons: the average of all cells (what a random setting makes); the best single fixed cell in hindsight (the ceiling, not achievable);
 and a shuffle test: the same walk-forward with each weekday's days put in random order (destroys any persistence of what worked; 20 shuffles).
 Their "tracker" (WF-E): as WF-A, but a weekday's cell is switched off when its live result since selection is below -1.5 times its average loss... kept
 simple: switched off for the rest of the 10 days after 2 losing trades in a row.
Markets: QQQ ($NQ) and SPY ($ES), 1-minute, 2016-Nov 2026. Cost 0.87bp a side. Stop before target inside a bar; stop only on the entry bar.
JUDGED on the walked-forward trades only (never the fitting window): after cost per trade, t, by year, both halves, against the grid average and the shuffle.
A result that makes money goes to a paper ledger running the same refit; it is then sent to the independent checker."""
import numpy as np, pandas as pd, sys, warnings; warnings.filterwarnings("ignore")
C = 0.87e-4; RNG = (15, 30, 60); TP = (.25, .5, .75, 1, 1.5, 2, None); SL = (.25, .5, .75, 1, 1.5, 2); WIN, STEP, MINN = 126, 10, 8
def first_le(run_min, x): return int(np.searchsorted(-run_min, -x, side="left"))     # first idx where running min <= x
def first_ge(run_max, x): return int(np.searchsorted(run_max, x, side="left"))
def day_cells(o, h, l, c, mins):
    """returns res[range, side(L,S,B), tp, sl] in return units (nan = no trade)"""
    out = np.full((len(RNG), 3, len(TP), len(SL)), np.nan)
    for ri, rm in enumerate(RNG):
        ir = int(np.searchsorted(mins, rm))
        if ir >= len(c) - 5: continue
        H, L = h[:ir].max(), l[:ir].min(); W = H - L
        if W <= 0: continue
        ent = {}
        for s, name in ((1, 0), (-1, 1)):
            hit = np.where(h[ir:] > H)[0] if s == 1 else np.where(l[ir:] < L)[0]
            if not len(hit): continue
            k = hit[0] + ir; e = max(H, o[k]) if s == 1 else min(L, o[k]); hh, ll, oo = h[k:], l[k:], o[k:]
            adv = np.minimum.accumulate(ll) if s == 1 else np.maximum.accumulate(hh); fav = np.maximum.accumulate(hh[1:]) if s == 1 else np.minimum.accumulate(ll[1:]); n = len(hh)
            for si, sl in enumerate(SL):
                st = e - s * sl * W; i_s = first_le(adv, st) if s == 1 else first_ge(adv, st)
                for ti, tp in enumerate(TP):
                    if tp is None: i_t = n + 1
                    else:
                        tg = e + s * tp * W; j = (first_ge(fav, tg) if s == 1 else first_le(fav, tg)) if len(fav) else n; i_t = j + 1 if j < len(fav) else n + 1
                    if i_s < n and i_s <= i_t: px = st if i_s == 0 else (min(st, oo[i_s]) if s == 1 else max(st, oo[i_s]))
                    elif i_t < n: px = tg
                    else: px = c[-1]
                    out[ri, name, ti, si] = s * (px / e - 1) - 2 * C
            ent[s] = k
        if 1 in ent and -1 in ent and ent[1] != ent[-1]: out[ri, 2] = out[ri, 0] if ent[1] < ent[-1] else out[ri, 1]
        elif 1 in ent and -1 not in ent: out[ri, 2] = out[ri, 0]
        elif -1 in ent and 1 not in ent: out[ri, 2] = out[ri, 1]
    return out.ravel()
def load(mk):
    d = pd.read_csv(f"data_alpaca/{mk}_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59"); days, M = [], []
    for day, g in d.groupby(d.index.date):
        mins = (g.index.hour * 60 + g.index.minute - 570).values
        if len(g) < 370 or mins[0] != 0: continue
        days.append(pd.Timestamp(day)); M.append(day_cells(g.open.values, g.high.values, g.low.values, g.close.values, mins))
    return pd.DatetimeIndex(days), np.array(M)
def pf(x):
    g = np.nansum(np.where(x > 0, x, 0), 0); b = -np.nansum(np.where(x < 0, x, 0), 0); return np.where(b > 0, g / np.maximum(b, 1e-12), 0)
def walk(days, M, mode="A", order=None):
    """returns list of (day, ret) for the walked-forward trades"""
    wd = days.weekday.values; idx = np.arange(len(days)) if order is None else order; out = []; choice = {}
    for t0 in range(WIN, len(days), STEP):
        tr = idx[t0 - WIN:t0]; te = idx[t0:t0 + STEP]
        groups = [None] if mode == "C" else range(5)
        for w in groups:
            a = tr if w is None else tr[wd[tr] == w]; X = M[a]; cnt = np.sum(~np.isnan(X), 0)
            if mode == "B": cut = int(len(a) * .8); X1, X2 = X[:cut], X[cut:]
            else: X1 = X
            sc = pf(X1) if mode == "D" else np.nansum(X1, 0); sc = np.where(cnt >= (MINN if w is not None else 40), sc, -np.inf); j = int(np.argmax(sc))
            ok = np.isfinite(sc[j]) and (sc[j] > (1 if mode == "D" else 0))
            if mode == "B" and ok: ok = np.nansum(X2[:, j]) > 0
            choice[w] = j if ok else None
        streak = {w: 0 for w in range(5)}
        for i in te:
            j = choice[None] if mode == "C" else choice[wd[i]]
            if j is None: continue
            if mode == "E" and streak[wd[i]] >= 2: continue
            r = M[i, j]
            if np.isnan(r): continue
            out.append((days[i], r)); streak[wd[i]] = streak[wd[i]] + 1 if r < 0 else 0
    return pd.DataFrame(out, columns=["day", "r"])
def stats(T):
    if len(T) < 30: return "too few"
    x = T.r * 1e4; y = T.day.dt.year; ys = sorted(y.unique()); half = ys[len(ys) // 2]; yr = x.groupby(y).sum(); t = x.mean() / (x.std() / len(x) ** .5)
    return f"n {len(x):4d} ({len(x)/len(ys):3.0f}/yr) | {x.mean():+5.2f}bp a trade (t {t:+.1f}) | total {x.sum()/100:+6.1f}% | halves {x[y<half].mean():+5.2f} / {x[y>=half].mean():+5.2f} | years up {(yr>0).sum()}/{len(yr)} | won {(x>0).mean():.0%} | 2026 {x[y==2026].mean():+5.2f}"
if __name__ == "__main__":
    rs = np.random.default_rng(5)
    for mk in ("QQQ", "SPY"):
        days, M = load(mk); print(f"\n===== {mk}: {len(days)} sessions, {M.shape[1]} cells; walked-forward trades start {days[WIN].date()}")
        allc = np.nanmean(M[WIN:], 0) * 1e4; tot = np.nansum(M[WIN:], 0); best = int(np.argmax(tot)); print(f"  grid, fixed settings: average cell {np.nanmean(allc):+.2f}bp a trade; cells positive {np.mean(tot>0):.0%}; best fixed cell in hindsight {allc[best]:+.2f}bp (total {tot[best]*100:+.0f}%), worst {allc[int(np.argmin(tot))]:+.2f}bp")
        res = {}
        for mode, lab in (("A", "WF-A refit every 2 weeks, per weekday, best profit on trailing 6 months"), ("B", "WF-B same, with their 80/20 validation gate"), ("C", "WF-C one setting for all weekdays"), ("D", "WF-D per weekday, picked by profit factor"), ("E", "WF-E as A, weekday switched off after 2 losses in a row")):
            T = walk(days, M, mode); res[mode] = T; print(f"  {lab:74s} {stats(T)}"); T.to_csv(f"runs/research/maps/edgeful_wf_{mk}_{mode}.csv", index=False)
        sh = []
        for _ in range(20):
            order = np.arange(len(days)); wdv = days.weekday.values
            for w in range(5): ii = np.where(wdv == w)[0]; order[ii] = rs.permutation(ii)
            T = walk(days, M, "A", order); sh.append(T.r.mean() * 1e4)
        a = res["A"].r.mean() * 1e4; print(f"  shuffle test (days in random order within each weekday, 20 runs): mean {np.mean(sh):+.2f}bp, range {min(sh):+.2f} to {max(sh):+.2f}; real WF-A {a:+.2f}bp beats {np.mean(np.array(sh) < a):.0%} of them")
        T = res["A"]; x = T.set_index("day").r * 1e4; print("  WF-A by year (bp a trade): " + " | ".join(f"{y} {v:+.1f}" for y, v in x.groupby(x.index.year).mean().items()))
        # their headline: in-sample profit factor of the chosen settings against what they then made
        ins, oos = [], []; wdv = days.weekday.values
        for t0 in range(WIN, len(days), STEP):
            for w in range(5):
                a_ = np.arange(t0 - WIN, t0); a_ = a_[wdv[a_] == w]; X = M[a_]; sc = np.where(np.sum(~np.isnan(X), 0) >= MINN, np.nansum(X, 0), -np.inf); j = int(np.argmax(sc))
                if np.isfinite(sc[j]) and sc[j] > 0:
                    te = np.arange(t0, min(t0 + STEP, len(days))); te = te[wdv[te] == w]; ins.extend(X[:, j][~np.isnan(X[:, j])]); oos.extend(M[te, j][~np.isnan(M[te, j])])
        ins, oos = np.array(ins), np.array(oos); f = lambda z: z[z > 0].sum() / max(-z[z < 0].sum(), 1e-12)
        print(f"  the chosen settings INSIDE their fitting window: {ins.mean()*1e4:+.1f}bp a trade, profit factor {f(ins):.2f}, won {np.mean(ins>0):.0%}  ->  the SAME settings on the next two weeks: {oos.mean()*1e4:+.2f}bp, profit factor {f(oos):.2f}, won {np.mean(oos>0):.0%}")
