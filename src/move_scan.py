"""Doc 475 - the big-move scanner (DK 26 Dec 2026). Data only: no orders, no trading calls.
Runs after the daily price refresh. Reads data_stocks/ (about 600 US and UK shares) and pulls daily bars for 30 coins from Binance's public data API.
Flags (src/move_flags.py) that fired in the last 5 trading days are listed with what followed each flag in the past (runs/scan/move_flag_record.json, from
src/research/move_scan_test.py). Output: runs/scan/moves_latest.md and a dated row per flag in runs/scan/moves_log.csv (the forward record of the scanner itself).
It is a watch list of where big moves are more likely than usual, in either direction where the record says so. Not a recommendation."""
import glob, os, json, time, urllib.request, datetime as dt, numpy as np, pandas as pd
import move_flags as MF
REC = json.load(open("runs/scan/move_flag_record.json")); NOW = dt.datetime.now(dt.timezone.utc); LOOK = 5
COINS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC", "DOT", "TRX", "TON", "SUI", "NEAR", "UNI", "AAVE", "HBAR", "XLM", "ICP", "FIL", "INJ", "ARB", "OP", "APT", "ATOM", "FET", "ONDO", "BCH", "ETC"]
def binance(sym):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1d&limit=600", headers={"User-Agent": "qlab"}), timeout=30))
    x = pd.DataFrame(r).iloc[:, :6]; x.columns = ["t", "open", "high", "low", "close", "volume"]; x.index = pd.to_datetime(x.t, unit="ms"); x = x.drop(columns="t").astype(float)
    return x[x.index < pd.Timestamp(NOW.date())]      # finished days only
def scan(D, crypto):
    FL = {k: MF.flags(d, crypto) for k, d in D.items()}; last = max(d.index[-1] for d in D.values()); rows = []
    M = pd.DataFrame({k: f.mom for k, f in FL.items()}); A = pd.DataFrame({k: f.above200 for k, f in FL.items()}).reindex(M.index).fillna(False).astype(bool); U4, D4 = MF.add_rank_flags(M, A)
    for k, d in D.items():
        if d.index[-1] < last - pd.Timedelta(days=6) or len(d) < 260: continue
        f = FL[k].iloc[-LOOK:]; c = d.close
        for fl in ("U1", "U2", "U3", "D1", "D2", "D3"):
            if f[fl].any(): rows.append((fl, k, f.index[f[fl]][-1].date(), c.iloc[-1], c.iloc[-1] / c.iloc[-21] - 1, c.iloc[-1] / c.iloc[-253] - 1 if len(c) > 253 else np.nan, c.iloc[-1] / c.rolling(200).mean().iloc[-1] - 1))
        for fl, X in (("U4", U4), ("D4", D4)):
            if k in X.columns and d.index[-1] in X.index and bool(X.loc[d.index[-1], k]): rows.append((fl, k, d.index[-1].date(), c.iloc[-1], c.iloc[-1] / c.iloc[-21] - 1, c.iloc[-1] / c.iloc[-253] - 1 if len(c) > 253 else np.nan, c.iloc[-1] / c.rolling(200).mean().iloc[-1] - 1))
    return pd.DataFrame(rows, columns=["flag", "symbol", "fired", "price", "chg_1m", "chg_12m", "vs_200d"]), last
def section(name, R, T, last, n, win, big):
    b = R["BASE"]; o = [f"## {name}: {n} scanned, prices to {last.date()}", "",
         f"Base rate over any {win}: up {big} or more {100 * b['up']:.0f}% of the time, down {big} or more {100 * b['dn']:.0f}%.", ""]
    for fl in ("U3", "U2", "U1", "U4", "D4", "D2", "D3", "D1"):
        r = R.get(fl); x = T[T.flag == fl].sort_values("chg_1m", ascending=fl[0] == "D")
        if r is None or x.empty: continue
        both = r["up"] >= 1.5 * b["up"] and r["dn"] >= 1.5 * b["dn"]
        kind = "a big move either way" if both else ("upside" if r["up"] >= 1.5 * b["up"] else ("downside" if r["dn"] >= 1.5 * b["dn"] else "no better than the base rate"))
        o += [f"### {MF.FLAGS[fl]} ({fl}): {len(x)} name{'s' if len(x) != 1 else ''}", f"After this flag in the past ({int(r['n'])} cases): up {big}+ {100 * r['up']:.0f}%, down {big}+ {100 * r['dn']:.0f}%, middle case {100 * r['med']:+.0f}%. Record points to: **{kind}**.", "",
              "| Symbol | Fired | Price | 1 month | 12 months | Against 200-day |", "|---|---|---|---|---|---|"]
        o += [f"| {q.symbol} | {q.fired} | {q.price:,.4g} | {100 * q.chg_1m:+.0f}% | {'' if pd.isna(q.chg_12m) else f'{100 * q.chg_12m:+.0f}%'} | {100 * q.vs_200d:+.0f}% |" for q in x.head(25).itertuples()]
        if kind.startswith("no better"): o = o[:-min(len(x), 25)] + o[-min(len(x), 25):][:5]   # flags with no record behind them: first five names only
        if len(x) > 25: o.append(f"| ... {len(x) - 25} more in moves_log.csv | | | | | |")
        o.append("")
    return o
if __name__ == "__main__":
    out = [f"# Big-move scanner, {NOW.strftime('%Y-%m-%d %H:%M')} UTC", "", "Where a large move is more likely than usual, from price and volume alone. Each flag carries its own past record; several point to a big move in either direction rather than one way. Shares: today's list only, so past rates are flattered. Data only. Not a recommendation.", ""]
    S = {}
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower); d = d[d.close > 0]
        if len(d) >= 300: S[os.path.basename(f)[:-7]] = d[["open", "high", "low", "close", "volume"]]
    T, last = scan(S, False); T["cls"] = "share"; out += section("Shares", REC["stocks"], T, last, len(S), "three months", "20%"); logs = [T]
    try:
        K = {}
        for c in COINS:
            try: K[c] = binance(c); time.sleep(0.2)
            except Exception as e: print("coin failed", c, e)
        Tc, lastc = scan(K, True); Tc["cls"] = "crypto"; out += section("Crypto", REC["crypto"], Tc, lastc, len(K), "30 days", "30%"); out.append("_Crypto record is thin (10 coins, 2020-26): treat the crypto odds as rough._"); logs.append(Tc)
    except Exception as e: out.append(f"## Crypto: not available this run ({e})")
    open("runs/scan/moves_latest.md", "w").write("\n".join(out) + "\n")
    Lg = pd.concat(logs); Lg.insert(0, "run", NOW.strftime("%Y-%m-%d")); p = "runs/scan/moves_log.csv"; Lg.to_csv(p, mode="a", header=not os.path.exists(p), index=False); print("\n".join(out[:60]))
