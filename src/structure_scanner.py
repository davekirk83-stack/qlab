"""Structure scanner v1 (docs 504, 505). DATA AND A PAGE ONLY - no orders anywhere.
DK 29 Dec 2026: "This is why ranges, liquidation levels etc are important" / "And having a good structure scanner" / "most good traders ... buy and sell at
the extremes of the range" / "Remember to include significant historical price levels and EMA type trend lines too."
For each market, on 4-hour bars with daily and weekly context:
  STATE      ranging / trending up / trending down / mixed, from confirmed swings (5 bars each side).
  RANGE      an ESTABLISHED range as practitioners define it (doc 505): two or more swing highs in a top zone and two or more swing lows in a bottom zone,
             touched alternately (at least one full rotation), closes contained, little net drift. Tried on windows of 5 to 40 days, longest first.
             A lone spike beyond a cluster of highs/lows is treated as a deviation, not as the edge. The range lives until three 4-hour closes in a row
             beyond an edge by more than a tenth of its height, or one close beyond by more than a third (accepted = broken).
  WHERE      position in the range 0-100%. Bottom / top fifth = at an extreme. Middle three fifths = no-trade zone. Beyond an edge = deviation in progress.
             Reclaim = traded beyond an edge in the last 6 bars and has closed back inside.
  VALUE      midpoint and the most-traded price (volume by price) inside the range.
  TREND LINES  daily EMA 20 / 50 / 100 / 200, weekly EMA 21 / 50, 200-week and 300-week average: side, slope, distance.
  HISTORICAL LEVELS  all-time high, prior-year high and low, this year's open, prior month and prior week high and low, weekly swing highs and lows of the
             last three years, big round numbers, and levels DK has asked to keep (config/structure_levels.json). Nearest five above and below.
  LIQUIDITY  BTC: liquidation clusters from the daily snapshot (runs/liq_levels). Others: the range edges and equal highs / lows are where stops rest.
Usage: python src/structure_scanner.py            -> runs/structure/latest.md (live data: Binance public; Yahoo for futures, Dukascopy files as fallback)
       python src/structure_scanner.py history BTC -> prints every range found since 2020 so it can be checked against the chart."""
import os, sys, json, time, glob, urllib.request, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = os.environ.get("QLAB_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARKETS = {"BTC": ("binance", "BTCUSDT"), "ETH": ("binance", "ETHUSDT"), "US Tech 100": ("fut", "NQ=F", "USATECHIDXUSD"), "US 500": ("fut", "ES=F", "USA500IDXUSD"),
           "Gold": ("fut", "GC=F", "XAUUSD"), "US crude": ("fut", "CL=F", "LIGHTCMDUSD")}
WINS = (240, 180, 120, 90, 60, 45, 30); PIV = 5
MIN_SW, MAX_SLOPE, MIN_AGE, MAX_OUT, MIN_W, MAX_W = 3, 0.30, 48, 0.03, 2.5, 14.0     # v2 (doc 507a): top-bottom-top-bottom (two rotations), 8+ days, flatter, tighter. v1 was 2, 0.45, 36, 0.05, 2.5, 16: it called 55-69% of all time a range; v2 30-46%

def binance(sym, interval, start="2019-06-01"):
    rows = []; s = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    while True:
        u = f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval={interval}&limit=1000&startTime={s}"; r = None
        for a in range(4):
            try: r = json.load(urllib.request.urlopen(u, timeout=30)); break
            except Exception: time.sleep(2 + a)
        if r is None: raise RuntimeError("binance " + sym)
        rows += r
        if len(r) < 1000: break
        s = r[-1][0] + 1
    d = pd.DataFrame(rows).iloc[:, :7].astype(float); d.columns = ["t", "open", "high", "low", "close", "vol", "ct"]; d = d[d.ct < time.time() * 1000]
    d.index = pd.to_datetime(d.t, unit="ms", utc=True); return d[["open", "high", "low", "close", "vol"]]
AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}
def dukas(code):
    fs = sorted(glob.glob(f"{ROOT}/data_dukas/{code}*1m.csv.gz"))
    if not fs: return None
    d = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); d = d[~d.index.duplicated()].sort_index(); d = d[(d.index >= "2019-06-01") & (d.index.dayofweek < 5)]; d.index = d.index.tz_localize("UTC")
    return d.resample("4h").agg(AGG).dropna(), d.resample("1D").agg(AGG).dropna()
def yahoo(tk):
    import yfinance as yf
    h = yf.download(tk, period="700d", interval="1h", progress=False, auto_adjust=False); dd = yf.download(tk, period="max", interval="1d", progress=False, auto_adjust=False)
    def fix(x):
        if isinstance(x.columns, pd.MultiIndex): x.columns = x.columns.get_level_values(0)
        x = x.rename(columns=str.lower).rename(columns={"volume": "vol"})[["open", "high", "low", "close", "vol"]].dropna(); x.index = pd.to_datetime(x.index, utc=True); return x
    h, dd = fix(h), fix(dd)
    if len(h) < 500 or len(dd) < 300: raise RuntimeError("yahoo short")
    return h.resample("4h").agg(AGG).dropna(), dd
def load(name):
    m = MARKETS[name]
    if m[0] == "binance": return binance(m[1], "4h"), binance(m[1], "1d", "2017-01-01"), "Binance"
    try: a, b = yahoo(m[1]); return a, b, "Yahoo futures"
    except Exception:
        r = dukas(m[2])
        if r is None: raise
        return r[0], r[1], "Dukascopy file"

def pivots(H, L, n=PIV):
    N = len(H); sh = np.zeros(N, bool); sl = np.zeros(N, bool)
    for i in range(n, N - n):
        if H[i] == H[i - n:i + n + 1].max() and (H[i - n:i] < H[i]).all(): sh[i] = True
        if L[i] == L[i - n:i + n + 1].min() and (L[i - n:i] > L[i]).all(): sl[i] = True
    return sh, sl
def atr(H, L, C, n=14):
    pc = np.r_[C[0], C[:-1]]; return pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(n).mean().values

def find_range(H, L, C, A, shi, sli, i):
    """An established range ending at bar i, using only swings confirmed by bar i. Longest window first."""
    for W in WINS:
        a = i - W + 1
        if a < 20 or not np.isfinite(A[i]): continue
        hi = shi[(shi >= a) & (shi + PIV <= i)]; lo = sli[(sli >= a) & (sli + PIV <= i)]
        if len(hi) < 2 or len(lo) < 2: continue
        hp = np.sort(H[hi])[::-1]; lp = np.sort(L[lo])
        for RH in hp[:2]:
            for RL in lp[:2]:
                w = RH - RL
                if w <= 0 or not (MIN_W * A[i] <= w <= MAX_W * A[i]): continue
                z = 0.2 * w; top = hi[(H[hi] >= RH - z) & (H[hi] <= RH + 0.02 * w)]; bot = lo[(L[lo] <= RL + z) & (L[lo] >= RL - 0.02 * w)]
                if len(top) < 2 or len(bot) < 2: continue
                seq = sorted([(k, 1) for k in top] + [(k, -1) for k in bot]); sw = sum(1 for x, y in zip(seq[:-1], seq[1:]) if x[1] != y[1])
                if sw < MIN_SW: continue
                s0 = seq[0][0]; c = C[s0:i + 1]
                if not (RL <= C[i] <= RH) or ((c > RH + 0.1 * w) | (c < RL - 0.1 * w)).mean() > MAX_OUT or i - s0 < MIN_AGE: continue
                x = np.arange(len(c)); slope = np.polyfit(x, c, 1)[0] * len(c)
                if abs(slope) > MAX_SLOPE * w: continue
                return dict(RH=float(RH), RL=float(RL), s0=int(s0), det=int(i), top=len(top), bot=len(bot))
    return None

def walk(d4, upto=None):
    """Every range in the series, found walking forward. Returns (list of closed ranges, the live one or None, helper arrays)."""
    H, L, C, V = (d4[c].values for c in ("high", "low", "close", "vol")); A = atr(H, L, C); sh, sl = pivots(H, L); shi, sli = np.nonzero(sh)[0], np.nonzero(sl)[0]
    out = []; cur = None; N = len(C) if upto is None else upto; i = 60
    while i < N:
        if cur is None:
            cur = find_range(H, L, C, A, shi, sli, i)
            if cur: cur.update(dev_up=0, dev_dn=0, last_dev=None)
        else:
            w = cur["RH"] - cur["RL"]
            if H[i] > cur["RH"] and (i == 0 or H[i - 1] <= cur["RH"]): cur["dev_up"] += 1; cur["last_dev"] = (i, 1)
            if L[i] < cur["RL"] and (i == 0 or L[i - 1] >= cur["RL"]): cur["dev_dn"] += 1; cur["last_dev"] = (i, -1)
            up = (C[i - 2:i + 1] > cur["RH"] + 0.1 * w).all() or C[i] > cur["RH"] + 0.35 * w; dn = (C[i - 2:i + 1] < cur["RL"] - 0.1 * w).all() or C[i] < cur["RL"] - 0.35 * w
            if up or dn: cur.update(end=i, exit=1 if up else -1); out.append(cur); cur = None
            else:
                z = 0.2 * w; cur["top"] = int(((H[shi] >= cur["RH"] - z) & (shi >= cur["s0"]) & (shi + PIV <= i)).sum()); cur["bot"] = int(((L[sli] <= cur["RL"] + z) & (sli >= cur["s0"]) & (sli + PIV <= i)).sum())
        i += 1
    return out, cur, dict(H=H, L=L, C=C, V=V, A=A, shi=shi, sli=sli)

def poc(X, a, b, lo, hi, bins=40):
    tp = (X["H"][a:b + 1] + X["L"][a:b + 1] + X["C"][a:b + 1]) / 3; v = X["V"][a:b + 1]
    if not np.isfinite(v).all() or v.sum() <= 0: v = np.ones_like(tp)
    h, e = np.histogram(tp, bins=bins, range=(lo, hi), weights=v); k = h.argmax(); return float((e[k] + e[k + 1]) / 2)
def fmt(x): return f"{x:,.0f}" if abs(x) >= 1000 else (f"{x:,.1f}" if abs(x) >= 100 else f"{x:,.2f}")
def pct(a, b): return f"{(a / b - 1) * 100:+.1f}%"

def trend_lines(dd, px):
    c = dd.close; rows = []
    for n in (20, 50, 100, 200):
        if len(c) > n * 2: e = c.ewm(span=n, adjust=False).mean(); rows.append((f"daily EMA {n}", float(e.iloc[-1]), float(e.iloc[-1] - e.iloc[-6])))
    wk = c.resample("W-SUN").last().dropna()
    for n in (21, 50):
        if len(wk) > n * 2: e = wk.ewm(span=n, adjust=False).mean(); rows.append((f"weekly EMA {n}", float(e.iloc[-1]), float(e.iloc[-1] - e.iloc[-3])))
    for n in (200, 300):
        if len(wk) >= n: s = wk.rolling(n).mean(); rows.append((f"{n}-week average", float(s.iloc[-1]), float(s.iloc[-1] - s.iloc[-3])))
    return rows
def hist_levels(name, dd, px):
    L = []; h, l = dd.high, dd.low; y = dd.index[-1].year
    k = h.idxmax(); L.append((float(h.max()), f"all-time high ({k:%b %Y})"))
    py = dd[dd.index.year == y - 1]
    if len(py): L += [(float(py.high.max()), f"{y - 1} high"), (float(py.low.min()), f"{y - 1} low")]
    ty = dd[dd.index.year == y]
    if len(ty): L += [(float(ty.open.iloc[0]), f"{y} open"), (float(ty.high.max()), f"{y} high so far"), (float(ty.low.min()), f"{y} low so far")]
    m = dd.resample("MS").agg({"high": "max", "low": "min"}).dropna()
    if len(m) > 1: L += [(float(m.high.iloc[-2]), "last month's high"), (float(m.low.iloc[-2]), "last month's low")]
    w = dd.resample("W-SUN").agg({"high": "max", "low": "min"}).dropna()
    if len(w) > 1: L += [(float(w.high.iloc[-2]), "last week's high"), (float(w.low.iloc[-2]), "last week's low")]
    w3 = w[w.index >= w.index[-1] - pd.Timedelta(days=3 * 365)]; wh, wl = w3.high.values, w3.low.values
    for i in range(3, len(w3) - 3):
        if wh[i] == wh[i - 3:i + 4].max(): L.append((float(wh[i]), f"weekly swing high ({w3.index[i]:%b %Y})"))
        if wl[i] == wl[i - 3:i + 4].min(): L.append((float(wl[i]), f"weekly swing low ({w3.index[i]:%b %Y})"))
    old = dd[dd.index < dd.index[-1] - pd.Timedelta(days=3 * 365)]
    if len(old) > 200 and old.high.max() < h.max() * 0.98: L.append((float(old.high.max()), f"previous cycle high ({old.high.idxmax():%b %Y})"))
    step = 10 ** np.floor(np.log10(px)) / 2; b = np.floor(px / step) * step; L += [(float(b + j * step), "round number") for j in (-1, 0, 1, 2) if b + j * step > 0]
    try:
        for v, lab in json.load(open(f"{ROOT}/config/structure_levels.json")).get(name, []): L.append((float(v), "kept level: " + lab))
    except Exception: pass
    return L
def nearest(levels, px, n=5):
    lv = sorted(levels); merged = []
    for v, lab in lv:
        if merged and abs(v / merged[-1][0] - 1) < 0.003: merged[-1] = (merged[-1][0], merged[-1][1] + "; " + lab)
        else: merged.append((v, lab))
    ab = [x for x in merged if x[0] > px][:n]; be = [x for x in merged if x[0] <= px][-n:][::-1]; return ab, be

def read(name):
    d4, dd, src = load(name); cl, cur, X = walk(d4); C, H, L = X["C"], X["H"], X["L"]; i = len(C) - 1; px = float(C[i]); t = d4.index; o = []; head = {}
    o.append(f"## {name}: {fmt(px)}  (4-hour bars to {t[i]:%d %b %H:%M} UTC, {src})")
    if cur:
        RH, RL = cur["RH"], cur["RL"]; w = RH - RL; pos = (px - RL) / w * 100; mid = (RH + RL) / 2; pc = poc(X, cur["s0"], i, RL - 0.1 * w, RH + 0.1 * w); days = (t[i] - t[cur["s0"]]).days
        where = "DEVIATION ABOVE the range (not yet accepted)" if px > RH else "DEVIATION BELOW the range (not yet accepted)" if px < RL else "AT THE TOP EXTREME" if pos >= 80 else "AT THE BOTTOM EXTREME" if pos <= 20 else "in the middle: no-trade zone"
        rec = ""
        if RL <= px <= RH:
            if H[max(i - 6, 0):i + 1].max() > RH: rec = " **Reclaim: traded above the top in the last day and has closed back inside.**"
            if L[max(i - 6, 0):i + 1].min() < RL: rec = " **Reclaim: traded below the bottom in the last day and has closed back inside.**"
        o.append(f"**RANGING** between **{fmt(RL)}** and **{fmt(RH)}** ({w / px * 100:.1f}% wide, {w / X['A'][i]:.1f} ATR) for {days} days. Top held {cur['top']} times, bottom {cur['bot']} times; spiked above {cur['dev_up']} times and below {cur['dev_dn']} times without breaking.")
        o.append(f"Price is at **{pos:.0f}%** of the range: **{where}**.{rec}")
        e5 = dd.close.ewm(span=50, adjust=False).mean().iloc[-1]; e2 = dd.close.ewm(span=200, adjust=False).mean().iloc[-1]; upt = e5 > e2; side = "bottom" if upt else "top"; held = cur["bot"] if upt else cur["top"]
        atx = (pos <= 20) if upt else (pos >= 80); swept = (L[max(i - 6, 0):i + 1].min() < RL) if upt else (H[max(i - 6, 0):i + 1].max() > RH); inside = RL <= px <= RH
        setup = "PRESENT: swept and back inside at a fresh, trend-side edge" if (swept and inside and held <= 3) else "forming: price is at the trend-side extreme, no sweep yet" if (atx and held <= 3) else "not present"
        o.append(f"Map flags (doc 507): the daily trend ({'EMA 50 above EMA 200' if upt else 'EMA 50 below EMA 200'}) supports {'BUYING THE BOTTOM' if upt else 'SELLING THE TOP'} only. That edge ({fmt(RL if upt else RH)}) has held {held} times ({'fresh' if held <= 3 else 'worn'}). Sweep in the last day: {'yes' if swept else 'no'}. Set-up: **{setup}**.")
        head_setup = setup.split(":")[0]
        o.append(f"Middle {fmt(mid)}; most-traded price {fmt(pc)}; lower quarter {fmt(RL + 0.25 * w)}, upper quarter {fmt(RL + 0.75 * w)}. Broken only by three 4-hour closes in a row above {fmt(RH + 0.1 * w)} or below {fmt(RL - 0.1 * w)}.")
        head = dict(state="Ranging", where=f"{fmt(RL)} to {fmt(RH)}, at {pos:.0f}%: {where.split(':')[0].lower()}; trend side = {side}, set-up {head_setup}"); head["raw"] = dict(RL=RL, RH=RH, pos=round(pos, 1), side=side, held=held, setup=head_setup)
    else:
        sh = X["shi"][X["shi"] + PIV <= i][-2:]; sl = X["sli"][X["sli"] + PIV <= i][-2:]; st = "mixed"
        if len(sh) == 2 and len(sl) == 2:
            hh, hl = H[sh[1]] > H[sh[0]], L[sl[1]] > L[sl[0]]; st = "trending up" if hh and hl else "trending down" if (not hh and not hl) else "mixed"
        last = cl[-1] if cl else None; extra = ""
        if last and i - last["end"] < 120: extra = f" Last range {fmt(last['RL'])} to {fmt(last['RH'])} broke {'up' if last['exit'] == 1 else 'down'} on {t[last['end']]:%d %b}; its {'top' if last['exit'] == 1 else 'bottom'} is the level to hold on a retest."
        o.append(f"**{st.upper()}** on the 4-hour swings (no established range)." + extra)
        if len(sh) == 2 and len(sl) == 2:
            o.append(f"Last swing high {fmt(H[sh[1]])} ({'higher' if H[sh[1]] > H[sh[0]] else 'lower'} than the one before, {fmt(H[sh[0]])}); last swing low {fmt(L[sl[1]])} ({'higher' if L[sl[1]] > L[sl[0]] else 'lower'}, was {fmt(L[sl[0]])}). " +
                     (f"The up-structure fails on a 4-hour close below {fmt(L[sl[1]])}." if st == "trending up" else f"The down-structure fails on a 4-hour close above {fmt(H[sh[1]])}." if st == "trending down" else f"A close above {fmt(H[sh[1]])} or below {fmt(L[sl[1]])} decides it."))
        head = dict(state=st.capitalize(), where="no range")
    tl = trend_lines(dd, px); ab = sum(1 for _, v, _ in tl if px > v)
    o.append("\n**Trend lines** (price above " + f"{ab} of {len(tl)}): " + "; ".join(f"{n} {fmt(v)} ({'rising' if s > 0 else 'falling'}, price {pct(px, v)})" for n, v, s in tl) + ".")
    e = {n: v for n, v, _ in tl}
    if "daily EMA 50" in e and "daily EMA 200" in e: o.append(f"Daily EMA 50 is {'above' if e['daily EMA 50'] > e['daily EMA 200'] else 'below'} the EMA 200.")
    lv = hist_levels(name, dd, px) + [(v, n) for n, v, _ in tl]; A_, B_ = nearest(lv, px)
    o.append("\n| Levels above | | | Levels below | | |\n|---|---|---|---|---|---|")
    for k in range(max(len(A_), len(B_))):
        a = A_[k] if k < len(A_) else None; b = B_[k] if k < len(B_) else None
        o.append(f"| {fmt(a[0]) if a else ''} | {pct(a[0], px) if a else ''} | {a[1] if a else ''} | {fmt(b[0]) if b else ''} | {pct(b[0], px) if b else ''} | {b[1] if b else ''} |")
    if name == "BTC":
        try:
            f = sorted(glob.glob(f"{ROOT}/runs/liq_levels/*.csv"))[-1]; q = pd.read_csv(f); q = q[q.date == q.date.max()]
            lg = q[(q.side == "long") & (q.level < px)].sort_values("level", ascending=False).head(4); shx = q[(q.side == "short") & (q.level > px)].sort_values("level").head(4)
            o.append(f"\n**Liquidation clusters** (snapshot {q.date.max()}): longs get sold out below at " + ", ".join(f"{fmt(r.level)} ({r.lev}x)" for r in lg.itertuples()) + "; shorts get bought in above at " + ", ".join(f"{fmt(r.level)} ({r.lev}x)" for r in shx.itertuples()) + ".")
        except Exception: pass
    head.update(px=fmt(px), up=(A_[0] if A_ else None), dn=(B_[0] if B_ else None), ema=f"above {ab} of {len(tl)}"); return "\n".join(o), head

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "history":
        d4, dd, src = load(sys.argv[2]); cl, cur, X = walk(d4); t = d4.index; print(f"{sys.argv[2]}: {len(cl)} completed ranges, {src}, {t[0]:%Y-%m-%d} to {t[-1]:%Y-%m-%d}")
        for r in cl + ([cur] if cur else []):
            w = r["RH"] - r["RL"]; e = r.get("end")
            print(f"{t[r['s0']]:%Y-%m-%d} -> found {t[r['det']]:%Y-%m-%d} -> {('broke ' + ('UP  ' if r['exit'] == 1 else 'DOWN') + f' {t[e]:%Y-%m-%d}') if e else 'LIVE            '}  {fmt(r['RL']):>9} - {fmt(r['RH']):>9}  {w / r['RL'] * 100:4.1f}%  {((t[e] if e else t[-1]) - t[r['s0']]).days:3d}d  top {r['top']} bot {r['bot']}  dev up {r['dev_up']} dn {r['dev_dn']}")
        sys.exit()
    body = []; heads = []
    for n in MARKETS:
        try: b, h = read(n); body.append(b); heads.append((n, h))
        except Exception as ex: body.append(f"## {n}\nNo data this run ({str(ex)[:80]})")
    o = [f"# Structure scanner, {pd.Timestamp.utcnow():%Y-%m-%d %H:%M} UTC", "", "Where each market is against its range, its trend lines and its big historical levels. A reading aid; no orders. Method: project doc 505.", "",
         "| Market | Price | State | Where | Next level up | Next level down | Trend lines |", "|---|---|---|---|---|---|---|"]
    for n, h in heads: o.append(f"| {n} | {h['px']} | {h['state']} | {h['where']} | {(fmt(h['up'][0]) + ' ' + h['up'][1]) if h['up'] else ''} | {(fmt(h['dn'][0]) + ' ' + h['dn'][1]) if h['dn'] else ''} | {h['ema']} |")
    os.makedirs(f"{ROOT}/runs/structure", exist_ok=True); lf = f"{ROOT}/runs/structure/setups.csv"; day = f"{pd.Timestamp.utcnow():%Y-%m-%d}"    # forward log (doc 508): one row a day per ranging market
    old = open(lf).read() if os.path.exists(lf) else "date,market,price,range_low,range_high,pos_pct,trend_side,edge_held,setup\n"
    for n, h in heads:
        if "raw" in h and f"{day},{n}," not in old: r = h["raw"]; old += f"{day},{n},{h['px'].replace(',', '')},{r['RL']:.6g},{r['RH']:.6g},{r['pos']},{r['side']},{r['held']},{r['setup']}\n"
    open(lf, "w").write(old)
    open(f"{ROOT}/runs/structure/latest.md", "w").write("\n".join(o) + "\n\n" + "\n\n".join(body) + "\n"); print("\n".join(o) + "\n\n" + "\n\n".join(body))
