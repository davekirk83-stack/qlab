"""Doc 485 - DK 27 Dec 17:47 (Barbados): "I'm still amazed that you think oil or currency pairs can't be traded profitably". Two of the unfinished next steps
from docs 432 (oil's own subjects) and 398 (rate-gap trades only when gaps exist). RULES FIXED BEFORE THE RUN. First look; independent check before any book.
PART 1 OIL BY TIME OF DAY (the method that found the gold Asia-session long, doc 412). Dukascopy 1-min Brent and US crude, 2020 - Nov 2026, weekdays. April 2020 dropped for US crude.
 Blocks UTC: 23-07 (Asia), 07-13 (Europe), 13-19 (US), 19-22 (after settlement). Also each single UTC hour. Return = block open to block close.
 Trade = long or short the whole block, direction fixed from TRAIN 2020-23, judged on TEST 2024-26, cost 6bp round trip (doc 319's oil cost).
 PASS = train |t| >= 2.5 and test net > 0 with t >= 2 in the train direction. 4 blocks + 23 hours x 2 markets = 54 looks: expect ~1 false pass at t 2.
PART 2 BRENT - US CRUDE SPREAD. Daily 19:00 UTC marks. z = (log spread - 20-day mean) / 20-day sd. |z| > 2 -> fade (short the rich leg, long the cheap leg, equal value),
 exit when z crosses 0 or after 5 days. Cost 12bp (two legs). Train 2020-23, test 2024-26. PASS = net > 0 both, test t >= 2.
PART 3 FX RATE GAP ONLY WHEN A GAP EXISTS (doc 398 next step 1). BIS monthly data and costs exactly as doc 398 (1% a year financing on gross, 2bp turnover).
 G1: each of the nine currencies held against the dollar on the sign of its own policy-rate gap, only when |gap| >= X. Weight 1/9 per active currency.
 G2: dollar carry (L1) only when |average gap| >= X.
 X chosen on 1976-2009 from 0, 1, 2, 3 points by best net return per unit of risk; judged on 2010 - Nov 2026 at that X only. All X printed.
 PASS = net > 0 in 2010-26 and both halves, monthly t >= 2. Net positive with t < 2 = in testing."""
import pandas as pd, numpy as np, glob, importlib.util
def oil(s):
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"]) for f in sorted(glob.glob(f"data_dukas/{s}_1m.csv.gz") + glob.glob(f"data_dukas/{s}_20*_1m.csv.gz"))])
    d["ts"] = pd.to_datetime(d["ts"]); d = d.drop_duplicates("ts").set_index("ts").sort_index().loc["2020":"2026-11-27"]; return d[d.close > 5]
def tt(x): x = x.dropna(); return (len(x), x.mean() * 1e4, x.mean() / x.std() * len(x) ** .5) if len(x) > 30 else (len(x), np.nan, np.nan)
O = {"BRENT": oil("BRENTCMDUSD"), "USCRUDE": oil("LIGHTCMDUSD")}; O["USCRUDE"] = O["USCRUDE"][~((O["USCRUDE"].index >= "2020-04-01") & (O["USCRUDE"].index < "2020-05-01"))]
print("PART 1 oil by time of day (bp, gross; net = |mean| - 6bp in train direction)")
for m, d in O.items():
    d = d[d.index.dayofweek < 5]; h = d.resample("1h").agg({"open": "first", "close": "last"}).dropna(); h["n"] = d["close"].resample("1h").count(); h = h[h.n >= 45]
    blocks = {"23-07": list(range(23, 24)) + list(range(0, 7)), "07-13": list(range(7, 13)), "13-19": list(range(13, 19)), "19-22": list(range(19, 22))}
    for nm, hrs in list(blocks.items()) + [(f"h{k:02d}", [k]) for k in range(24) if k != 22]:
        x = h[h.index.hour.isin(hrs)].copy(); x["g"] = (x.index - pd.Timedelta(hours=hrs[0])).normalize() if nm == "23-07" else x.index.normalize()
        b = x.groupby("g").agg(o=("open", "first"), c=("close", "last"), k=("n", "size")); b = b[b.k == len(hrs)]; r = b.c / b.o - 1
        n1, m1, t1 = tt(r[:"2023"]); n2, m2, t2 = tt(r["2024":])
        if np.isnan(t1) or np.isnan(t2): continue
        sg = np.sign(m1); net2 = sg * m2 - 6; flag = "PASS" if abs(t1) >= 2.5 and net2 > 0 and sg * t2 >= 2 else ("lead" if abs(t1) >= 2 and sg * m2 > 0 else "")
        if nm in blocks or flag: print(f" {m:8s} {nm:6s} train n{n1} {m1:+6.1f}bp t {t1:+.2f} | test n{n2} {m2:+6.1f}bp t {t2:+.2f} | test net in train direction {net2:+.1f}bp {flag}")
print("PART 2 Brent - US crude spread fade")
px = pd.DataFrame({m: d["close"][d.index.hour == 18].groupby(d.index[d.index.hour == 18].normalize()).last() for m, d in O.items()}).dropna()
sp = np.log(px.BRENT / px.USCRUDE); z = (sp - sp.rolling(20).mean()) / sp.rolling(20).std(); tr = []; i = 20
while i < len(sp) - 1:
    if abs(z.iloc[i]) > 2:
        s = -np.sign(z.iloc[i]); j = i + 1
        while j < min(i + 5, len(sp) - 1) and np.sign(z.iloc[j]) == np.sign(z.iloc[i]): j += 1
        tr.append((sp.index[i], s * (sp.iloc[j] - sp.iloc[i]) - 0.0012)); i = j
    else: i += 1
T = pd.Series(dict(tr)); print(" spread now", round(float(np.exp(sp.iloc[-1]) - 1) * 100, 1), "% ; trades", len(T))
for nm, x in (("train 2020-23", T[:"2023"]), ("test 2024-26", T["2024":])): print(f"  {nm}: n{len(x)} net {x.mean() * 1e4:+.1f}bp t {x.mean() / x.std() * len(x) ** .5:+.2f} hit {(x > 0).mean():.0%} total {x.sum() * 100:+.1f}%")
print("PART 3 FX rate gap only when a gap exists (net % a year; monthly t)")
sp_ = importlib.util.spec_from_file_location("fm", "src/research/fx_macro_study.py"); src = open("src/research/fx_macro_study.py").read().split("def lines(")[0]; ns = {}; exec(src, ns)
ret, gap, q, ok = ns["month"](*ns["load"]()); FIN, TC = 0.01 / 12, 0.0002
def run(w):
    w = w.fillna(0.0); p = (w.shift(1) * ret).sum(axis=1) - w.shift(1).abs().sum(axis=1) * FIN - w.diff().abs().sum(axis=1) * TC; return p.loc["1976":"2026-11"]
def st(p): return f"{p.mean() * 1200:+5.2f}% t {p.mean() / p.std() * len(p) ** .5:+.2f}" if p.std() > 0 else "  n/a"
best = {}
for X in (0, 1, 2, 3):
    g = gap.where(ok); w1 = (np.sign(g) * (g.abs() >= X / 100)) / 9.0; avg = g.mean(axis=1); n = ok.sum(axis=1).replace(0, np.nan)
    w2 = ok.astype(float).div(n, axis=0).mul(np.sign(avg) * (avg.abs() >= X / 100), axis=0)
    for nm, w in (("G1 own gap", w1), ("G2 dollar carry", w2)):
        p = run(w); a, b, c, d = p[:"2009"], p["2010":], p["2010":"2017"], p["2018":]; sh = a.mean() / a.std() if a.std() > 0 else -9
        if sh > best.get(nm, (-9,))[0]: best[nm] = (sh, X)
        act = (w.loc["2010":].abs().sum(axis=1) > 0).mean()
        print(f" {nm:16s} X={X}: 1976-2009 {st(a)} | 2010-26 {st(b)} | 2010-17 {st(c)} | 2018-26 {st(d)} | last 3y {st(p['2024':])} | months active since 2010 {act:.0%}")
print(" X chosen on 1976-2009:", {k: v[1] for k, v in best.items()})
