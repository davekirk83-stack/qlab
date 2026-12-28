"""Doc 489b - POST-HOC MIRROR of doc 489, tested only on coins it was NOT found on. RULES AND PASS MARKS FIXED BEFORE THIS RUN (28 Dec 2026).

WHY: doc 489's registered rules (R1 short after an OI build-up on an up day, R2 long after one on a down day) LOST on BTC TEST, and the losses sit far outside
random entry days (random-date percentile 3 for R1, 0 for R2). That pattern is CONTINUATION: a big one-day rise in open interest on an up day was followed by
more upside, and on a down day by more downside - the classic 'rising OI confirms the trend' read. That is a post-hoc reading of BTC TEST results (so it is a
hypothesis, not a result). It counts only if it holds on data it was not found on: the nine other coins (ETH, SOL, BNB, XRP, DOGE, LINK, ADA, LTC, AVAX), both
their TRAIN and TEST periods (same dates as doc 489; their metrics start Dec 2021 or later), and BTC 2020-10..2023-06 shown for information.
RULES (identical signal, sizing, costs, entry/exit, one-position-at-a-time and data-gap rules as doc 489; H=7 only):
  C1 LONG after BUILD (z>=2.0) with r_t > 0.      C2 SHORT after BUILD with r_t < 0.
PASS MARKS: for each of C1, C2 on the nine unseen coins pooled:
 N1 MONEY: pooled net bp per trade > 0 in TRAIN and in TEST, and > 0 in both TEST halves (2023-07..2024-12, 2025-01..2026-12), and > 0 on at least 5 of the 9 coins in TEST.
 N2 SPECIFIC: pooled TEST gross minus the same coins' all-days gross for the same direction > 0 (and > 0 in TRAIN).
 N3 PROOF (reported only): t of pooled TEST net >= 2.0 with trades clustered by calendar week (several coins signal on the same day).
Verdict: N1+N2 -> PAPER TRACKING candidate for BTC (and the crypto paper books as a trend-confirmation filter); N1 fails -> the BTC finding is closed as BTC-only/noise.
Then the independent checker rebuilds; event/calendar check on the pooled trade list."""
import os, sys, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oi_buildup_489 as M
COINS = ["ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT", "ADAUSDT", "LTCUSDT", "AVAXUSDT"]
def rule_trades(sym, rule):
    # C1 = LONG after up-day BUILD  == doc489 R1 with sign flipped; C2 = SHORT after down-day BUILD == R2 with sign flipped
    base = M.trades(sym, "R1" if rule == "C1" else "R2", 7).copy()
    base["gross"] = -base["gross"]; base["net"] = base["gross"] - M.COST_RT - M.COST_NIGHT * 7; base["sign"] = -base["sign"]
    base["sym"] = sym; return base
def main():
    P = lambda *a: print(*a, flush=True); END = pd.Timestamp("2026-12-31"); allt = {}
    for rule in ("C1", "C2"):
        sgn = 1 if rule == "C1" else -1; rows = []; per = []
        for sym in COINS:
            try: df = rule_trades(sym, rule)
            except Exception as e: P(rule, sym, "n/a", e); continue
            rows.append(df)
            te = M.stats(df, M.H1[0], END); tr = M.stats(df, M.T0, M.T1)
            allte = M.allday_mean(sym, sgn, 7, M.H1[0], END).mean(); alltr = M.allday_mean(sym, sgn, 7, M.T0, M.T1).mean()
            per.append((sym, tr["n"], tr["net"], te["n"], te["net"], te["gross"] - allte, tr["gross"] - alltr))
        D = pd.concat(rows) if rows else pd.DataFrame(columns=["entry", "net", "gross", "sym"]); allt[rule] = D
        P(f"\n=== {rule} (unseen coins) per coin: TRAIN n/net | TEST n/net | TEST excess | TRAIN excess ===")
        for r in per: P(f"{r[0]:9s} {r[1]:3d}/{r[2]:8.1f} | {r[3]:3d}/{r[4]:8.1f} | {r[5]:8.1f} | {r[6]:8.1f}")
        tr = M.stats(D, M.T0, M.T1); te = M.stats(D, M.H1[0], END); a = M.stats(D, *M.H1); b = M.stats(D, *M.H2)
        npos = sum(1 for r in per if r[3] > 0 and r[4] > 0)
        w = D[D.entry >= M.H1[0]].copy(); w["wk"] = w.entry.dt.to_period("W"); g = w.groupby("wk").net.mean()
        tw = g.mean() / (g.std(ddof=1) / math.sqrt(len(g))) if len(g) > 2 else float("nan")
        exc_te = np.nanmean([r[5] for r in per if r[3] > 0]); exc_tr = np.nanmean([r[6] for r in per if r[1] > 0])
        N1 = tr["net"] > 0 and te["net"] > 0 and a["net"] > 0 and b["net"] > 0 and npos >= 5
        N2 = exc_te > 0 and exc_tr > 0
        P(f"{rule} pooled TRAIN n={tr['n']} net={tr['net']:.1f} | TEST n={te['n']} net={te['net']:.1f} hit={te['hit']:.2f} | halves {a['n']}:{a['net']:.1f} / {b['n']}:{b['net']:.1f} | coins positive in TEST {npos}/9")
        P(f"{rule} N1 money={N1}  N2 specific={N2} (mean TEST excess {exc_te:.1f}, TRAIN excess {exc_tr:.1f})  N3 t (week-clustered)={tw:.2f}")
        D.to_csv(f"runs/research/oi489/trades_unseen_{rule}.csv", index=False)
    # BTC for information
    for rule in ("C1", "C2"):
        df = rule_trades("BTCUSDT", rule); P(f"BTC (info) {rule}: TRAIN {M.stats(df, M.T0, M.T1)}  TEST {M.stats(df, M.H1[0], END)}")
if __name__ == "__main__":
    os.makedirs("runs/research/oi489", exist_ok=True); main()
