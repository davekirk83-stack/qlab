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
    # doc 477 (checker 477): against equally volatile shares only two flags add anything, and plain volatility does most of the work. The page now says exactly that.
    out = [f"# Big-move scanner, {NOW.strftime('%Y-%m-%d %H:%M')} UTC", "", "Where a large move over the next three months is more likely than usual. It does not say which way unless a line below says so. Odds are from 2006-26 on today's share list (companies that failed are missing, so falls are understated). Data only. Not a recommendation.", ""]
    S = {}
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower); d = d[d.close > 0]
        if len(d) >= 300: S[os.path.basename(f)[:-7]] = d[["open", "high", "low", "close", "volume"]]
    T, last = scan(S, False); T["cls"] = "share"
    BAD = {"BGEO.L", "PCT.L", "PSH.L"}   # price files with pence-pounds flips (checker 477)
    vol = pd.Series({k: d.close.pct_change().iloc[-60:].std() * np.sqrt(252) for k, d in S.items() if d.index[-1] >= last - pd.Timedelta(days=6) and k not in BAD}).dropna(); cut = vol.quantile(0.9); W = vol[vol >= cut].sort_values(ascending=False)
    out += [f"## Shares: {len(S)} scanned, prices to {last.date()}", "", "The average share rises 20% or more in three months about 11% of the time and falls 20% or more about 5%.", "",
            f"### The most volatile tenth ({len(W)} shares)", "In the past: rose 20%+ about 26% of the time, fell 20%+ about 12%. A big move is likely; direction unknown.", "", "| Symbol | Price | 60-day volatility (a year) | 1 month | 12 months |", "|---|---|---|---|---|"]
    for k in W.index[:25]:
        c = S[k].close; out.append(f"| {k} | {c.iloc[-1]:,.4g} | {100 * W[k]:.0f}% | {100 * (c.iloc[-1] / c.iloc[-21] - 1):+.0f}% | {100 * (c.iloc[-1] / c.iloc[-253] - 1):+.0f}% |" if len(c) > 253 else f"| {k} | {c.iloc[-1]:,.4g} | {100 * W[k]:.0f}% | | |")
    out.append("")
    for fl, title, line in (("D2", "Breakdown to a 12-month low on heavy volume", "More often a rebound than a further fall: 21% rose 20%+ (15.5% for equally volatile shares); 8% fell 20%+ (10%). US shares rebound more often than UK ones."),
                            ("D4", "Laggard (weakest tenth over 12 months, below its 200-day average)", "About a quarter more likely to fall 20%+ than equally volatile shares: 10% against 8% on this list, probably 13-15% in truth once failed companies are counted. 18% rose 20%+.")):
        x = T[T.flag == fl].sort_values("chg_1m"); out += [f"### {title}: {len(x)} share{'s' if len(x) != 1 else ''}", line, "", "| Symbol | Fired | Price | 1 month | 12 months | Against 200-day |", "|---|---|---|---|---|---|"]
        out += [f"| {q.symbol} | {q.fired} | {q.price:,.4g} | {100 * q.chg_1m:+.0f}% | {'' if pd.isna(q.chg_12m) else f'{100 * q.chg_12m:+.0f}%'} | {100 * q.vs_200d:+.0f}% |" for q in x.head(30).itertuples()] + [""]
    out += ["_Tested and dropped (no better than equally volatile shares): thrust off the low, base breakout, 200-day crosses up or down, failed breakout, momentum leaders._", ""]
    logs = [T[T.flag.isin(["D2", "D4"])], pd.DataFrame({"flag": "VOL10", "symbol": W.index, "fired": last.date(), "price": [S[k].close.iloc[-1] for k in W.index], "chg_1m": np.nan, "chg_12m": np.nan, "vs_200d": np.nan, "cls": "share"})]
    try:
        K = {}
        for c in COINS:
            try: K[c] = binance(c); time.sleep(0.2)
            except Exception as e: print("coin failed", c, e)
        lastc = max(d.index[-1] for d in K.values()); cv = pd.Series({k: d.close.pct_change().iloc[-30:].std() * np.sqrt(365) for k, d in K.items()}).sort_values(ascending=False)
        out += [f"## Crypto: {len(K)} coins, prices to {lastc.date()}", "", "No chart flag has a usable record on crypto (30 coins back to listing, both halves tested). Shown for information: the most volatile coins and where each stands against its 200-day average.", "", "| Coin | Price | 30-day volatility (a year) | 30 days | Against 200-day |", "|---|---|---|---|---|"]
        for k in cv.index[:10]:
            c = K[k].close; out.append(f"| {k} | {c.iloc[-1]:,.4g} | {100 * cv[k]:.0f}% | {100 * (c.iloc[-1] / c.iloc[-31] - 1):+.0f}% | {100 * (c.iloc[-1] / c.rolling(200).mean().iloc[-1] - 1):+.0f}% |")
    except Exception as e: out.append(f"## Crypto: not available this run ({e})")
    open("runs/scan/moves_latest.md", "w").write("\n".join(out) + "\n")
    Lg = pd.concat(logs); Lg.insert(0, "run", NOW.strftime("%Y-%m-%d")); p = "runs/scan/moves_log.csv"; Lg.to_csv(p, mode="a", header=not os.path.exists(p), index=False); print("\n".join(out[:40]))
