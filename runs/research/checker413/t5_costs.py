import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker413")
from lib2 import *
P = load_panels()
spx = P["indices"]["SPX"].dropna(); s0 = spx.loc["2005-01-03":]
print(f"S&P 500 price index 2005-01 to {s0.index[-1].date()}: {((s0.iloc[-1]/s0.iloc[0])**(365.25/(s0.index[-1]-s0.index[0]).days)-1)*100:.1f}%/yr price only; my share panel's all-days average is 0.338%/5d = 18.6%/yr")
# ---------- shares long-short
cs = P["shares"]; sg = signals(cs); F = fwd(cs, 5, 1)
m = pd.read_csv(ROOT+"data_stocks_sp500_membership.csv", parse_dates=["start_date","end_date"])
mem = pd.DataFrame(False, index=cs.index, columns=cs.columns)
for t, a, b in m.itertuples(index=False):
    if t in mem.columns: mem.loc[(mem.index >= a) & (mem.index <= (b if pd.notna(b) else cs.index[-1])), t] = True
print("\n# SHARES long RSI(2)<10 / short RSI(2)>90, equal weight, enter next close, hold 5 days. Cost 0.10% per side per leg = 0.40% per long-short round trip")
def ls(valid, tag):
    ok = F.notna() & valid
    L = F.where(sg["DIP"] & ok).mean(axis=1); S = F.where(sg["RUN"] & ok).mean(axis=1); A = F.where(ok).mean(axis=1)
    d = (L - S).dropna(); nl = (sg["DIP"] & ok).sum(axis=1).reindex(d.index); ns = (sg["RUN"] & ok).sum(axis=1).reindex(d.index)
    for nm, a, b in [("all", None, None), ("2005-09", "2005", "2009"), ("2010-17", "2010", "2017"), ("2018-26", "2018", "2026"), ("last5", "2021-12-21", None)]:
        x = d.loc[a:b]; print(f" {tag:22s} {nm:8s} dates={len(x):5d} avg names L/S {nl.loc[a:b].mean():4.0f}/{ns.loc[a:b].mean():4.0f} | long leg {L.reindex(x.index).mean():6.3f}  short leg {S.reindex(x.index).mean():6.3f}  market {A.reindex(x.index).mean():6.3f} | GROSS L-S per trade {x.mean():6.3f}% (t_NW {nw_t(x,15):5.2f}, wins {100*(x>0).mean():.0f}%) | NET after 0.40% {x.mean()-0.40:6.3f}% | net if 0.05%/side {x.mean()-0.20:6.3f}%")
    # pooled per-name version
    pl = np.nanmean(F.where(sg["DIP"] & ok).values) - np.nanmean(F.where(sg["RUN"] & ok).values)
    print(f" {tag:22s} pooled per-name (every signal one trade): gross {pl:.3f}%  net {pl-0.40:.3f}%")
ls(True, "today's list")
ls(mem, "members at the time")
# ---------- long-only single-market trades, non-overlapping
def trades(c, s, h=5):
    """one position per market at a time: signal at close t, buy close t+1, sell close t+1+h; signals while in a trade are skipped."""
    out = []
    for k in c.columns:
        p = c[k].dropna(); sv = s[k].reindex(p.index).fillna(False).values; pv = p.values; i = 0; n = len(pv)
        while i < n - h - 1:
            if sv[i]:
                out.append((p.index[i+1], k, (pv[i+1+h]/pv[i+1]-1)*100)); i += 1 + h
            else: i += 1
    return pd.DataFrame(out, columns=["date","mkt","ret"]).set_index("date").sort_index()
def report(c, name, ks, costs=(0.03, 0.06, 0.10, 0.20)):
    sgx = signals(c); Fx = fwd(c, 5, 1); base = np.nanmean(Fx.values)
    print(f"\n# {name}: long only, one trade per market at a time, 5-day hold. Buy-and-hold average 5 days = {base:.3f}%. Costs are per ROUND TRIP")
    for k in ks:
        t = trades(c, sgx[k])
        for nm, a, b in [("all", None, None), ("2000-09", "2000", "2009"), ("2010-17", "2010", "2017"), ("2018-26", "2018", "2026"), ("last5", "2021-12-21", None)]:
            x = t.ret.loc[a:b]
            if len(x) < 20: continue
            bb = np.nanmean(Fx.loc[a:b].values)
            mon = x.groupby(x.index.to_period("M")).mean()
            print(f" {k:9s} {nm:8s} trades={len(x):5d} gross {x.mean():6.3f}% (median {x.median():6.3f}, wins {100*(x>0).mean():.0f}%, t on monthly means {mon.mean()/mon.std()*np.sqrt(len(mon)):5.2f}) v hold {bb:6.3f} | net " + "  ".join(f"@{cst:.2f}: {x.mean()-cst:6.3f}" for cst in costs) + f" | excess over hold after 0.10: {x.mean()-0.10-bb:6.3f}")
report(P["indices"], "INDICES", ["DIP","DIP_DN","LOW50","RSI14_30"])
report(P["indices"][["SPX","NDX","DJI","RUT"]], "US INDICES only", ["DIP","RSI14_30"])
report(P["commodities"], "COMMODITY FUTURES (unadjusted series - not a return anyone earns)", ["DIP_DN","LOW50","RSI14_30"])
report(P["etf"], "COMMODITY FUNDS (ETF_ files - what can be held)", ["DIP_DN","LOW50","RSI14_30"])
c = P["crypto"]; sgc = signals(c)
print("\n# CRYPTO extra: 50-day high, sub-periods"); 
for nm, a, b in [("2014-19", "2014", "2019-12-31"), ("2020-21", "2020", "2021-12-31"), ("2022-26", "2022", None)]:
    for k in ["HIGH50","RSI14_70","DIP","LOW50"]: print(f" {nm} {k:9s} {line(sgc[k], fwd(c,5,1), L=15, start=a, end=b)}")
