"""Doc 302 follow-up: the CUSUM path ALONE (price-only: Page two-sided CUSUM on standardised 5-min returns k 0.5 h 4, entry only when the
HTF EMA20/50 agrees, 12-bar cooloff) with his panel exits, Tue/Wed off, all hours ex his skip hours, on the long NQ 5-min history
(Dukascopy 2020 -> Nov 2026, via run on the joined file). Parameters fixed in advance (doc 302); judged by year and 2020-23 vs 2024-26."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
F = P7.features(d); a = F.atr.values; htf = F.htf.values; C_ = F.close.values; N = len(F); dow = lt.dayofweek.values
r = np.r_[0, np.diff(np.log(C_))]; sd = pd.Series(r).rolling(100).std().shift(1).values; z = np.where(sd > 0, r / sd, 0)
cus = np.zeros(N, int); sp = sn = 0.0; cool = 0
for i in range(N):
    if cool: cool -= 1; continue
    if not np.isfinite(z[i]): continue
    sp = max(0.0, sp + z[i] - 0.5); sn = max(0.0, sn - z[i] - 0.5)
    if sp > 4 or sn > 4:
        D = 1 if sp > 4 else -1; sp = sn = 0.0; cool = 12
        if htf[i] == D: cus[i] = D
for name, tw in (("CUSUM path, Tue-Wed off", True), ("CUSUM path, all weekdays", False)):
    ok = (cus != 0) & np.isfinite(a) & EL
    if tw: ok &= ~np.isin(dow, (1, 2))
    ix = np.where(ok)[0]
    sf = lambda x, ix=ix: sigframe(F.index[ix], cus[ix].astype(int), "market", np.nan, np.maximum(P7.STOP, P7.V11_STOP_ATR * a[ix]), P7.TGT_ATR * a[ix], P7.CAP, dist=True)
    key = f"CUSUMLONG {name}"; G.judge(key, d, sf, manage=ign_manage)
    t = pd.read_csv(f"{G.OUT}/{key.replace(' ', '_').replace('/', '-')}_trades.csv", parse_dates=["t"])
    y = t.groupby(t.t.dt.year).pts.agg(["count", "mean", "sum"]).round(2)
    a1, a2 = t[t.t < "2024-01-01"].pts, t[t.t >= "2024-01-01"].pts
    print(f"\n{name}: n {len(t)} pts/trade {t.pts.mean():+.2f} t {t.pts.mean()/t.pts.std()*np.sqrt(len(t)):+.2f} | 2020-23 {a1.mean():+.2f} (n {len(a1)}) | 2024-26 {a2.mean():+.2f} (n {len(a2)})")
    print(y.to_string())
