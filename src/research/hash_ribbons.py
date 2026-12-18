"""Doc 388A — MINER CAPITULATION / HASH RIBBONS -> BTC (new idea, 18 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: nothing in our docs uses mining data (searched project docs 18 Dec: 'hash rate' only in daily-voices news text). Who is forced to act: miners have fixed electricity bills and must sell the coins they
earn to pay them. When price falls below the cost of the weakest machines they switch off (hash rate falls = capitulation) and, while switched off, the weakest miners are dumping their inventory. When the
hash rate recovers (the 30-day average climbs back above the 60-day average) the forced selling is over: the weak have gone, the survivors are profitable. Published method (Capriole 'Hash Ribbons', 2019); direction fixed.
PLAIN REASON IT SHOULD WORK: capitulation ends when the last forced seller has sold; supply pressure lifts just as the miners that remain earn more per coin. Worry (tested, not assumed away): it may just be 'buy BTC
after a drawdown', which BTC rewards in any bull market, so the control is the unconditional 90-day return and shifted-date placebos.
ACCOUNT: SPOT BTC long-only held 90 days (share-account style; Revolut X 20bp round trip, no financing). Not an IG spread bet.
DATA: data_macro/btc_hashrate_mempool.csv (mempool.space /api/v1/mining/hashrate/all, free, daily avgHashrate, 2012-); BTC daily close data_daily/BTC.csv (2014-09-17 .. 2026-11-06). Hash rate for day d is published
after day d ends (value dated d covers 00:00-24:00 UTC d); the BTC bar dated d closes at 00:00 UTC d+1.
SIGNAL: H30_d, H60_d = 30- and 60-day simple means of daily hash rate ending on d. Capitulation state C_d = H30_d < H60_d. EVENT on day d = C_{d-1} true and C_d false (the 30-day mean crosses back above the 60-day mean).
TIMING (no look-ahead): event known at the end of day d; ENTRY at the close of the BTC bar dated d+1 (one extra day of delay); EXIT at the close of the bar 90 calendar days later. An event during an open trade is ignored.
 Cost 20bp per trade. Needs 60 days of hash rate; BTC prices start 2014-09-17 so the first possible event is Dec 2014.
SPLITS: TRAIN 2014-12-01..2019-12-31 (shown), TEST 2020-01-01..2026-11-06 (verdict; trades must EXIT by 2026-11-06), TEST A 2020-22, TEST B 2023-26.
CONTROLS: (1) UNCONDITIONAL: mean net 90-day return entering at EVERY day's close in the same period (cost 20bp). (2) PLACEBO: same events shifted -45 and +45 days, same 90-day hold. (3) STATE: forward 90-day return from days in capitulation (C true).
PASS MARKS: M1 MONEY: mean net per trade > 0 on TRAIN, TEST, TEST A and TEST B; report worst trade and the worst equity-curve drawdown of the sequence. M2 SPECIFIC: mean net per trade > unconditional mean on TRAIN and TEST, and TEST mean
 > both placebo means. M3 CONFIRM: the signal also positive on ETH (ETH close data_daily/ETH.csv, BTC hash rate as the signal, TEST mean net > 0 and > ETH unconditional). M4 PROOF (reported): per-trade t on TEST and the
 excess over unconditional with a block bootstrap of 90-day blocks (reported only).
VERDICT: M1+M2+M3 -> paper/demo candidate; M1 (+M2) -> IN TESTING with paper tracking; M1 fails -> closed for this leg.
SENSITIVITY (reported only, never selected): hold 30 / 60 / 180 days; add price confirmation (10-day mean of BTC > 20-day mean at entry); MA pair 20/50 and 30/90; entering without the extra day.
Trade list for the event check: runs/research/hash388/trades.csv."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PER = {"TRAIN 2014-19": ("2014-12-01", "2019-12-31"), "TEST 2020-26": ("2020-01-01", "2026-11-06"), "TEST A 2020-22": ("2020-01-01", "2022-12-31"), "TEST B 2023-26": ("2023-01-01", "2026-11-06")}
END = pd.Timestamp("2026-11-06")
def px(m):
    x = pd.read_csv(f"data_daily/{m}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); return x["close"].astype(float).dropna()
def hashrate():
    h = pd.read_csv("data_macro/btc_hashrate_mempool.csv", parse_dates=["date"]).set_index("date").avgHashrate.astype(float)
    return h[~h.index.duplicated()].asfreq("D").interpolate()
def events(fast=30, slow=60):
    h = hashrate(); C = h.rolling(fast).mean() < h.rolling(slow).mean(); C = C.where(h.rolling(slow).mean().notna())
    ev = (C.shift(1) == True) & (C == False)
    return ev[ev].index, C
def run_trades(asset, ev_dates, hold=90, cost=0.002, delay=1, price_conf=False, shift=0):
    p = px(asset); idx = p.index; rows = []; busy_until = None
    for d in ev_dates:
        d2 = d + pd.Timedelta(days=shift)
        t0 = d2 + pd.Timedelta(days=delay); t1 = t0 + pd.Timedelta(days=hold)
        if t0 not in idx or t1 not in idx or t1 > END: continue
        if busy_until is not None and t0 <= busy_until: continue
        if price_conf:
            b = px("BTC"); m10 = b.rolling(10).mean(); m20 = b.rolling(20).mean()
            if not (m10.get(t0 - pd.Timedelta(days=1), np.nan) > m20.get(t0 - pd.Timedelta(days=1), np.nan)): continue
        R = np.log(p[t1]) - np.log(p[t0]); rows.append(dict(asset=asset, t0=t0, t1=t1, R=R, net=R - cost)); busy_until = t1
    return pd.DataFrame(rows)
def uncond(asset, hold=90, cost=0.002):
    p = px(asset); r = (np.log(p).shift(-hold, freq="D").reindex(p.index) - np.log(p)) if False else None
    lp = np.log(p); fwd = pd.Series({d: lp.get(d + pd.Timedelta(days=hold), np.nan) - lp[d] for d in p.index}); fwd = fwd.dropna(); fwd = fwd[(fwd.index + pd.Timedelta(days=hold)) <= END]
    return fwd - cost
def summarise(T, U, label):
    print(f"  -- {label}")
    res = {}
    for pn, (a, b) in PER.items():
        S = T[(T.t0 >= a) & (T.t0 <= b)] if len(T) else T
        u = U[(U.index >= a) & (U.index <= b)]
        n = len(S)
        if n:
            eq = (1 + S.net).cumprod(); dd = ((eq / eq.cummax()) - 1).min() * 100; t = S.net.mean() / (S.net.std(ddof=1) / np.sqrt(n)) if n > 2 else np.nan
            print(f"  {pn:15s} n {n:3d} | net {S.net.mean()*1e4:+8.0f}bp/trade (log) sum {S.net.sum()*100:+6.0f}% hit {(S.net>0).mean()*100:3.0f}% worst {S.net.min()*100:+5.0f}% seqDD {dd:+4.0f}% t {t:+.2f} | unconditional {u.mean()*1e4:+7.0f}bp, hit {(u>0).mean()*100:3.0f}% | excess {(S.net.mean()-u.mean())*1e4:+7.0f}bp")
            res[pn] = dict(n=n, net=S.net.mean(), u=u.mean(), t=t, worst=S.net.min(), dd=dd)
        else:
            print(f"  {pn:15s} n   0"); res[pn] = dict(n=0, net=np.nan, u=u.mean(), t=np.nan, worst=np.nan, dd=np.nan)
    return res
if __name__ == "__main__":
    os.makedirs("runs/research/hash388", exist_ok=True)
    ev, C = events(30, 60)
    print(f"events (30/60 cross up): {len(ev)}; first {ev[0].date()} last {ev[-1].date()}")
    print("last 8 events:", [str(d.date()) for d in ev[-8:]])
    print(f"Capitulation state today ({C.index[-1].date()}): {bool(C.iloc[-1])}; days in state last 120: {int(C.iloc[-120:].sum())}")
    UB = uncond("BTC")
    print("== MAIN: BTC long 90 days after hash-ribbon recovery, entry d+1 close ==")
    T = run_trades("BTC", ev); T.to_csv("runs/research/hash388/trades.csv", index=False)
    print(T.to_string(index=False))
    main = summarise(T, UB, "BTC main")
    print("== PLACEBO (events shifted -45 / +45 days) ==")
    for sh in (-45, 45):
        summarise(run_trades("BTC", ev, shift=sh), UB, f"placebo shift {sh:+d}")
    print("== STATE: forward 90d return from capitulation days (C true) vs not ==")
    for pn, (a, b) in PER.items():
        m = (UB.index >= a) & (UB.index <= b); st = C.reindex(UB.index).fillna(False).astype(bool)
        print(f"  {pn:15s} C-true days {int((st&m).sum()):5d} mean fwd90 {UB[st&m].mean()*1e4:+7.0f}bp | C-false {int((~st&m).sum()):5d} mean {UB[~st&m].mean()*1e4:+7.0f}bp")
    print("== M3 CONFIRM: ETH on the same BTC hash-ribbon events ==")
    UE = uncond("ETH"); TE = run_trades("ETH", ev); eth = summarise(TE, UE, "ETH")
    print("== SENSITIVITY (reported only) ==")
    for hold in (30, 60, 180): summarise(run_trades("BTC", ev, hold=hold), uncond("BTC", hold), f"hold {hold}")
    summarise(run_trades("BTC", ev, price_conf=True), UB, "with price confirmation (10d>20d mean)")
    for f, s in ((20, 50), (30, 90)):
        e2, _ = events(f, s); summarise(run_trades("BTC", e2), UB, f"MA pair {f}/{s} ({len(e2)} events)")
    summarise(run_trades("BTC", ev, delay=0), UB, "no extra day (entry at close of event day)")
    # marks
    tr, te, ta, tb = main["TRAIN 2014-19"], main["TEST 2020-26"], main["TEST A 2020-22"], main["TEST B 2023-26"]
    M1 = all((x["n"] > 0 and x["net"] > 0) for x in (tr, te, ta, tb))
    M2 = (tr["net"] > tr["u"]) and (te["net"] > te["u"])
    print(f"\nMARKS: M1 money {M1} | M2 beats unconditional {M2} (placebo comparison: see above) | M3 ETH test net {eth['TEST 2020-26']['net']*1e4:+.0f}bp vs uncond {eth['TEST 2020-26']['u']*1e4:+.0f}bp")
