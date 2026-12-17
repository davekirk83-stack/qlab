"""Doc 382B — STABLECOIN SUPPLY SURGE -> BTC (new idea, 17 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: new data in our docs (searched src/docs 17 Dec: 'stablecoin' only in an ingest stub). Who is forced to act: a stablecoin (USDT, USDC) is only created when someone sends real dollars
to the issuer, and almost all of it is created to be spent on crypto: new supply is cash that has just arrived at the exchanges and has not yet bought anything. Burns are the reverse (cash leaving).
Plain reason it should work: a burst of new supply is buying power queued up behind price, so BTC should drift up over the following days; a contraction is cash leaving. Direction fixed from the mechanism.
The worry (tested, not assumed away): people mint stablecoins BECAUSE price is already rising, so supply growth may only be lagged price momentum; the control below is exactly that.
ACCOUNT: spot BTC long-only (Revolut X style; 20bp round trip, no financing) is the primary; the short side is descriptive (IG spread bet 3bp + 3bp a night, assumed).
DATA: data_macro/stablecoin_supply_llama.csv (DefiLlama stablecoins, total USD-pegged circulating USD, daily from 2017-11-29, free API); BTC and ETH closes from data_daily (to 2026-11-06). DefiLlama value dated d = supply at 00:00 UTC of day d.
SIGNAL: g_d = S_d / S_{d-28} - 1; z_d = (g_d - mean(g over the 365 days BEFORE d)) / std(same 365 days). Needs 393 days of history, so signals start about Jan 2019.
TIMING (no look-ahead): a BTC daily bar dated d closes at 00:00 UTC of d+1, which is after S_d is published; to be conservative the position uses z_{d-1} at the close of bar d. LONG state on day d if z_{d-1} >= +1.0.
 Trade = from the close of the first bar d whose state is ON (entry) to the close of the first later bar whose state is OFF (exit). Cost 20bp per trade. Exposure = share of days in a trade.
 SHORT state if z_{d-1} <= -1.0 (descriptive leg). 
BASELINE: all-days mean daily log return of the asset over the same period; EXCESS per day in the state = mean daily return on LONG-state days minus the all-days mean. Pooled trade net after cost is the money measure.
CONTROL (price momentum): state ON when BTC's own 28-day return z-score (same construction, 365-day window) >= +1.0. Question: does the stablecoin state add anything the price-momentum state does not?
SPLITS: TRAIN 2019-01-01..2022-12-31 (shown), TEST 2023-01-01..2026-11-06 (verdict), TEST A 2023-24, TEST B 2025-26-11-06.
PASS MARKS (LONG leg): M1 MONEY: total net per trade > 0 on TEST and both TEST halves (and report the worst drawdown of the trade sequence). M2 SPECIFIC: excess per day > 0 on TRAIN, TEST, both halves AND TEST excess greater than the momentum control's TEST excess.
 M3 CONFIRM: ETH on the same signal, TEST excess per day > 0 and net per trade > 0. M4 PROOF (reported): t of the daily excess on TEST, using 28-day blocks.
 Verdict: M1+M2+M3 -> paper/demo candidate; M1 or M1+M2 -> IN TESTING; M1 fails -> closed for that leg.
SENSITIVITY (reported, TEST, never selected): threshold 0.5 and 1.5 sd; growth window 14 and 56 days; 1 extra day of delay; USDT-only is not tested (needs another series).
Trade list for the event check: runs/research/stable382/trades_long.csv."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PER = {"TRAIN 2019-22": ("2019-01-01","2022-12-31"), "TEST 2023-26": ("2023-01-01","2026-11-06"), "TEST A 2023-24": ("2023-01-01","2024-12-31"), "TEST B 2025-26": ("2025-01-01","2026-11-06")}
def px(m):
    x = pd.read_csv(f"data_daily/{m}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); return x["close"].astype(float).dropna()
def zscore(s, W=365):
    mu = s.rolling(W).mean().shift(1); sd = s.rolling(W).std().shift(1); return (s - mu) / sd
def stable_z(win=28, W=365):
    S = pd.read_csv("data_macro/stablecoin_supply_llama.csv", parse_dates=["date"]).set_index("date").usd_supply; S = S[~S.index.duplicated()].asfreq("D").ffill()
    return zscore(S / S.shift(win) - 1, W)
def trades(asset, state_z, thr, side=+1, cost=0.002, nightly=0.0, delay=1):
    p = px(asset); lr = np.log(p).diff(); z = state_z.reindex(p.index).shift(delay); on = (z >= thr) if side > 0 else (z <= -thr)
    rows = []; i = 0; idx = p.index; n = len(idx)
    while i < n:
        if on.iloc[i] and not np.isnan(z.iloc[i]):
            j = i + 1
            while j < n and on.iloc[j]: j += 1
            if j >= n: break
            R = side * (np.log(p.iloc[j]) - np.log(p.iloc[i])); days = (idx[j] - idx[i]).days
            rows.append(dict(asset=asset, t0=idx[i], t1=idx[j], side=side, R=R, net=R - cost - nightly * days, days=days)); i = j
        else: i += 1
    return pd.DataFrame(rows), on, lr
def evaluate(asset, state_z, thr, side=+1, label="", **kw):
    T, on, lr = trades(asset, state_z, thr, side, **kw); out = {}
    for pn, (a, b) in PER.items():
        m = (lr.index >= a) & (lr.index <= b); S = T[(T.t0 >= a) & (T.t0 <= b)]
        d_on = lr[m & on.values]; base = lr[m].mean()
        ex_days = (d_on.mean() - base) * side if len(d_on) else np.nan
        # 28-day block t of daily excess
        e = (lr[m] - base) * side * on[m].astype(float); blocks = e.groupby(np.arange(m.sum()) // 28).sum(); t = blocks.mean() / (blocks.std(ddof=1) / np.sqrt(len(blocks))) if len(blocks) > 2 else np.nan
        eq = (1 + S.net).cumprod() if len(S) else pd.Series(dtype=float); dd = ((eq / eq.cummax()) - 1).min() if len(S) else np.nan
        out[pn] = dict(n=len(S), net=S.net.mean() * 1e4 if len(S) else np.nan, tot=S.net.sum() * 100 if len(S) else np.nan, hit=(S.net > 0).mean() * 100 if len(S) else np.nan, expo=on[m].mean() * 100, ex_day=ex_days * 1e4, t=t, dd=dd * 100, avgdays=S.days.mean() if len(S) else np.nan)
    print(f"  -- {label}")
    for pn, o in out.items(): print(f"  {pn:15s} n {o['n']:3d} | net {o['net']:+8.1f}bp/trade sum {o['tot']:+7.1f}% hit {o['hit']:3.0f}% avg {o['avgdays']:4.1f}d | exposure {o['expo']:3.0f}% | excess/day {o['ex_day']:+6.1f}bp t(28d blocks) {o['t']:+.2f} | worst DD {o['dd']:+.0f}%")
    return out, T
if __name__ == "__main__":
    os.makedirs("runs/research/stable382", exist_ok=True)
    z = stable_z()
    print("== MAIN: BTC long on stablecoin supply surge (z>=+1, 28d growth) ==")
    o_btc, T = evaluate("BTC", z, 1.0, +1, "BTC LONG stablecoin"); T.to_csv("runs/research/stable382/trades_long.csv", index=False)
    pz = zscore(np.log(px("BTC")).diff(28).asfreq("D").ffill())
    print("== CONTROL: BTC long on its own 28-day momentum z>=+1 =="); o_mom, _ = evaluate("BTC", pz, 1.0, +1, "BTC LONG own momentum")
    print("== CONFIRM: ETH on the same stablecoin signal =="); o_eth, _ = evaluate("ETH", z, 1.0, +1, "ETH LONG stablecoin")
    print("== SHORT leg (descriptive, 3bp + 3bp/night): BTC short on contraction z<=-1 =="); evaluate("BTC", z, 1.0, -1, "BTC SHORT stablecoin", cost=0.0003, nightly=0.0003)
    print("== PASS MARKS (LONG) ==")
    t = o_btc; M1 = all(t[p]["net"] > 0 for p in ["TEST 2023-26", "TEST A 2023-24", "TEST B 2025-26"])
    M2 = all(t[p]["ex_day"] > 0 for p in t) and t["TEST 2023-26"]["ex_day"] > o_mom["TEST 2023-26"]["ex_day"]
    M3 = o_eth["TEST 2023-26"]["ex_day"] > 0 and o_eth["TEST 2023-26"]["net"] > 0
    print(f"  M1 {M1} | M2 {M2} | M3 {M3} | M4 t {t['TEST 2023-26']['t']:+.2f}")
    print("== SENSITIVITY (TEST only) ==")
    for nm, thr, win, dl in [("thr 0.5", 0.5, 28, 1), ("thr 1.5", 1.5, 28, 1), ("win 14d", 1.0, 14, 1), ("win 56d", 1.0, 56, 1), ("extra delay +1d", 1.0, 28, 2)]:
        zz = stable_z(win); T2, on, lr = trades("BTC", zz, thr, +1, delay=dl); S = T2[(T2.t0 >= "2023-01-01") & (T2.t0 <= "2026-11-06")]
        m = (lr.index >= "2023-01-01") & (lr.index <= "2026-11-06"); ex = (lr[m & on.values].mean() - lr[m].mean()) * 1e4
        print(f"  {nm:16s} n {len(S):3d} net {S.net.mean()*1e4:+8.1f}bp/trade sum {S.net.sum()*100:+6.1f}% excess/day {ex:+6.1f}bp exposure {on[m].mean()*100:3.0f}%")
