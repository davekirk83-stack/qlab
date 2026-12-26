"""Doc 475 (26 Dec 2026) - big-move scanner: the flags. DK 26 Dec: "we also need a scanner for crypto and stocks ... that tracks momentum or structural
moves that suggest major upside risks or downside". One definition used by the study (src/research/move_scan_test.py) and by the scanner (src/move_scan.py).
Every flag is known at the day's close. d: DataFrame with open, high, low, close, volume (daily). Returns a DataFrame of booleans, same index.
UP  U1 base breakout   close at a new 252-day high, the 126 days before it within a 30% range (60% for crypto), volume at least 1.5x its 50-day average
    U2 trend turn      close crosses above its 200-day average after at least 120 of the previous 126 closes below it
    U3 thrust off low  up 25% or more in 20 days (40% crypto) having been within 10% of its 252-day low at the start of them
    U4 leader          12-month return skipping the last month in the top tenth of the universe that day, and above its 200-day   (needs the universe: set by caller)
DOWN D1 trend break    close crosses below its 200-day average after at least 120 of the previous 126 closes above it
    D2 breakdown       close at a new 252-day low on volume at least 1.5x its 50-day average
    D3 failed breakout made a 252-day high within the last 20 days and now 15% or more below it (25% crypto)
    D4 laggard         12-1 month return in the bottom tenth of the universe that day, and below its 200-day                   (needs the universe)"""
import numpy as np, pandas as pd
FLAGS = {"U1": "base breakout", "U2": "trend turn up", "U3": "thrust off the low", "U4": "leader", "D1": "trend break down", "D2": "breakdown on volume", "D3": "failed breakout", "D4": "laggard"}
def flags(d, crypto=False):
    c, h, l, v = d.close, d.high, d.low, d.volume; ma = c.rolling(200).mean(); v50 = v.rolling(50).mean().shift(1); F = pd.DataFrame(index=d.index)
    hi252 = c.rolling(252).max().shift(1); lo252 = c.rolling(252).min().shift(1); rng = (h.rolling(126).max() / l.rolling(126).min() - 1).shift(1)
    F["U1"] = (c > hi252) & (rng < (0.60 if crypto else 0.30)) & (v >= 1.5 * v50)
    below = (c < ma).astype(float).rolling(126).sum().shift(1); above = (c > ma).astype(float).rolling(126).sum().shift(1)
    F["U2"] = (c > ma) & (c.shift(1) <= ma.shift(1)) & (below >= 120)
    F["U3"] = (c / c.shift(20) - 1 >= (0.40 if crypto else 0.25)) & (c.shift(20) <= 1.10 * c.rolling(252).min().shift(20))
    F["D1"] = (c < ma) & (c.shift(1) >= ma.shift(1)) & (above >= 120)
    F["D2"] = (c < lo252) & (v >= 1.5 * v50)
    rh = c.rolling(20).max(); madehigh = (c.rolling(20).max() >= c.rolling(272).max() * 0.9999)
    F["D3"] = madehigh & (c <= rh * (1 - (0.25 if crypto else 0.15))) & (c.shift(1) > rh.shift(1) * (1 - (0.25 if crypto else 0.15)))
    F["mom"] = c.shift(21) / c.shift(252) - 1; F["above200"] = c > ma
    return F
def add_rank_flags(M, A):
    """M: momentum by date x symbol, A: above-200-day by date x symbol -> U4, D4 frames."""
    r = M.rank(axis=1, pct=True); n = M.notna().sum(axis=1); ok = n >= 10
    return (r >= 0.9) & A & ok.values[:, None], (r <= 0.1) & ~A & M.notna() & ok.values[:, None]
