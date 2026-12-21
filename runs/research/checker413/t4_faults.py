import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker413")
from lib2 import *
P = load_panels()
def run(title, c, ks, Fc=None, valid=None, **kw):
    print(f"\n## {title}"); sg = signals(c); F = fwd(c if Fc is None else Fc, 5, 1)
    for k in ks: print(f" {k:9s} {line(sg[k], F, L=15, valid=valid, **kw)}")
    return sg, F
def destale(c):  # drop bars whose close equals the previous close, market by market
    return pd.DataFrame({k: (lambda s: s[s.diff() != 0])(c[k].dropna()) for k in c.columns})
# ---- commodities: where does the removal of big days bite - signal or outcome?
c = P["commodities"]; rr = c.pct_change(fill_method=None); thr = rr.abs().quantile(.99)
cclean = (1+rr.where(rr.abs().le(thr, axis=1), 0.0).fillna(0)).cumprod().where(c.notna())
print("# COMMODITIES: top-1% |daily move| days removed from ...")
sgr, sgc = signals(c), signals(cclean); Fr, Fc_ = fwd(c, 5, 1), fwd(cclean, 5, 1)
for k in ["DIP_DN","LOW50","HIGH50"]:
    print(f" {k:9s} outcomes only  {line(sgr[k], Fc_, L=15)}"); print(f" {'':9s} signals only   {line(sgc[k], Fr, L=15)}")
big = rr.abs().gt(thr, axis=1)
print(" share of DIP_DN signal days that are themselves a top-1%% day: %.1f%% (all days 1.0%%); of LOW50: %.1f%%; of HIGH50: %.1f%%" % tuple(100*(big & sgr[k]).values.sum()/sgr[k].values.sum() for k in ["DIP_DN","LOW50","HIGH50"]))
for k in ["DIP_DN","LOW50","HIGH50"]:
    s = sgr[k]; ret = rr.where(big)
    # big-day sign on the signal day and in the outcome window (bars +2..+6 after signal)
    win = sum(percol(rr.where(big).fillna(0), lambda x, j=j: x.shift(-j)) for j in range(2, 7))*100
    print(f" {k:9s} avg contribution of top-1% days inside the outcome window: after signal {win.where(s).stack().mean():+.3f}%  all days {win.where(Fr.notna()).stack().mean():+.3f}%   | mean big-day move ON the signal day {100*ret.where(s).stack().mean():+.2f}%")
run("COMMODITIES de-staled (zero-change bars dropped)", destale(c), ["DIP_DN","LOW50","HIGH50"])
# ---- indices: ASX stamping, stale bars
ci = P["indices"]; KI = ["DIP","DIP_DN","LOW50","RSI14_30","HIGH50"]
raw = pd.read_csv(ROOT+"data_daily/ASX.csv", index_col=0); ts = pd.to_datetime(raw.index, utc=True)
d0 = ts.tz_localize(None).normalize()
print(f"\n# INDICES. ASX file: {len(raw)} rows; {np.mean(ts.hour>=12)*100:.0f}% stamped 12:00 UTC or later (carry previous date); duplicate dates after normalising (rows silently dropped): {d0.duplicated().sum()}; weekend-dated rows: {(d0.dayofweek>=5).sum()}")
r = ci.pct_change(fill_method=None)
print(" zero-return share per index: " + "  ".join(f"{k} {np.mean(r[k].dropna()==0)*100:.1f}%" for k in ci.columns))
print(" rows per index: " + "  ".join(f"{k} {ci[k].notna().sum()}" for k in ci.columns))
run("INDICES as claimed", ci, KI)
run("INDICES with ASX dates corrected (+1 day on late-stamped rows)", P["indices_asxfix"], KI)
run("INDICES without ASX", ci.drop(columns="ASX"), KI)
run("INDICES de-staled", destale(ci), KI)
run("INDICES: US only (SPX NDX DJI RUT)", ci[["SPX","NDX","DJI","RUT"]], KI)
run("INDICES: ex-US 12", ci.drop(columns=["SPX","NDX","DJI","RUT"]), KI)
# equal-weight basket view: one observation per date (kills cross-market double counting)
# ---- shares: survivorship
cs = P["shares"]; KS = ["DIP","DIP_DN","LOW50","RUN","HIGH50","RSI14_70"]
m = pd.read_csv(ROOT+"data_stocks_sp500_membership.csv", parse_dates=["start_date","end_date"])
cur = set(m[m.end_date.isna()].ticker); ever = set(m.ticker); have = set(cs.columns)
print(f"\n# SHARES. price files: {len(have)}; of them current S&P members: {len(have & cur)}; ex-members with prices: {len((have & ever) - cur)}; not in membership file at all: {len(have - ever)}")
mem = pd.DataFrame(False, index=cs.index, columns=cs.columns)
for t, a, b in m.itertuples(index=False):
    if t in mem.columns: mem.loc[(mem.index >= a) & (mem.index <= (b if pd.notna(b) else cs.index[-1])), t] = True
for d in ["2005-06-30","2008-06-30","2012-06-29","2016-06-30","2020-06-30","2024-06-28"]:
    D = pd.Timestamp(d); inm = m[(m.start_date <= D) & (m.end_date.isna() | (m.end_date >= D))].ticker.unique()
    print(f" {d}: members then {len(inm)}; with a price file {len(set(inm) & have)} ({100*len(set(inm) & have)/len(inm):.0f}%); price files trading that day {int(cs.loc[:D].iloc[-1].notna().sum())}, of which members then {int((mem.loc[:D].iloc[-1] & cs.loc[:D].iloc[-1].notna()).sum())}")
F = fwd(cs, 5, 1); ann = lambda x: ((1+x/100)**(252/5)-1)*100
yr = F.index.year
print(" all-days average 5d move by period (annualised): " + "  ".join(f"{a}-{b}: {np.nanmean(F[(yr>=a)&(yr<=b)].values):.3f}% ({ann(np.nanmean(F[(yr>=a)&(yr<=b)].values)):.1f}%/yr)" for a, b in [(2005,2009),(2010,2017),(2018,2026),(2022,2026)]))
spx = P["indices"]["SPX"]; print(f" S&P 500 price index over the same span: {((spx.iloc[-1]/spx.loc['2005-01-03':].iloc[0])**(1/21.95)-1)*100:.1f}%/yr (plus ~2% dividends)")
sg, F = run("SHARES as claimed (today's list, whole history)", cs, KS)
print("\n## SHARES, only days on which the share was an S&P member at the time (still survivors only)")
for k in KS: print(f" {k:9s} {line(sg[k], F, L=15, valid=mem)}")
print("\n## SHARES, only days BEFORE the share was in the index (chosen with hindsight: known to have grown into it)")
for k in KS: print(f" {k:9s} {line(sg[k], F, L=15, valid=~mem)}")
r = cs.pct_change(fill_method=None)
z = (r == 0).sum().sum()/r.notna().sum().sum()
print(f"\n zero-return share, shares: {z*100:.2f}%; shares with >5% zero-return days: {[k for k in cs.columns if (r[k].dropna()==0).mean()>.05]}; |daily move|>50%: {int((r.abs()>.5).sum().sum())} bars")
run("SHARES de-staled", destale(cs), ["DIP","RUN","HIGH50"])
Fw = F.clip(-25, 25)
print("\n## SHARES, outcomes capped at +/-25%")
for k in KS: print(f" {k:9s} {line(sg[k], Fw, L=15)}")
