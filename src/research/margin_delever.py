"""Doc 388B — MARGIN-DEBT DELEVERAGING -> US stocks (new idea, 18 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: nothing in our docs uses FINRA margin statistics (searched 18 Dec). Who is forced to act: investors who borrowed to buy shares get margin calls when prices fall and the broker sells their shares at any price.
When customers' margin debt falls sharply over three months, forced liquidation has been running; once the debt is cleared the leveraged sellers are gone and what is left is unleveraged.
PLAIN REASON IT SHOULD WORK: forced selling is finished when leverage is flushed; the next 6 months should beat an ordinary 6 months. Worry (tested): debt falls only because prices fell, so this may be 'buy after a drawdown'; control = unconditional 6-month return and shifted placebos.
ACCOUNT: share account / index ETF held 6 months (not an IG spread bet: funding would eat it). 5bp round trip.
DATA: data_macro/finra_margin_statistics.xlsx (FINRA public file, debit balances in margin accounts, monthly 1997-01..2026-11, USD m); SPX data_daily/SPX.csv (2000-01..2026-12-03), NDX, DAX, FTSE for confirmation.
SIGNAL: D_m = debit balance at end of month m; c3_m = D_m/D_{m-3}-1. EVENT month m if c3_m <= -10% and no event in the previous 6 months.
TIMING (no look-ahead): FINRA publishes month m in the third week of m+1; so ENTRY at the close of the last trading day of month m+1; EXIT 126 trading days later. Entry after 2026-06-01 not tradable (exit beyond data).
SPLITS by entry date: TRAIN 2000-01-01..2012-12-31, TEST 2013-01-01..2026-12-03 (verdict).
CONTROLS: UNCONDITIONAL = mean net 126-day log return entering every trading day in the same split; PLACEBO = same entry dates shifted -126 and +126 trading days.
PASS MARKS: M1 MONEY: mean net per event > 0 on TRAIN and TEST (report n, hit, worst). M2 SPECIFIC: mean > unconditional on TRAIN and TEST and TEST mean > both placebos (TEST may have few events: if n<3 say not testable).
M3 CONFIRM: NDX and DAX same dates, mean > 0 and > their unconditional (pooled TRAIN+TEST). M4 reported: t per event.
VERDICT: M1+M2+M3 -> paper/demo candidate; M1 only -> IN TESTING; M1 fails -> closed for that leg.
SENSITIVITY (reported only): threshold -7% and -15%; 2-month change; hold 63 and 252 days; entering at the close of month m itself (look-ahead, labelled, only to see value of the delay)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PER = {"TRAIN 2000-12": ("2000-01-01", "2012-12-31"), "TEST 2013-26": ("2013-01-01", "2026-12-03")}
def px(m):
    x = pd.read_csv(f"data_daily/{m}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); return x["close"].astype(float).dropna()
def debt():
    x = pd.read_excel("data_macro/finra_margin_statistics.xlsx"); x.columns = ["ym", "debit", "fc1", "fc2"]
    x["ym"] = pd.PeriodIndex(x.ym.astype(str), freq="M"); return x.set_index("ym").debit.astype(float).sort_index()
def events(thr=-0.10, k=3, gap=6):
    D = debt(); c = D / D.shift(k) - 1; ev = []; last = None
    for m, v in c.items():
        if v <= thr and (last is None or (m - last).n > gap): ev.append(m); last = m
    return ev, c
def trades(asset, ev, hold=126, cost=0.0005, lag=1, shift=0):
    p = px(asset); lp = np.log(p); idx = p.index; rows = []
    for m in ev:
        mm = m + lag; ent = idx[(idx.to_period("M") == mm)]
        if len(ent) == 0: continue
        i = idx.get_loc(ent[-1]) + shift
        if i < 0 or i + hold >= len(idx): continue
        R = lp.iloc[i + hold] - lp.iloc[i]; rows.append(dict(m=str(m), t0=idx[i], R=R, net=R - cost))
    return pd.DataFrame(rows)
def uncond(asset, hold=126, cost=0.0005):
    lp = np.log(px(asset)); f = (lp.shift(-hold) - lp).dropna() - cost; return f
def summ(T, U, label, quiet=False):
    print(f"  -- {label}"); out = {}
    for pn, (a, b) in PER.items():
        S = T[(T.t0 >= a) & (T.t0 <= b)] if len(T) else T; u = U[(U.index >= a) & (U.index <= b)]; n = len(S)
        if n:
            t = S.net.mean() / (S.net.std(ddof=1) / np.sqrt(n)) if n > 2 else np.nan
            print(f"  {pn:14s} n {n:2d} net {S.net.mean()*1e4:+7.0f}bp hit {(S.net>0).mean()*100:3.0f}% worst {S.net.min()*100:+4.0f}% t {t:+.2f} | uncond {u.mean()*1e4:+6.0f}bp hit {(u>0).mean()*100:3.0f}% | excess {(S.net.mean()-u.mean())*1e4:+6.0f}bp")
            out[pn] = (n, S.net.mean(), u.mean())
        else: print(f"  {pn:14s} n  0"); out[pn] = (0, np.nan, u.mean())
    return out
if __name__ == "__main__":
    ev, c = events(); print("events:", [str(m) for m in ev]); print("latest c3:", {str(m): round(v, 3) for m, v in c.tail(4).items()})
    U = uncond("SPX"); T = trades("SPX", ev); os.makedirs("runs/research/margin388", exist_ok=True); T.to_csv("runs/research/margin388/trades.csv", index=False)
    print(T.to_string(index=False)); main = summ(T, U, "SPX main")
    for sh in (-126, 126): summ(trades("SPX", ev, shift=sh), U, f"placebo shift {sh:+d}")
    conf = {}
    for a in ("NDX", "DAX"):
        Ua = uncond(a); Ta = trades(a, ev); print(f"  [{a}] n {len(Ta)} mean {Ta.net.mean()*1e4:+.0f}bp vs uncond {Ua.mean()*1e4:+.0f}bp hit {(Ta.net>0).mean()*100:.0f}%"); conf[a] = (Ta.net.mean(), Ua.mean())
    print("== SENSITIVITY ==")
    for thr in (-0.07, -0.15): e2, _ = events(thr); summ(trades("SPX", e2), U, f"thr {thr} ({len(e2)} events)")
    e3, _ = events(-0.07, 2); summ(trades("SPX", e3), U, f"2-month -7% ({len(e3)} events)")
    for h in (63, 252): summ(trades("SPX", ev, hold=h), uncond("SPX", h), f"hold {h}")
    summ(trades("SPX", ev, lag=0), U, "LOOK-AHEAD labelled: enter at close of month m")
    n1, m1, u1 = main["TRAIN 2000-12"]; n2, m2, u2 = main["TEST 2013-26"]
    print(f"\nMARKS: M1 {m1>0 and m2>0 if n1 and n2 else 'n/a'} | M2 {(m1>u1 and m2>u2) if n1 and n2 else 'n/a'} | M3 " + ", ".join(f"{a} {v[0]>0 and v[0]>v[1]}" for a, v in conf.items()))
