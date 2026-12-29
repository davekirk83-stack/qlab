"""Checker 523 - independent engine (own code). 15-minute and 5-minute simulators for the VWAP-dip spot rule."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
COINS = ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC"); TAK = 0.0014
ROOT = "/home/claude/qlab/"
def load5(c):
    b = pd.read_csv(ROOT + f"data_binance/{c}USDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True); return b[["o", "h", "l", "c", "v"]].sort_index()
def to15(b): return b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna().loc["2021":]
def prep(d):
    P = {k.upper(): d[k].values.astype(float) for k in "ohlcv"}; P["idx"] = d.index
    P["day"] = d.index.normalize().values; P["bi"] = (d.index.hour * 4 + d.index.minute // 15).values
    tp = (P["H"] + P["L"] + P["C"]) / 3; g = pd.Series(P["day"])
    pv = pd.Series(tp * P["V"]).groupby(P["day"]).cumsum().values; vv = pd.Series(P["V"]).groupby(P["day"]).cumsum().values
    P["vw"] = np.where(vv > 0, pv / np.where(vv > 0, vv, 1), P["C"])
    P["dop"] = pd.Series(P["O"]).groupby(P["day"]).transform("first").values
    P["eod"] = pd.Series(P["C"]).groupby(P["day"]).transform("last").values
    P["A"] = pd.Series((P["H"] - P["L"]) / P["C"]).rolling(96).mean().values
    P["g"] = P["C"] / P["dop"] - 1
    return P
COLS = ["t", "r", "why", "bar", "dayup", "bars", "i", "e", "bid", "A", "Lj", "Cj", "Oj", "Ci", "vwi", "eod", "x"]
def run(P, mask, depth=2.5, stopk=12, through=0.0, exit="vwap", hard=None, hard_first=True, entry="bid", rng=None, p=1.0):
    """mask: boolean per bar - gain condition true at signal bar. entry 'bid' = resting bid next bar; 'under' = buy the close of any bar under VWAP (control)."""
    O, H, L, C, vw, A, day, bi = (P[k] for k in ("O", "H", "L", "C", "vw", "A", "day", "bi")); n = len(C); out = []; i = 100
    while i < n - 2:
        if not (mask[i] and 8 <= bi[i] < 92 and A[i] == A[i]) or day[i + 1] != day[i]: i += 1; continue
        if entry == "bid":
            bid = vw[i] * (1 - depth * A[i]); j = i + 1
            if bid >= C[i] or not (L[j] < bid * (1 - through)): i += 1; continue
            e = min(bid, O[j])
        else:
            if not (C[i] < vw[i]) or (rng is not None and rng.random() > p): i += 1; continue
            bid = C[i]; e = C[i]; j = i
        k = j; s = e * (1 - hard * A[i]) if hard else None
        while True:
            last = k + 1 >= n or day[k + 1] != day[j]; hit_v = k > j and vw[k - 1] > 0 and (H[k] > vw[k - 1] if exit == "vwap" else C[k] > vw[k])
            hit_h = hard is not None and L[k] <= s
            if hit_h and (hard_first or not hit_v): x = s if k == j else min(s, O[k]); r = x / e - 1 - TAK; why = "hard"; break
            if hit_v:
                if exit == "vwap": x = max(vw[k - 1], O[k]); r = x / e - 1
                else: x = C[k]; r = x / e - 1 - TAK
                why = "vwap"; break
            if stopk and C[k] < e * (1 - stopk * A[i]) and not last: x = O[k + 1]; r = x / e - 1 - TAK; why = "stop"; k += 1; break
            if last: x = C[k]; r = x / e - 1 - TAK; why = "day end"; break
            k += 1
        out.append((P["idx"][j], r * 100, why, bi[j], P["g"][i] * 100, k - j, i, e, bid, A[i], L[j], C[j], O[j], C[i], vw[i], P["eod"][j], x)); i = k + 1
    return pd.DataFrame(out, columns=COLS)
def mt(T):
    m = T.set_index("t").r.resample("ME").sum(); return m.mean() / m.std() * len(m) ** .5 if len(m) > 1 and m.std() > 0 else float("nan")
def st(T):
    if len(T) == 0: return "    0"
    return f"{len(T):5d} | {T.r.mean():+.3f}% each | won {(T.r > 0).mean():3.0%} | total {T.r.sum():+7.0f}% | monthly t {mt(T):+.1f}"
