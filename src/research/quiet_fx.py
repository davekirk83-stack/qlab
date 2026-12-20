"""Doc 394 - quiet-period range buy/sell on currencies, with BOTH sides of the price. DK 20 Dec 05:36 (Barbados): "I still want you to create a
working range buy/sell for quiet periods one way or another". Standing task, plan in doc 393. Searched first (standing rule, docs/STANDING-RULE-look-online-first.md).
WHY THE LAST ONE FAILED (doc 392): bid-only prices, so out-of-hours buys filled at prices no buyer could get, and the FX files are stored at 100x.
DATA: Dukascopy 1-minute BID (data_dukas/) and ASK (data_dukas_ask/), 2020 - Dec 2026, eight pairs. Files at 100x are divided by 100 (checked by median price).
COST MODEL (fixed before the run, calibrated on IG's own logged demo spreads, runs/ig_demo/bars_GBPUSD_*, bars_USDJPY_*: IG 1.5 / 1.0 pips all day against
Dukascopy 0.8 / 0.5, and 16.9 / 12.0 in the rollover hour against 3-5): IG spread on each minute = max(FLOOR, 2 x Dukascopy spread), and 5 x Dukascopy
spread from 16:55 to 18:05 New York. IG bid = mid - half, IG ask = mid + half. Buys fill at IG ask, sells at IG bid, stops trigger on the side that closes.
FLOOR pips: EURUSD 1.0, GBPUSD 1.5, AUDUSD 1.0, USDJPY 1.0, USDCHF 2.0, EURGBP 1.5, EURCHF 3.0, AUDNZD 4.0 (GBPUSD, USDJPY logged; the rest IG's
published minimum x 1.6, the ratio logged/published on those two). No position is opened 16:45-18:15 New York and none is held through it, so no
overnight financing applies. A "raw" run at Dukascopy's own spread is printed for information only and counts for nothing.
15-minute bars built from the minutes. Signals on the mid. New York time by the real clock (daylight saving handled).
QUIET WINDOW Q = 18:15 to 06:00 New York (after the rollover, through Asia, to before the London/NY overlap). DailyFX's published window is 14:00-06:00;
the 14:00-16:45 part is run as a separate line (QA), not counted.
TEST A - DailyFX range trade as published (24m client trades study): RSI 14 on 15-minute closes. Buy when RSI crosses up through 30, sell short when
  it crosses down through 70; fill at the next bar's open. Only inside Q. Exit on the opposite cross (and reverse if still inside Q), or flat at 06:00.
  Hard stop 3 x ATR14 from entry. A1 as above. A2 adds: take profit when RSI crosses 50.
  A0 CONTROL: the same A1 rules in the busy hours 06:00-14:00 New York. If the timing claim is real, A0 should be clearly worse than A1.
TEST B - Krohn, Mueller, Whelan "FX premia around the clock" (data to 2014; ours is all after it): B1 hold dollars against the foreign currency from
  18:15 to 08:30 New York every weekday night; B2 hold the foreign currency against dollars 08:30 to 16:45. Dollar pairs only.
TEST C - our band ladder with honest fills: EMA20 +/- ATR14 on 15-minute mid. Inside Q, resting buy at EMA-2ATR and a second at EMA-3ATR (levels from
  the bar before; a buy fills only if the IG ASK trades down to it), sell at the EMA (fills only if the IG BID trades up to it), stop for all at
  EMA-4.5ATR fixed when the first rung fills, flat at 06:00. Mirror image for sells. Inside a bar the stop is taken before the target.
COUNTED MARKETS (the European pairs DailyFX named, plus the two European crosses): EURUSD, GBPUSD, USDCHF, EURGBP, EURCHF. For B: EURUSD, GBPUSD,
  USDCHF, AUDUSD. SHOWN NOT COUNTED: AUDNZD, AUDUSD, USDJPY (KMW found the yen is the exception).
PERIODS: P1 2020-22, P2 2023-24, P3 2025-26.
RESULT UNIT: percent of the position's face value per trade, summed (no compounding, one unit per rung).
PASS (goes to an independent rebuild, then the IG DEMO; nothing live, DK decides): on the counted markets pooled, after the IG cost model,
  positive in P1 AND P2 AND P3; at least 3 counted markets positive overall; still positive pooled with the window start moved to 20:00 New York
  (two hours clear of the rollover); and the t-statistic of the pooled daily result above 2. Five lines are tested (A1, A2, B1, B2, C), so one pass
  among five is weaker evidence than it looks; said in the write-up. Money first. Not final until independently rebuilt."""
import sys, glob, numpy as np, pandas as pd
PAIRS = {"EURUSD": (1.1, 1.0), "GBPUSD": (1.3, 1.5), "AUDUSD": (0.68, 1.0), "USDJPY": (130, 1.0), "USDCHF": (0.9, 2.0), "EURGBP": (0.86, 1.5), "EURCHF": (1.0, 3.0), "AUDNZD": (1.08, 4.0)}
COUNT = ["EURUSD", "GBPUSD", "USDCHF", "EURGBP", "EURCHF"]; COUNT_B = ["EURUSD", "GBPUSD", "USDCHF", "AUDUSD"]
def load(p, raw=False):
    ref, floor = PAIRS[p]; pip = 0.01 if p == "USDJPY" else 0.0001
    b = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas/{p}_20??_1m.csv.gz"))]); a = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas_ask/{p}_20??_1m.csv.gz"))])
    m = b.merge(a, on="ts", suffixes=("_b", "_a")); m["ts"] = pd.to_datetime(m.ts, utc=True); m = m.drop_duplicates("ts").sort_values("ts").set_index("ts")
    sc = 100.0 if m.close_b.median() / ref > 10 else 1.0
    ny = m.index.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute
    roll = (mins >= 16 * 60 + 55) & (mins < 18 * 60 + 5)
    dsp = ((m.close_a - m.close_b) / sc).clip(lower=0).values
    half = dsp / 2 if raw else np.maximum(floor * pip, np.where(roll, 5, 2) * dsp) / 2
    o = {}
    for f in ("open", "high", "low", "close"):
        mid = (m[f + "_a"].values + m[f + "_b"].values) / 2 / sc; o["m" + f[0]] = mid; o["b" + f[0]] = mid - half; o["a" + f[0]] = mid + half
    d = pd.DataFrame(o, index=m.index)
    agg = {}
    for s in "mba": agg.update({s + "o": "first", s + "h": "max", s + "l": "min", s + "c": "last"})
    q = d.resample("15min", label="left", closed="left").agg(agg).dropna()
    ny = q.index.tz_convert("America/New_York"); q["mins"] = ny.hour * 60 + ny.minute; q["nyd"] = (ny + pd.Timedelta(hours=6)).date  # session date: evening belongs to next day
    return q
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().values; dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    return 100 - 100 / (1 + up / np.where(dn == 0, 1e-12, dn))
def atr(q, n=14):
    pc = np.r_[q.mc.values[0], q.mc.values[:-1]]; tr = np.maximum(q.mh.values - q.ml.values, np.maximum(abs(q.mh.values - pc), abs(q.ml.values - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values
def inwin(m, w):
    s, e = w; return (m >= s) | (m < e) if s > e else (m >= s) & (m < e)
Q = (18 * 60 + 15, 6 * 60); QLATE = (20 * 60, 6 * 60); QA = (14 * 60, 16 * 60 + 45); BUSY = (6 * 60, 14 * 60)
def test_a(q, w, tp50=False):
    r = rsi(q.mc.values); a = atr(q); m = q.mins.values; W = inwin(m, w); out = []; pos = 0; ep = st = 0.0; t0 = None; n = len(q)
    ao, bo, bl, ah, bc, ac = q.ao.values, q.bo.values, q.bl.values, q.ah.values, q.bc.values, q.ac.values; idx = q.index
    def close(i, px, why):
        nonlocal pos
        out.append((t0, pos * (px - ep) / ep, why)); pos = 0
    for i in range(30, n - 1):
        up = r[i - 1] < 30 <= r[i]; dn = r[i - 1] > 70 >= r[i]
        if pos:
            if pos > 0 and bl[i] <= st: close(i, min(st, bo[i]), "stop"); continue
            if pos < 0 and ah[i] >= st: close(i, max(st, ao[i]), "stop"); continue
            if not W[i + 1]: close(i, bc[i] if pos > 0 else ac[i], "time"); continue
            if (pos > 0 and dn) or (pos < 0 and up): close(i, bo[i + 1] if pos > 0 else ao[i + 1], "opp")
            elif tp50 and ((pos > 0 and r[i - 1] < 50 <= r[i]) or (pos < 0 and r[i - 1] > 50 >= r[i])): close(i, bo[i + 1] if pos > 0 else ao[i + 1], "tp"); continue
        if pos == 0 and W[i + 1] and i + 2 < n and W[i + 2] and (up or dn):
            pos = 1 if up else -1; ep = ao[i + 1] if up else bo[i + 1]; st = ep - pos * 3 * a[i]; t0 = idx[i + 1]
    return out
def test_c(q, w):
    c = q.mc.values; e = pd.Series(c).ewm(span=20, adjust=False).mean().values; a = atr(q); m = q.mins.values; W = inwin(m, w); out = []; n = len(q); idx = q.index
    for side in (1, -1):
        # for sells, mirror: "buy price" series is the bid for shorts' entry, exit at ask
        ent_o, ent_x = (q.ao.values, q.al.values) if side > 0 else (q.bo.values, q.bh.values)
        ex_o, ex_fav, ex_adv, ex_c = (q.bo.values, q.bh.values, q.bl.values, q.bc.values) if side > 0 else (q.ao.values, q.al.values, q.ah.values, q.ac.values)
        fills = []; st = 0.0; t0 = None; tried = set()
        for i in range(30, n):
            j = i - 1
            if fills:
                if side * (ex_adv[i] - st) <= 0:
                    px = min(st, ex_o[i]) if side > 0 else max(st, ex_o[i]); out += [(t0, side * (px - f) / f, "stop") for f in fills]; fills = []; tried = set(); continue
                tgt = e[j]
                if side * (ex_fav[i] - tgt) >= 0:
                    px = max(tgt, ex_o[i]) if side > 0 else min(tgt, ex_o[i]); out += [(t0, side * (px - f) / f, "mid") for f in fills]; fills = []; tried = set(); continue
                if not W[i] or (i + 1 < n and not W[i + 1]):
                    out += [(t0, side * (ex_c[i] - f) / f, "time") for f in fills]; fills = []; tried = set(); continue
            if W[i] and i + 1 < n and W[i + 1]:
                for k, mult in enumerate((2.0, 3.0)):
                    if k in tried or (k == 1 and not fills): continue
                    lvl = e[j] - side * mult * a[j]
                    if side * (ent_x[i] - lvl) <= 0:
                        f = min(lvl, ent_o[i]) if side > 0 else max(lvl, ent_o[i])
                        if not fills: st = e[j] - side * 4.5 * a[j]; t0 = idx[i]
                        fills.append(f); tried.add(k)
            if not fills: tried = set()
    return out
def test_b(q, p):
    usd_base = p.startswith("USD"); o1 = []; o2 = []; g = q.groupby("nyd")
    for d, x in g:
        m = x.mins.values
        ev = x[(m >= 18 * 60 + 15)].head(1); mo = x[(m >= 8 * 60 + 30) & (m < 16 * 60)].head(1); cl = x[(m >= 16 * 60 + 30) & (m < 16 * 60 + 45)].tail(1)
        if len(ev) and len(mo) and ev.index[0] < mo.index[0]:
            # long dollars overnight: sell foreign (pair) unless USD is the base
            r = (mo.bo.values[0] - ev.ao.values[0]) / ev.ao.values[0] if usd_base else (ev.bo.values[0] - mo.ao.values[0]) / ev.bo.values[0]; o1.append((ev.index[0], r, "b1"))
        if len(mo) and len(cl) and mo.index[0] < cl.index[0]:
            r = (mo.bo.values[0] - cl.ac.values[0]) / mo.bo.values[0] if usd_base else (cl.bc.values[0] - mo.ao.values[0]) / mo.ao.values[0]; o2.append((mo.index[0], r, "b2"))
    return o1, o2
def per(t): return "P1" if t.year <= 2022 else "P2" if t.year <= 2024 else "P3"
if __name__ == "__main__":
    raw = len(sys.argv) > 1 and sys.argv[1] == "raw"; rows = []
    for p in PAIRS:
        q = load(p, raw)
        for name, tr in (("A1", test_a(q, Q)), ("A2", test_a(q, Q, True)), ("A0busy", test_a(q, BUSY)), ("A1_QA", test_a(q, QA)), ("A1_late", test_a(q, QLATE)), ("A2_late", test_a(q, QLATE, True)), ("C", test_c(q, Q)), ("C_late", test_c(q, QLATE))):
            rows += [(name, p, t, r, w) for t, r, w in tr]
        if "USD" in p:
            b1, b2 = test_b(q, p); rows += [("B1", p, t, r, w) for t, r, w in b1] + [("B2", p, t, r, w) for t, r, w in b2]
        print(p, "done", len(q), flush=True)
    T = pd.DataFrame(rows, columns=["test", "pair", "t", "r", "why"]); T["per"] = T.t.map(per); T.to_csv("runs/research/quiet_fx%s.csv" % ("_raw" if raw else ""), index=False)
    for name in ["A1", "A2", "A0busy", "A1_QA", "A1_late", "A2_late", "B1", "B2", "C", "C_late"]:
        cm = COUNT_B if name[0] == "B" else COUNT; X = T[T.test == name]; U = X[X.pair.isin(cm)]
        if not len(U): continue
        dly = U.groupby(U.t.dt.date).r.sum(); ts = dly.mean() / dly.std() * np.sqrt(len(dly)); eq = dly.cumsum(); dd = (eq - eq.cummax()).min()
        print(f"\n{name}: counted n {len(U)} total {100*U.r.sum():+.1f}% mean {1e4*U.r.mean():+.2f}bp won {(U.r>0).mean():.0%} | " + " ".join(f"{k} {100*v:+.1f}%" for k, v in U.groupby('per').r.sum().items()) + f" | t {ts:+.2f} worst stretch {100*dd:+.1f}% | pairs positive {sum(U[U.pair==k].r.sum()>0 for k in cm)}/{len(cm)}")
        for k in X.pair.unique():
            x = X[X.pair == k]; print(f"   {k:7s}{'' if k in cm else '*'} n {len(x):5d} total {100*x.r.sum():+7.1f}% " + " ".join(f"{a} {100*v:+.1f}%" for a, v in x.groupby('per').r.sum().items()) + " | exits " + str((100 * x.groupby('why').r.sum()).round(1).to_dict()))
    print("\n* shown, not counted")
    for name in (["A1", "A2", "C"] if not raw else []):
        U = T[(T.test == name) & T.pair.isin(COUNT)]; L = T[(T.test == name + "_late") & T.pair.isin(COUNT)]; s = U.groupby("per").r.sum(); dly = U.groupby(U.t.dt.date).r.sum()
        ok = all(s.get(k, 0) > 0 for k in ("P1", "P2", "P3")) and sum(U[U.pair == k].r.sum() > 0 for k in COUNT) >= 3 and L.r.sum() > 0 and dly.mean() / dly.std() * np.sqrt(len(dly)) > 2
        print("PASS", name, ok)
    for name in (["B1", "B2"] if not raw else []):
        U = T[(T.test == name) & T.pair.isin(COUNT_B)]; s = U.groupby("per").r.sum(); dly = U.groupby(U.t.dt.date).r.sum()
        print("PASS", name, all(s.get(k, 0) > 0 for k in ("P1", "P2", "P3")) and sum(U[U.pair == k].r.sum() > 0 for k in COUNT_B) >= 3 and dly.mean() / dly.std() * np.sqrt(len(dly)) > 2)
