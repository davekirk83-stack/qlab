"""Doc 475 - what happened after each big-move flag (src/move_flags.py).  FIXED BEFORE THE RUN.
STOCKS: data_stocks/*.csv.gz (about 600 US and UK shares, daily from 2005; today's list, so companies that died are missing - both the flags and the
base rate are flattered alike). Forward window 63 trading days from the next close. MAJOR UP = +20% or more, MAJOR DOWN = -20% or less at the end of it;
also the worst and best point inside it (touched -20% / +20%).
CRYPTO: daily bars built from data_binance/*USDT_5m (10 coins, 2020-Nov 2026). Forward window 30 days, MAJOR = 30%.
One event per symbol per flag per 21 days (10 for crypto). U4/D4 fire all the time, so they are sampled on the first trading day of each month.
BASE = every symbol-day with 252 days of history. Periods: stocks 2006-2015 and 2016-2026; crypto 2021-2023 and 2024-2026.
INFORMATIVE = the flag's rate of the major move on its own side is at least 1.5x the base rate in BOTH periods, with at least 100 events in each (30 for crypto).
Shown, not judged: median forward return and the rate of the opposite major move (a flag that raises both is a 'big move either way' flag)."""
import glob, os, sys, json, numpy as np, pandas as pd
sys.path.insert(0, "src"); import move_flags as MF
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def study(D, crypto, H, BIG, gap, splits, minn, label):
    C = pd.DataFrame({k: d.close for k, d in D.items()}); Hh = pd.DataFrame({k: d.high for k, d in D.items()}); Ll = pd.DataFrame({k: d.low for k, d in D.items()})
    fwd = C.shift(-H) / C - 1; mx = Hh[::-1].rolling(H, min_periods=1).max()[::-1].shift(-1) / C - 1; mn = Ll[::-1].rolling(H, min_periods=1).min()[::-1].shift(-1) / C - 1   # min_periods: a holiday gap in one market no longer blanks the window (plumbing fix)
    FL = {k: MF.flags(d, crypto) for k, d in D.items()}; M = pd.DataFrame({k: f.mom for k, f in FL.items()}); A = pd.DataFrame({k: f.above200 for k, f in FL.items()}).reindex(C.index).fillna(False).astype(bool)
    U4, D4 = MF.add_rank_flags(M.reindex(C.index), A); first = pd.Series(C.index, index=C.index).groupby(C.index.to_period("M")).transform("min") == C.index
    E = {f: pd.DataFrame({k: FL[k][f] for k in D}).reindex(C.index).fillna(False).astype(bool) for f in ("U1", "U2", "U3", "D1", "D2", "D3")}; E["U4"] = U4 & first.values[:, None]; E["D4"] = D4 & first.values[:, None]
    hist = C.notna().cumsum() >= 252; rows = []
    def rates(mask):
        mv = mask.values & fwd.notna().values; x = pd.Series(fwd.values[mv]); a = pd.Series(mx.values[mv]); b = pd.Series(mn.values[mv])   # plumbing fix after the first run (stack kept the empty cells, so every rate was diluted); no rule changed
        return dict(n=len(x), up=(x >= BIG).mean(), dn=(x <= -BIG).mean(), med=x.median(), tup=(a >= BIG).mean(), tdn=(b <= -BIG).mean())
    P(f"\n===== {label}: {C.shape[1]} symbols, {C.index[0].date()} to {C.index[-1].date()}; window {H} days, major = {int(BIG * 100)}% =====")
    P("flag                      period      events  major up  major down  median   touched +big  touched -big   x base (own side)")
    res = {}
    for f in ["BASE", "U1", "U2", "U3", "U4", "D1", "D2", "D3", "D4"]:
        if f == "BASE": mask_all = hist & fwd.notna()
        else:
            e = E[f] & hist & fwd.notna(); keep = e.copy()
            for k in e.columns:      # one event per symbol per `gap` days
                idx = np.where(e[k].values)[0]; last = -10**9; kk = np.zeros(len(e), bool)
                for i in idx:
                    if i - last >= gap: kk[i] = True; last = i
                keep[k] = kk
            mask_all = keep
        ok = []
        for nm, a, z in splits + [("all", splits[0][1], splits[-1][2])]:
            m = mask_all & ((C.index >= a) & (C.index < z))[:, None]; r = rates(m); res[(f, nm)] = r
            if f == "BASE": x = ""
            else:
                side = "up" if f[0] == "U" else "dn"; b = res[("BASE", nm)][side]; mult = r[side] / b if b else np.nan; x = f"{mult:.1f}x"
                if nm != "all": ok.append(mult >= 1.5 and r["n"] >= minn)
            P(f"{f:4s} {MF.FLAGS.get(f, 'every symbol-day'):20s} {nm:10s} {r['n']:7d}   {100 * r['up']:5.1f}%     {100 * r['dn']:5.1f}%   {100 * r['med']:+5.1f}%      {100 * r['tup']:5.1f}%        {100 * r['tdn']:5.1f}%     {x}")
        if f != "BASE": P(f"     -> {'INFORMATIVE' if all(ok) else 'not informative on its own side'}"); rows.append((f, all(ok)))
    return {f: {"informative": bool(o), **{k: (float(v) if not isinstance(v, int) else v) for k, v in res[(f, "all")].items()}} for f, o in rows} | {"BASE": {k: float(v) for k, v in res[("BASE", "all")].items()}}
if __name__ == "__main__":
    S = {}
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower); d = d[d.close > 0]
        if len(d) >= 600: S[os.path.basename(f)[:-7]] = d[["open", "high", "low", "close", "volume"]]
    R = {"stocks": study(S, False, 63, 0.20, 21, [("2006-2015", "2006-01-01", "2016-01-01"), ("2016-2026", "2016-01-01", "2027-01-01")], 100, "STOCKS")}
    K = {}   # doc 477: 30 coins, daily bars back to each listing (src/get_binance_daily.py) instead of the 10 coins of the first run; halves fixed before the rerun: 2018-2022 and 2023-2026
    for f in sorted(glob.glob("data_binance/daily/*USDT_1d.csv.gz")):
        d = pd.read_csv(f, index_col=0, parse_dates=True)
        if len(d) >= 600: K[os.path.basename(f).split("USDT")[0]] = d[["open", "high", "low", "close", "volume"]]
    R["crypto"] = study(K, True, 30, 0.30, 10, [("2018-2022", "2018-01-01", "2023-01-01"), ("2023-2026", "2023-01-01", "2027-01-01")], 30, "CRYPTO")
    json.dump(R, open("runs/scan/move_flag_record.json", "w"), indent=1); open("runs/research/move_scan_test.txt", "w").write("\n".join(out) + "\n")
