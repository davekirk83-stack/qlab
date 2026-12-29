"""Check 6: alternatives compared by simulation. Trades: live-faithful backtest 2024-26 (sd about 57 pts), 10-trade blocks, mean shifted to the assumed true edge.
Start: closed result +5.69. Book stops for good at closed result <= -15 (checked before each entry, as live_lost()). 900 trades a year (live rate)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(5286); t = pd.read_csv("bt_faithful_v0.csv", parse_dates=["t"]); b = t[t.t >= "2024-01-01"].pts.values; N = len(b); START = 5.69
def paths(edge, ntr, n=20000, blk=10):
    v = b - b.mean() + edge; nb = ntr // blk + 1; s = rng.integers(0, N - blk, size=(n, nb)); return v[(s[:, :, None] + np.arange(blk)[None, None, :]).reshape(n, -1)[:, :ntr]]
def run(P, rule):
    n, T = P.shape; cum = np.full(n, START); alive = np.ones(n, bool); hit_at = np.full(n, -1); k = np.zeros(n, int)
    for j in range(T):
        alive &= cum > -15.0
        hit_at[(~alive) & (hit_at < 0)] = j
        sz = rule(cum, j, k); cum = np.where(alive, cum + P[:, j] * sz, cum); k += alive
    return cum - START, hit_at
rules = {
 "A stay at 1 lot":                      lambda c, j, k: np.full(len(c), 0.01),
 "B 2 lots now as proposed (limit 15)":  lambda c, j, k: np.full(len(c), 0.02),
 "C 2 lots only while result >= 0":      lambda c, j, k: np.where(c >= 0.0, 0.02, 0.01),
 "D 2 lots only while result >= +2":     lambda c, j, k: np.where(c >= 2.0, 0.02, 0.01),
 "E 1 lot for 67 more trades, then 2":   lambda c, j, k: np.where(k >= 67, 0.02, 0.01),
}
for edge in (0.0, 0.3, 1.4, -1.0, 5.0):
    P = paths(edge, 900); print(f"true edge {edge:+.1f} pts/trade (12 months, 900 trades; pounds are the change from today)")
    for lab, rule in rules.items():
        d, h = run(P, rule); h3 = np.mean((h >= 0) & (h <= 225)); h6 = np.mean((h >= 0) & (h <= 450)); h12 = np.mean(h >= 0)
        print(f"   {lab:38s}: stopped at the limit within 3m {h3:5.1%} 6m {h6:5.1%} 12m {h12:5.1%} | 12m mean {d.mean():+6.1f} median {np.median(d):+6.1f} 5th pct {np.percentile(d,5):+6.1f} 95th {np.percentile(d,95):+6.1f} worst {d.min():+6.1f} | P(below today) {np.mean(d<0):.0%}")
