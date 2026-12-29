"""Doc 510 - MAP (no rule yet): carry on high-yield and emerging currencies (near-miss list line 1; DK 29 Dec: "do you really know how to trade currency pairs?").
Record: doc 398 (textbook monthly rules on the ten majors made money to 2009 and lost after 2010; checker's fixes applied here: policy rates forward-filled
without a limit) and doc 484 (dollar carry only when a rate gap exists: +2.2% a year 2018-26). Published lead: carry kept paying in emerging currencies.
DATA  BIS daily dollar exchange rates and central-bank policy rates, month-end, 2000 - Nov 2026. Currencies: MXN ZAR TRY BRL HUF PLN CZK INR KRW SGD CNY ILS
      CLP COP IDR THB, with the nine majors for comparison.
RETURN of holding a currency against the dollar for a month = its spot move + (its policy rate - the US policy rate) / 12.
      CAUTION: the policy rate is not exactly what a holder earns. Where a central bank held its rate far from market rates (Turkey 2021-23) this misstates it.
COSTS shown beside the gross figure, ASSUMED (IG's real overnight rates on these pairs have not been read yet): financing haircut 1% a year on majors and 2.5% a
      year on emerging pairs; spread 2bp of turnover on majors, 10bp on emerging.
THE MAP  (1) each currency held all the time: return a year, worst fall, by period.  (2) by size of the rate gap at the start of the month.
         (3) risk-on against risk-off months (VIX at month-end above / below its 12-month average; and the high-yield basket above / below its own 10-month average).
         (4) what the worst months look like.  No rule is chosen here."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
EM = {"MX": "MXN", "ZA": "ZAR", "TR": "TRY", "BR": "BRL", "HU": "HUF", "PL": "PLN", "CZ": "CZK", "IN": "INR", "KR": "KRW", "SG": "SGD", "CN": "CNY", "IL": "ILS", "CL": "CLP", "CO": "COP", "ID": "IDR", "TH": "THB"}
G10 = {"AU": "AUD", "CA": "CAD", "CH": "CHF", "XM": "EUR", "GB": "GBP", "JP": "JPY", "NO": "NOK", "NZ": "NZD", "SE": "SEK"}; ALL = {**EM, **G10}
x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz"); x = x[(x.FREQ == "D") & (x.COLLECTION == "A")]; x["OBS_VALUE"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
fx = x[x.REF_AREA.isin(ALL)].pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); fx.index = pd.to_datetime(fx.index); fx = fx.ffill(limit=5)
c = pd.read_csv("data_fxmacro/BIS_WS_CBPOL.csv.gz"); c = c[c.FREQ == "D"]; c["OBS_VALUE"] = pd.to_numeric(c.OBS_VALUE, errors="coerce"); r = c.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); r.index = pd.to_datetime(r.index); r = r.ffill()
m = fx.resample("ME").last(); m = m[m.index >= "1999-12-01"]; s = -np.log(m).diff(); rm = r.resample("ME").last().reindex(m.index).ffill(); cols = [k for k in ALL if k in m and k in rm]
gap = rm[cols].sub(rm["US"], axis=0) / 100; ret = (s[cols] + gap.shift(1) / 12).where(gap.shift(1).notna()); ret = ret[ret.index >= "2000-01-31"]; g0 = gap.shift(1).reindex(ret.index)
fin = pd.Series({k: (0.025 if k in EM else 0.01) / 12 for k in cols}); net = ret.sub(fin, axis=1)
print(f"months {len(ret)} ({ret.index[0]:%b %Y} - {ret.index[-1]:%b %Y}); currencies with data: " + " ".join(ALL[k] for k in cols) + "\nmissing: " + " ".join(ALL[k] for k in ALL if k not in cols))
def dd(z): cu = z.fillna(0).cumsum(); return (cu - cu.cummax()).min() * 100
print("\n(1) EACH CURRENCY HELD AGAINST THE DOLLAR ALL THE TIME (% a year; gross = spot + rate gap; net = after the assumed financing haircut)")
print(f"{'':5s} {'rate gap now':>12s} {'avg gap':>8s} | {'2000-26 gross':>13s} {'net':>6s} {'worst fall':>10s} | {'2010-26 net':>11s} | {'2018-26 net':>11s} | {'spot only 2010-26':>17s}")
rowsum = []
for k in sorted(cols, key=lambda k: -g0[k].mean()):
    a = ret[k].dropna(); 
    if len(a) < 60: continue
    f = lambda z: z.mean() * 1200
    print(f"{ALL[k]:5s} {gap[k].dropna().iloc[-1] * 100:+11.1f}% {g0[k].mean() * 100:+7.1f}% | {f(a):+12.1f}% {f(net[k].dropna()):+5.1f}% {dd(net[k]):+9.0f}% | {f(net[k][net.index >= '2010']):+10.1f}% | {f(net[k][net.index >= '2018']):+10.1f}% | {f(s[k][s.index >= '2010']):+16.1f}%")
emc = [k for k in cols if k in EM]; hy = ret[emc]
print("\n(2) BY SIZE OF THE RATE GAP at the start of the month (all currency-months pooled; % a year)")
for lo, hi in ((-99, 0), (0, 0.01), (0.01, 0.03), (0.03, 0.06), (0.06, 0.10), (0.10, 9)):
    mk = (g0[cols] > lo) & (g0[cols] <= hi); z = ret[cols].where(mk); zn = net[cols].where(mk); n = int(mk.sum().sum())
    if n < 50: continue
    by = lambda a: zn[(zn.index >= a)].stack().mean() * 1200
    print(f"  gap {lo * 100:+4.0f}% to {hi * 100:+4.0f}%: {n:5d} currency-months | gross {z.stack().mean() * 1200:+5.1f}% | net {zn.stack().mean() * 1200:+5.1f}% | spot part {s[cols].where(mk).stack().mean() * 1200:+5.1f}% | 2010-26 net {by('2010'):+5.1f}% | 2018-26 net {by('2018'):+5.1f}%")
big = net[cols].where(g0[cols] > 0.03).mean(axis=1)                             # equal-weight basket of every currency whose gap is above 3 points
print(f"\n   Basket: every currency with a gap above 3 points, equal weight, net: 2000-26 {big.mean() * 1200:+.1f}% a year, 2010-26 {big[big.index >= '2010'].mean() * 1200:+.1f}%, 2018-26 {big[big.index >= '2018'].mean() * 1200:+.1f}%; worst fall {dd(big):.0f}%; months held {big.notna().mean():.0%}; average names {(g0[cols] > 0.03).sum(axis=1).mean():.1f}")
v = pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]; v = pd.to_numeric(v, errors="coerce").resample("ME").last(); calm = (v < v.rolling(12).mean()).shift(1).reindex(big.index)
idx = big.fillna(0).cumsum(); own = (idx > idx.rolling(10).mean()).shift(1)
print("\n(3) RISK-ON AGAINST RISK-OFF (the gap-above-3 basket, net, % a year)")
for lab, mk in (("VIX below its 12-month average", calm == True), ("VIX above its 12-month average", calm == False), ("basket above its own 10-month average", own == True), ("basket below its own 10-month average", own == False)):
    z = big[mk.reindex(big.index).fillna(False)]; print(f"  {lab:38s} {len(z):4d} months | {z.mean() * 1200:+5.1f}% a year | 2010-26 {z[z.index >= '2010'].mean() * 1200:+5.1f}% | 2018-26 {z[z.index >= '2018'].mean() * 1200:+5.1f}% | worst month {z.min() * 100:+.1f}%")
for lab, sw in (("held only when VIX is below its average", calm == True), ("held only when the basket is above its 10-month average", own == True), ("both", (calm == True) & (own == True))):
    z = big.where(sw.reindex(big.index).fillna(False), 0.0); print(f"  SWITCHED, {lab:52s} {z.mean() * 1200:+5.1f}% a year | 2010-26 {z[z.index >= '2010'].mean() * 1200:+5.1f}% | 2018-26 {z[z.index >= '2018'].mean() * 1200:+5.1f}% | worst fall {dd(z):.0f}% (unswitched {dd(big):.0f}%) | in the market {(z != 0).mean():.0%}")
print("\n(4) THE BASKET'S TEN WORST MONTHS: " + ", ".join(f"{t:%b %Y} {x * 100:+.1f}%" for t, x in big.nsmallest(10).items()))
print("    by year, net %: " + ", ".join(f"{y} {z.sum() * 100:+.0f}" for y, z in big.groupby(big.index.year)))
print("\n    Currencies IG is known to quote as spread bets from our own scan: USD/MXN, USD/ZAR, USD/TRY (others to be confirmed).")
for k in ("MX", "ZA", "TR"):
    if k in cols: z = net[k].where(g0[k] > 0.03); print(f"    {ALL[k]} when its gap is above 3 points: net {z.mean() * 1200:+.1f}% a year (2010-26 {z[z.index >= '2010'].mean() * 1200:+.1f}%, 2018-26 {z[z.index >= '2018'].mean() * 1200:+.1f}%), worst fall {dd(z):.0f}%, by year " + " ".join(f"{str(y)[2:]}:{q.sum() * 100:+.0f}" for y, q in z[z.index >= '2014'].groupby(z[z.index >= '2014'].index.year)))
# ---- (5) added after reading (1)-(4): the dollar itself is the leak (every currency lost to the dollar 2010-26), so measure carry with the dollar taken out.
print("\n(5) DOLLAR-NEUTRAL: long the high-yielders, short the low-yielders (equal weight each side; net of the assumed financing on BOTH sides and 10bp/2bp turnover)")
def ls(longmask, nshort=3, sw=None):
    out = []; prev = None
    for t in ret.index:
        g = g0.loc[t, cols].dropna(); g = g[ret.loc[t, g.index].notna()]
        if len(g) < 8: out.append(np.nan); continue
        lo = list(g.nsmallest(nshort).index); hi = [k for k in longmask(g) if k not in lo]
        if not hi or (sw is not None and not bool(sw.get(t, False))): out.append(0.0); prev = None; continue
        w = {**{k: 1 / len(hi) for k in hi}, **{k: -1 / len(lo) for k in lo}}; x = sum(w[k] * ret.loc[t, k] for k in w) - sum(abs(w[k]) * fin[k] for k in w)
        to = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {})); x -= to * 0.0006; prev = w; out.append(x)
    return pd.Series(out, index=ret.index)
both = ((calm == True) & (own == True))
for lab, z in (("top 3 by rate gap v bottom 3", ls(lambda g: list(g.nlargest(3).index))), ("every gap above 6 points v bottom 3", ls(lambda g: list(g[g > 0.06].index))), ("every gap above 3 points v bottom 3", ls(lambda g: list(g[g > 0.03].index))),
               ("top 3 v bottom 3, risk-on months only", ls(lambda g: list(g.nlargest(3).index), sw=both)), ("gap above 6 v bottom 3, risk-on months only", ls(lambda g: list(g[g > 0.06].index), sw=both))):
    m_ = z.dropna(); t_ = lambda a: a.mean() / a.std() * len(a) ** .5 if a.std() > 0 else 0
    print(f"  {lab:44s} {m_.mean() * 1200:+5.1f}% a year (t {t_(m_):+.1f}) | 2000-09 {m_[m_.index < '2010'].mean() * 1200:+5.1f}% | 2010-17 {m_[(m_.index >= '2010') & (m_.index < '2018')].mean() * 1200:+5.1f}% | 2018-26 {m_[m_.index >= '2018'].mean() * 1200:+5.1f}% (t {t_(m_[m_.index >= '2018']):+.1f}) | worst fall {dd(m_):.0f}% | worst month {m_.min() * 100:+.1f}% | in the market {(m_ != 0).mean():.0%}")
    if lab.startswith("top 3 by"): print("      by year: " + ", ".join(f"{str(y)[2:]}:{q.sum() * 100:+.0f}" for y, q in m_.groupby(m_.index.year)))
t = ret.index[-1]; g = g0.loc[t, cols].dropna(); print("  now: highest gaps " + ", ".join(f"{ALL[k]} {v * 100:+.1f}" for k, v in g.nlargest(4).items()) + "; lowest " + ", ".join(f"{ALL[k]} {v * 100:+.1f}" for k, v in g.nsmallest(4).items()))
