from common import *
rng = np.random.default_rng(1); bad = 0; N = 0
for t in range(4000):
    n = 120; r = rng.normal(0, .0006, n); c = 100 * np.exp(np.cumsum(r)); o = np.r_[100, c[:-1]] * (1 + rng.normal(0, .0001, n)); h = np.maximum(o, c) * (1 + abs(rng.normal(0, .0003, n))); l = np.minimum(o, c) * (1 - abs(rng.normal(0, .0003, n)))
    D = mkD(o, h, l, c); j = int(rng.integers(0, 100)); side = int(rng.choice([1, -1])); e = o[j] if rng.random() < .5 else (h[j] + l[j]) / 2; w = e * rng.uniform(.0005, .004)
    stop = e - side * w * rng.uniform(.25, 1.5); tgt = None if rng.random() < .2 else e + side * w * rng.uniform(.3, 3); be = None if (tgt is None or rng.random() < .5) else e + side * abs(tgt - e) * .5
    for mode in ("stopfirst", "neutral"):
        a = sim(o, h, l, c, j, side, e, stop, tgt, be, C1, mode, check_entry_bar=(mode != "neutral")); b = fast(D, j, side, e, stop, tgt, be, C1, mode); N += 1
        if abs(a[0] - b[0]) > 1e-12: bad += 1
print("self-test fast vs slow walker: mismatches", bad, "of", N)
