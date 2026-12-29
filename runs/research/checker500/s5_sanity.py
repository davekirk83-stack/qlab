"""s5: engine sanity. Random bars with NO filter, zero costs: gross R should be ~0 on FX (no drift). Also same-trend-state random entries gross."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
from lib500 import *
rng = np.random.default_rng(5)
for pair in FX5 + FX10:
    m = Mkt(load_fx(pair), pair, 80); N = m.N; adrb = np.nan_to_num(m.adr_abs[m.did]); buf = 0.025 * adrb
    ok = np.flatnonzero((adrb > 0) & (np.arange(N) + 2880 < N)); out = []
    for sd, tr in ((1, m.up & m.bull), (-1, m.dn & m.bear)):
        for lab, pool in (('any', ok), ('trend', ok[tr[ok]])):
            K = np.sort(rng.choice(pool, 20000)); SD = np.full(len(K), sd, np.int64); st = m.C[K] - sd * 0.35 * adrb[K]
            R, G, KX = engine(m.O, m.H, m.L, m.C, m.tday, m.TL, m.TH, K, SD, st, buf, 0.0, 0.0, 2880); out.append(f"{'L' if sd == 1 else 'S'} {lab} {np.nanmean(G):+.3f}")
    print(pair, ' | '.join(out), flush=True)
