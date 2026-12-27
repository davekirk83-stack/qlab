import numpy as np, pandas as pd, itertools, warnings
warnings.filterwarnings("ignore")
PAIRS = {"USO":"WTI","BNO":"BRENT","UNG":"NATGAS","UGA":"GASOLINE","GLD":"GOLD","SLV":"SILVER","PPLT":"PLATINUM","PALL":"PALLADIUM","CPER":"COPPER","CORN":"CORN","WEAT":"WHEAT","SOYB":"SOYBEANS","CANE":"SUGAR"}
FEE = {"USO":.007,"BNO":.010,"UNG":.011,"UGA":.010,"GLD":.004,"SLV":.005,"PPLT":.006,"PALL":.006,"CPER":.010,"CORN":.010,"WEAT":.010,"SOYB":.010,"CANE":.010}  # ASSUMED from memory
PHYS = ["GLD","SLV","PPLT","PALL"]; ENERGY=["USO","BNO","UNG","UGA"]; METALS=PHYS+["CPER"]; AGS=["CORN","WEAT","SOYB","CANE"]
def load(path):
    d = pd.read_csv(path); d["Date"] = pd.to_datetime(d["Date"], utc=True).dt.tz_convert(None).dt.normalize()
    d = d.drop_duplicates("Date").set_index("Date").sort_index(); return d
E = {e: load(f"data_commod/ETF_{e}.csv")["Adj Close"].dropna() for e in PAIRS}
F = {e: load(f"data_commod/{f}.csv")["Close"].dropna() for e, f in PAIRS.items()}
ff = pd.read_csv("data_daily/FEDFUNDS.csv", comment="#"); ff.index = pd.PeriodIndex(ff.month, freq="M"); RF = ff.rate/100
def mend(s):  # my own month-end: last obs in each calendar month, labelled by period
    return s.groupby(s.index.to_period("M")).last()
def rf_for(idx): return RF.reindex(idx).ffill()
def build(lb=12, vt=0.15, cap=2.0, skip=0, scaled=True, mode="trend", lag_days=0, adj=False, longonly=False, volwin=60):
    """returns dict of per-market DataFrames with p (position held in month), r, gross"""
    out = {}
    for e in PAIRS:
        c = E[e]; m = mend(c); r = m.pct_change()
        if adj: r = r - rf_for(r.index)/12 + FEE[e]/12   # forward-bet equivalent: no collateral interest, no ETF fee
        mom = m.shift(skip)/m.shift(lb) - 1
        if mode == "carry":
            fm = mend(F[e]).reindex(m.index); sig = mom - (fm/fm.shift(12)-1)
        else: sig = mom
        side = np.sign(sig)
        if longonly: side = (sig>0).astype(float).where(sig.notna())
        vol = mend(c.pct_change().rolling(volwin).std()*np.sqrt(252))
        pos = side*(vt/vol).clip(upper=cap) if scaled else side
        p = pos.shift(1)
        if lag_days:  # enter lag_days after month end: return measured from close of day (ME+lag) to next (ME+lag)
            cl = c.shift(-lag_days); ml = mend(cl); r = ml.pct_change()
        out[e] = pd.DataFrame({"p": p, "r": r, "sig": sig.shift(1)})
    return out
def nets(B, charge, switch=0.001, mk=None):
    X = {}
    for e, d in B.items():
        if mk and e not in mk: continue
        p = d.p; n = p*d.r - switch*(p-p.shift(1)).abs().fillna(0) - charge/12*p.abs(); X[e] = n.dropna()
    return pd.DataFrame(X)
def pf_of(X, start="2008-01"):
    pf = X.mean(axis=1).dropna(); return pf[pf.index >= pd.Period(start, "M")]
def st(pf):
    t = pf.mean()/pf.std()*np.sqrt(len(pf)); a = pf[:pd.Period("2016-12","M")]; z = pf[pd.Period("2017-01","M"):]
    eq = (1+pf).cumprod(); y = pf.groupby(pf.index.year).sum()
    return dict(ann=1200*pf.mean(), t=t, h1=1200*a.mean(), h2=1200*z.mean(), wy=100*y.min(), wyy=int(y.idxmin()), dd=100*(eq/eq.cummax()-1).min(), lose=int((y<0).sum()), ny=len(y), n=len(pf))
def line(name, s): return f"{name:46s} {s['ann']:+5.1f}%/yr t {s['t']:+4.1f} | {s['h1']:+5.1f} / {s['h2']:+5.1f} | worst yr {s['wy']:+5.1f} ({s['wyy']}) | maxDD {s['dd']:+5.1f} | losing yrs {s['lose']}/{s['ny']} | n {s['n']}"
O = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); O.append(s)
P("=== 1. REBUILD (own code) ===")
B5 = build(); B1 = build(scaled=False); B3 = build(mode="carry", scaled=False)
for nm, B in (("M5 trend vol-scaled", B5), ("M1 trend unscaled L/S", B1), ("M3 carry L/S", B3)):
    for ch in (0.03, 0.004): P(line(f"{nm} @ {100*ch:.1f}%", st(pf_of(nets(B, ch)))))
X = nets(B5, 0.004); pf = pf_of(X)
avgstake = pd.DataFrame({e: B5[e].p.abs() for e in B5}).reindex(pf.index).mean(axis=1).mean()
g0 = st(pf_of(nets(B5, 0.0))); P(f"M5 gross of holding charge (0.10% switches only): {g0['ann']:+.2f}%/yr; mean |stake| across book {avgstake:.3f}; BREAK-EVEN annual charge = {g0['ann']/avgstake:.2f}% of notional")
gg = st(pf_of(nets(B5, 0.0, switch=0))); P(f"M5 with no costs at all: {gg['ann']:+.2f}%/yr t {gg['t']:.2f}; switch cost drag {gg['ann']-g0['ann']:.2f}%/yr")
P("markets with a signal, by year (Jan): " + ", ".join(f"{y}:{int(X.loc[pd.Period(f'{y}-01','M')].notna().sum()) if pd.Period(f'{y}-01','M') in X.index else 0}" for y in range(2008, 2027)))
P("per market M5 @0.4%, %/yr (months): " + ", ".join(f"{e} {1200*X[e].dropna().mean():+.1f} ({X[e].notna().sum()})" for e in X))
P(f"markets positive: {(X.sum()>0).sum()} of 13")
P("\n=== by year, M5 @0.4% (and @3%), % (sum of monthly) ===")
y4 = pf.groupby(pf.index.year).sum()*100; y3 = pf_of(nets(B5, 0.03)); y3 = y3.groupby(y3.index.year).sum()*100
P(" ".join(f"{y}:{y4[y]:+.1f}({y3[y]:+.1f})" for y in y4.index))
tot = y4.sum(); P(f"total {tot:+.1f}% over {len(y4)} yrs; 2008 {y4[2008]:+.1f}; 2014+2015 {y4[2014]+y4[2015]:+.1f}; 2020 {y4[2020]:+.1f}; 2022 {y4[2022]:+.1f}; those five years = {y4[[2008,2014,2015,2020,2022]].sum():+.1f} ; the other {len(y4)-5} years = {tot-y4[[2008,2014,2015,2020,2022]].sum():+.1f}")
for s0 in ("2009-01", "2010-01", "2012-01"): P(line(f"M5 @0.4% from {s0}", st(pf_of(X, s0))))
ex = pf[~pf.index.year.isin([2008])]; P(line("M5 @0.4% ex 2008", st(ex)))
ex = pf[~pf.index.year.isin([2008, 2014, 2015])]; P(line("M5 @0.4% ex 2008, 2014-15", st(ex)))
# balanced panel: only months with >=10 markets
cnt = X.notna().sum(axis=1).reindex(pf.index); P(line("M5 @0.4% months with >=10 markets", st(pf[cnt >= 10])))
P("\n=== 2. LOOK-AHEAD / timing ===")
for lag in (1, 2): P(line(f"M5 @0.4% entered {lag} trading day(s) after month end", st(pf_of(nets(build(lag_days=lag), 0.004)))))
last = E["GLD"].index[-1]; P(f"last data day {last.date()}; final 'month' {pf.index[-1]} is partial: its return runs to {last.date()} (harmless in the test; held position was set at end {pf.index[-2]})")
P("\n=== 3a. collateral-yield / fee adjustment (forward bet earns ETF return - T-bill + ETF fee) ===")
BA = build(adj=True); BA1 = build(adj=True, scaled=False)
for ch in (0.03, 0.004, 0.0): P(line(f"M5 ADJUSTED @ {100*ch:.1f}%", st(pf_of(nets(BA, ch)))))
P(line("M1 unscaled ADJUSTED @0.4%", st(pf_of(nets(BA1, 0.004)))))
netpos = pd.DataFrame({e: B5[e].p for e in B5}).reindex(pf.index); P(f"mean NET signed stake per market {netpos.mean(axis=1).mean():+.3f} (long bias => ETF flatters); share of market-months long {100*(netpos>0).sum().sum()/netpos.notna().sum().sum():.0f}%")
rfm = rf_for(pf.index); P(f"mean fed funds over test {100*rfm.mean():.2f}%; mean assumed ETF fee {100*np.mean(list(FEE.values())):.2f}%")
Xa = nets(BA, 0.004); pa = pf_of(Xa); ya = pa.groupby(pa.index.year).sum()*100; P("adjusted by year: " + " ".join(f"{y}:{ya[y]:+.1f}" for y in ya.index))
ga = st(pf_of(nets(BA, 0.0))); P(f"ADJUSTED gross {ga['ann']:+.2f}%/yr -> break-even annual charge {ga['ann']/avgstake:.2f}%")
# signal on excess-return too
P("\n=== 3b. structure ===")
for e in ("USO", "UNG"):
    d = load(f"data_commod/ETF_{e}.csv"); ratio = (d["Close"]/d["Adj Close"]); P(f"{e}: Close/AdjClose ratio min {ratio.min():.3f} max {ratio.max():.3f} (1.0 = no dividends; splits already in both); max |daily ret| {E[e].pct_change().abs().max():.3f} on {E[e].pct_change().abs().idxmax().date()}")
for e in PAIRS:
    dr = E[e].pct_change(); big = dr[dr.abs() > 0.25]
    if len(big): P(f"  {e} daily moves >25%: " + ", ".join(f"{i.date()} {v:+.2f}" for i, v in big.items()))
P("\n=== 3c. carry proxy ===")
X3 = nets(B3, 0.03); P("carry by market @3%, %/yr [share of months long]: " + ", ".join(f"{e} {1200*X3[e].dropna().mean():+.1f} [{100*(B3[e].p.dropna()>0).mean():.0f}%]" for e in X3))
for nm, mk in (("carry, futures-based ETFs only", [e for e in PAIRS if e not in PHYS]), ("carry, physical metals only", PHYS)):
    for ch in (0.03, 0.004): P(line(f"{nm} @ {100*ch:.1f}%", st(pf_of(nets(B3, ch, mk=mk)))))
# mean of the proxy for physicals
for e in PHYS + ["USO", "UNG", "CORN"]: P(f"  {e}: proxy (ETF 12m - front 12m) mean {100*B3[e].sig.mean():+.1f}%, sd {100*B3[e].sig.std():.1f}%")
# cross-sectional carry on futures ETFs: long top third / short bottom third by proxy, unscaled
FUT = [e for e in PAIRS if e not in PHYS]
S = pd.DataFrame({e: B3[e].sig for e in FUT}); Rr = pd.DataFrame({e: B3[e].r for e in FUT})
rk = S.rank(axis=1, pct=True); n_ = S.notna().sum(axis=1); pos = ((rk > 2/3).astype(float) - (rk <= 1/3).astype(float)).where(S.notna()); pos[n_ < 6] = np.nan
for ch in (0.03, 0.004):
    Xc = pos*Rr - 0.001*(pos - pos.shift(1)).abs().fillna(0) - ch/12*pos.abs(); pc = Xc.sum(axis=1, min_count=1)/pos.abs().sum(axis=1).replace(0, np.nan); pc = pc.dropna()
    P(line(f"cross-sectional carry (top v bottom third, 9 futures ETFs) @{100*ch:.1f}%", st(pc)))
P("\n=== 4. ROBUSTNESS (M5 family @0.4%, raw ETF returns | ADJUSTED) ===")
grid = []
def both(name, mk=None, **kw):
    s = st(pf_of(nets(build(**kw), 0.004, mk=mk))); sa = st(pf_of(nets(build(adj=True, **kw), 0.004, mk=mk))); grid.append((name, s["ann"], s["t"], sa["ann"], sa["t"]))
    P(f"{name:44s} raw {s['ann']:+5.1f} t {s['t']:+4.1f} ({s['h1']:+5.1f}/{s['h2']:+5.1f}) | adj {sa['ann']:+5.1f} t {sa['t']:+4.1f} ({sa['h1']:+5.1f}/{sa['h2']:+5.1f})")
for lb in (3, 6, 9, 12): both(f"look-back {lb}", lb=lb)
for vt in (0.10, 0.15, 0.20): both(f"vol target {vt:.2f}", vt=vt)
for cap in (1, 2, 3): both(f"cap {cap}", cap=cap)
both("skip last month (12-1)", skip=1); both("vol window 20d", volwin=20); both("vol window 120d", volwin=120)
both("long/flat vol-scaled", longonly=True)
both("without 4 physical metals", mk=[e for e in PAIRS if e not in PHYS]); both("physical metals only", mk=PHYS)
both("energy (USO BNO UNG UGA)", mk=ENERGY); both("metals (4 phys + CPER)", mk=METALS); both("grains/softs", mk=AGS)
both("drop UNG", mk=[e for e in PAIRS if e != "UNG"]); both("drop USO+BNO+UGA (keep one energy=UNG)", mk=[e for e in PAIRS if e not in ("USO","BNO","UGA")])
# full grid
ts = []; tsa = []
for lb, vt, cap in itertools.product((6, 9, 12), (0.10, 0.15, 0.20), (1, 2, 3)):
    ts.append(st(pf_of(nets(build(lb=lb, vt=vt, cap=cap), 0.004)))["t"]); tsa.append(st(pf_of(nets(build(lb=lb, vt=vt, cap=cap, adj=True), 0.004)))["t"])
P(f"27-cell grid (lb x vol target x cap) @0.4%: raw t min {min(ts):.2f} median {np.median(ts):.2f} max {max(ts):.2f}; adjusted t min {min(tsa):.2f} median {np.median(tsa):.2f} max {max(tsa):.2f}")
# equal-vol weighting is M5; equal-weight = M1. Risk-parity normalised: divide by sum |stake|
p5 = pd.DataFrame({e: B5[e].p for e in B5}); r5 = pd.DataFrame({e: B5[e].r for e in B5}); w = p5.div(p5.abs().sum(axis=1), axis=0)
n5 = (w*r5 - 0.001*(w - w.shift(1)).abs().fillna(0) - 0.004/12*w.abs()).sum(axis=1, min_count=1).dropna(); n5 = n5[n5.index >= pd.Period("2008-01","M")]
P(line("inverse-vol weights normalised to 100% gross @0.4%", st(n5)))
P("\n=== deflation ===")
from math import erf, sqrt
def pval(t): return 1 - 0.5*(1+erf(t/sqrt(2)))
rng = np.random.default_rng(1)
for nm, t0 in (("claimed raw t", st(pf)["t"]), ("adjusted t", st(pa)["t"])):
    p1 = pval(t0); P(f"{nm} {t0:.2f}: one-sided p {p1:.3f}; Bonferroni x10 (5 rules x 2 costs) p {min(1,10*p1):.2f}; x5 (rules only; cost is not a free search) p {min(1,5*p1):.2f}; expected max t of 5 / 10 independent nulls = 1.16 / 1.54")
# bootstrap sign-randomisation: random sides, same stakes -> how often beat?
absP = p5.abs(); cnt_b = 0; N = 1000; base = st(pf)["ann"]; sims = []
for _ in range(N):
    sg = pd.DataFrame(rng.choice([-1., 1.], size=p5.shape), index=p5.index, columns=p5.columns)
    # persistent random sides: redraw with prob 1/8 per month to mimic turnover
    keep = rng.random(p5.shape) > 0.125; arr = sg.values.copy(); sg = pd.DataFrame(arr, index=p5.index, columns=p5.columns)
    for i in range(1, len(arr)): arr[i] = np.where(keep[i], arr[i-1], arr[i])
    q = absP*arr; x = (q*r5 - 0.001*(q - q.shift(1)).abs().fillna(0) - 0.004/12*q.abs()); x = x.where(p5.notna()).mean(axis=1).dropna(); x = x[x.index >= pd.Period("2008-01","M")]; sims.append(1200*x.mean())
sims = np.array(sims); P(f"random-side placebo (same stakes, random persistent long/short, 2000 runs): mean {sims.mean():+.2f}%/yr sd {sims.std():.2f}; share >= actual {base:+.2f}: {100*(sims >= base).mean():.1f}%")
P("\n=== current positions (end Nov 2026 signal) check ===")
m_last = pd.Period("2026-12", "M"); P(", ".join(f"{e} {B5[e].p.get(m_last, np.nan):+.2f}" for e in PAIRS))
open("runs/research/checker481/numbers.txt", "w").write("\n".join(O) + "\n")
