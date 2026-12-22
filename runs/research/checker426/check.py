"""Checker 426 - independent rebuild of the 'bad week' flag on index dip books. Own code, no imports from src/research."""
import numpy as np, pandas as pd, sys
IDX = ["AEX","ASX","CAC","DAX","DJI","FTSE","HSI","IBEX","KOSPI","N225","NDX","RUT","SMI","SPX","STOXX50","TSX"]
US2 = ["SPX","NDX"]
def load(m, local=False):
    d = pd.read_csv(f"data_daily/{m}.csv", index_col=0); ix = pd.to_datetime(d.index, utc=True)
    if local and m == "ASX": ix = ix + pd.Timedelta(hours=10)   # Sydney session opens 23:00/00:00 UTC -> local calendar date
    d.index = ix.tz_localize(None).normalize(); d = d[~d.index.duplicated()].dropna(subset=["close"]).astype(float); return d
def wilder(c, n):
    x = c.diff(); u = x.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + u/dn.replace(0, np.nan))
def prevweek_ret(c):
    """for each day: close-to-close return of the last COMPLETED Sat-Fri week before the day's own week (no look-ahead: built from week ids only)."""
    wid = c.index.to_period("W-FRI"); wk = c.groupby(wid).last(); wr = wk.pct_change(); prev = wr.shift(1)   # prev[w] = return of week w-1
    return pd.Series(prev.reindex(wid).values, index=c.index)
def net(c, idx, i, j, cost): return c[j]/c[i] - 1 - cost - 0.07*(idx[j]-idx[i]).days/365.0
def build(local=False, cost=0.0003):
    rows = []
    for m in IDX:
        d = load(m, local); c = d.close; cv = c.values; idx = d.index; n = len(c)
        ma = c.rolling(200).mean().values; r4 = wilder(c, 4).values; pw = prevweek_ret(c).values; dret = c.pct_change().values
        dow = idx.dayofweek
        for i in range(1, n-1):                                   # TT
            if dow[i] == 0 and cv[i] < cv[i-1]:
                rows.append(("TT", m, idx[i], net(cv, idx, i, i+1, cost), cv[i+1]/cv[i]-1, pw[i], bool(cv[i] < ma[i]), bool(np.isnan(ma[i])), dret[i], (idx[i+1]-idx[i]).days))
        for book, side in (("RSI4", 1), ("RSI4D", -1)):          # RSI(4) dip, above / below the 200-day
            i = 1
            while i < n:
                ok = (not np.isnan(ma[i])) and r4[i] < 25 and ((cv[i] > ma[i]) if side == 1 else (cv[i] < ma[i]))
                if ok:
                    j = i; k = 0
                    while j + 1 < n:
                        j += 1; k += 1
                        if r4[j] > 55 or k >= 10: break
                    if j == i or not (r4[j] > 55 or k >= 10): break  # open at end of data
                    rows.append((book, m, idx[i], net(cv, idx, i, j, cost), cv[j]/cv[i]-1, pw[i], bool(cv[i] < ma[i]), False, dret[i], (idx[j]-idx[i]).days)); i = j + 1
                else: i += 1
    T = pd.DataFrame(rows, columns=["book","mkt","t","r","gross","pw","below","noma","dret","nights"]); T["yr"] = T.t.dt.year
    T["per"] = np.where(T.yr <= 2009, "00-09", np.where(T.yr <= 2017, "10-17", "18-26")); return T
def desc(x):
    if len(x) == 0: return "n 0"
    return f"n {len(x):5d} {1e4*x.r.mean():+7.1f}bp win {100*(x.r>0).mean():3.0f}% | " + " ".join(f"{k} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items())
def ydiff(a, o):
    dl = (a.groupby("yr").r.mean() - o.groupby("yr").r.mean()).dropna(); return f"yearly diff {1e4*dl.mean():+.1f}bp t {dl.mean()/(dl.std()/len(dl)**.5):+.2f} yrs+ {(dl>0).sum()}/{len(dl)}"
def curve(x, nm, yrs):
    if len(x) == 0: return 0, 0
    s = x.groupby("t").r.sum() / nm; eq = (1 + s).cumprod(); dd = (eq/eq.cummax() - 1).min(); return 100*x.r.sum()/nm/yrs, 100*dd
out = []
def P(*a):
    s = " ".join(str(v) for v in a); print(s); out.append(s)
T = build(); T.to_csv("runs/research/checker426/trades.csv.gz", index=False); yrs = (T.t.max() - T.t.min()).days/365.25
T["flag"] = T.pw < -0.02
P("## 1 Reproduction (UTC-date convention as original)")
for lab, mk in (("SPX+NDX", US2), ("all 16", IDX)):
    for b in ("TT", "TT_below200", "RSI4", "RSI4D"):
        x = T[(T.book == b.split("_")[0]) & T.mkt.isin(mk)]
        if b == "TT_below200": x = x[x.below]
        a, o = x[x.flag], x[~x.flag]
        P(f"{lab:8s} {b:11s} flagged {desc(a)}\n{'':20s} rest    {desc(o)}\n{'':20s} {ydiff(a,o)}; worst flagged {100*a.r.min():+.1f}%")
P("\n## 2 Look-ahead / calendar")
tt = T[T.book == "TT"]
P("TT entries by weekday (UTC date):", tt.groupby("mkt").t.apply(lambda s: s.dt.dayofweek.eq(0).all()).all(), "| nights held distribution SPX+NDX:", tt[tt.mkt.isin(US2)].nights.value_counts().sort_index().to_dict())
for m in US2:
    d = load(m); wk = pd.Series(d.index.to_period("W-FRI"), index=d.index); hasmon = d.index.dayofweek.to_series().groupby(wk.values).min() == 0
    P(f"{m}: weeks {len(hasmon)}, weeks with no Monday session (holiday, no TT that week) {int((~hasmon).sum())}")
# flag check: recompute flag from scratch with explicit Friday (or last session) closes strictly before the entry date
d = load("SPX"); c = d.close; bad = 0; chk = 0
for t, f in tt[tt.mkt == "SPX"].set_index("t").flag.items():
    past = c[c.index < t]; lastwk = past[past.index >= t - pd.Timedelta(days=7)]; before = past[past.index < t - pd.Timedelta(days=7)]
    if len(lastwk) == 0: continue
    chk += 1; bad += int((lastwk.iloc[-1]/before.iloc[-1] - 1 < -0.02) != f)
P(f"SPX TT: flag recomputed using only closes dated before the entry Monday: {chk} checked, {bad} mismatches")
a = pd.read_csv("data_daily/ASX.csv", index_col=0); ai = pd.to_datetime(a.index, utc=True)
P("ASX bar stamps by UTC hour:", ai.hour.value_counts().to_dict(), "| UTC weekday counts:", ai.dayofweek.value_counts().sort_index().to_dict())
TL = build(local=True); TL["flag"] = TL.pw < -0.02
for lab, X in (("ASX UTC dates (original)", T), ("ASX local dates", TL)):
    x = X[(X.book == "TT") & (X.mkt == "ASX")]; P(f"{lab}: flagged {desc(x[x.flag])} | rest {desc(x[~x.flag])}")
x = TL[TL.book == "TT"]; P(f"all 16 TT with ASX on local dates: flagged {desc(x[x.flag])} | rest {desc(x[~x.flag])} | {ydiff(x[x.flag], x[~x.flag])}")
x = T[(T.book == "TT") & ~T.mkt.isin(["SPX","NDX","DJI","RUT"]) ]; P(f"12 non-US indices TT: flagged {desc(x[x.flag])} | rest {desc(x[~x.flag])} | {ydiff(x[x.flag], x[~x.flag])}")
P("\n## 3 Clustering - one observation per date")
x = T[T.book == "TT"]; fa = x[x.flag].groupby("t").r.mean(); fo = x[~x.flag].groupby("t").r.mean()
P(f"all 16 TT: flagged trades {int(x.flag.sum())} on {len(fa)} distinct Mondays (avg {x.flag.sum()/len(fa):.1f} indices/date); rest {int((~x.flag).sum())} on {len(fo)} Mondays")
P(f"date-averaged: flagged {1e4*fa.mean():+.1f}bp (t over dates {fa.mean()/(fa.std()/len(fa)**.5):+.2f}), rest {1e4*fo.mean():+.1f}bp (t {fo.mean()/(fo.std()/len(fo)**.5):+.2f})")
ya = fa.groupby(fa.index.year).mean(); yo = fo.groupby(fo.index.year).mean(); dl = (ya - yo).dropna()
P(f"per-year means of date-averages: diff {1e4*dl.mean():+.1f}bp t {dl.mean()/(dl.std()/len(dl)**.5):+.2f} yrs+ {(dl>0).sum()}/{len(dl)}")
se = (fa.var()/len(fa) + fo.var()/len(fo))**.5; P(f"two-sample (dates as obs) diff {1e4*(fa.mean()-fo.mean()):+.1f}bp t {(fa.mean()-fo.mean())/se:+.2f}")
for b in ("RSI4", "RSI4D"):
    x = T[T.book == b]; x = x.assign(wk=x.t.dt.to_period("W-FRI")); fa2 = x[x.flag].groupby("wk").r.mean(); fo2 = x[~x.flag].groupby("wk").r.mean()
    se = (fa2.var()/len(fa2) + fo2.var()/len(fo2))**.5
    P(f"all 16 {b}: flagged {int(x.flag.sum())} trades in {len(fa2)} distinct entry weeks; week-averaged flagged {1e4*fa2.mean():+.1f}bp v rest {1e4*fo2.mean():+.1f}bp, t {(fa2.mean()-fo2.mean())/se:+.2f}")
x = T[(T.book == "TT") & T.mkt.isin(US2)]; fa = x[x.flag].groupby("t").r.mean(); fo = x[~x.flag].groupby("t").r.mean(); se = (fa.var()/len(fa) + fo.var()/len(fo))**.5
P(f"SPX+NDX TT: {int(x.flag.sum())} flagged trades on {len(fa)} distinct Mondays; date-averaged flagged {1e4*fa.mean():+.1f}bp (t {fa.mean()/(fa.std()/len(fa)**.5):+.2f}) v rest {1e4*fo.mean():+.1f}bp on {len(fo)} Mondays; diff t {(fa.mean()-fo.mean())/se:+.2f}")
x = T[(T.book == "RSI4") & T.mkt.isin(US2)]; x = x.assign(wk=x.t.dt.to_period("W-FRI")); P(f"SPX+NDX RSI4 flagged: {int(x.flag.sum())} trades in {x[x.flag].wk.nunique()} distinct weeks, {x[x.flag].yr.nunique()} distinct years; by year {x[x.flag].groupby('yr').r.agg(['size','mean']).assign(mean=lambda z:(1e4*z['mean']).round(0)).to_dict('index')}")
P("\n## 4 Threshold sweep, TT (prev week < threshold): n / net bp flagged | rest")
for th in (0.0, -0.01, -0.015, -0.02, -0.03, -0.04):
    s = f"{100*th:+5.1f}%:"
    for lab, mk in (("SPX+NDX", US2), ("all16", IDX)):
        x = T[(T.book == "TT") & T.mkt.isin(mk)]; a = x[x.pw < th]; o = x[~(x.pw < th)]
        s += f"  {lab} n {len(a):4d} {1e4*a.r.mean():+6.1f} win {100*(a.r>0).mean():2.0f}% | rest {1e4*o.r.mean():+5.1f} ({' '.join(f'{1e4*v:+.0f}' for v in a.groupby('per').r.mean())})"
    P(s)
P("bands SPX+NDX (prev week return):", " ; ".join(f"[{lo:+.1f},{hi:+.1f})% n {len(a)} {1e4*a.r.mean():+.0f}bp" for lo, hi in ((-99,-4),(-4,-3),(-3,-2),(-2,-1),(-1,0),(0,1),(1,99)) for a in [T[(T.book=='TT')&T.mkt.isin(US2)&(T.pw>=lo/100)&(T.pw<hi/100)]]))
P("\n## 5 Flag v existing filters, TT on SPX+NDX")
x = T[(T.book == "TT") & T.mkt.isin(US2)]; hasma = ~x.noma
V = {"TT all": x, "flag only": x[x.flag], "below200 only": x[x.below], "flag & below200": x[x.flag & x.below], "flag & ABOVE200": x[x.flag & ~x.below & hasma],
     "below200, NOT flagged": x[x.below & ~x.flag], "Monday fell >1%": x[x.dret < -0.01], "Mon>1% & NOT flag": x[(x.dret < -0.01) & ~x.flag], "flag & Mon fall <=1%": x[x.flag & ~(x.dret < -0.01)],
     "flag OR below200": x[x.flag | x.below]}
for k, v in V.items():
    a, dd = curve(v, 2, yrs); P(f"{k:22s} {desc(v)} | worst {100*v.r.min():+.1f}% | maxDD {dd:+.1f}% | {a:+.2f}%/yr per mkt")
P("\n## 6 Years, TT flagged SPX+NDX")
a = x[x.flag]; g = a.groupby("yr").r.agg(["size","mean","sum"]); P(" ".join(f"{y}: n{int(r['size'])} {1e4*r['mean']:+.0f}" for y, r in g.iterrows()))
P(f"years with flagged trades {len(g)}, positive {int((g['mean']>0).sum())}; sum of net by year top3: {', '.join(f'{y} {100*v:+.1f}%' for y, v in g['sum'].sort_values(ascending=False).head(3).items())}; total {100*g['sum'].sum():+.1f}% (sum over both markets)")
big = a.yr.isin([2008, 2020, 2022]); P(f"2008+2020+2022: n {int(big.sum())} {1e4*a[big].r.mean():+.1f}bp | all other years: n {int((~big).sum())} {1e4*a[~big].r.mean():+.1f}bp win {100*(a[~big].r>0).mean():.0f}% t {a[~big].r.mean()/(a[~big].r.std()/(~big).sum()**.5):+.2f}")
for y in (2008, 2020, 2022): P(f"  {y}: n {int((a.yr==y).sum())} {1e4*a[a.yr==y].r.mean():+.1f}bp, rest-of-TT that year {1e4*x[(x.yr==y)&~x.flag].r.mean():+.1f}bp")
l3 = a.yr >= 2024; P(f"last 3 years (2024-26): flagged n {int(l3.sum())} {1e4*a[l3].r.mean():+.1f}bp win {100*(a[l3].r>0).mean():.0f}% | rest n {int(((x.yr>=2024)&~x.flag).sum())} {1e4*x[(x.yr>=2024)&~x.flag].r.mean():+.1f}bp")
tr = a.r.sort_values(ascending=False); P(f"flagged: top 10 trades are {100*tr.head(10).sum()/tr.sum():.0f}% of total net; median trade {1e4*a.r.median():+.1f}bp; trimmed mean (drop top/bottom 5%) {1e4*tr.iloc[int(.05*len(tr)):int(.95*len(tr))].mean():+.1f}bp")
P("\n## 7 Cost, TT flagged (net bp/trade at round-trip cost, financing kept)")
for lab, mk in (("SPX+NDX", US2), ("all 16", IDX)):
    x = T[(T.book == "TT") & T.mkt.isin(mk)]; a = x[x.flag]; o = x[~x.flag]; fin = (a.gross - a.r).mean() - 0.0003
    P(f"{lab}: gross {1e4*a.gross.mean():+.1f} financing {1e4*fin:.1f} | " + " ".join(f"{cb}bp: flagged {1e4*(a.r.mean()-(cb-3)/1e4):+.1f} rest {1e4*(o.r.mean()-(cb-3)/1e4):+.1f}" for cb in (3, 6, 10)))
x = T[(T.book == "RSI4") & T.mkt.isin(US2)]; P("RSI4 SPX+NDX flagged at 3/6/10bp:", " ".join(f"{1e4*(x[x.flag].r.mean()-(cb-3)/1e4):+.1f}" for cb in (3,6,10)))
open("runs/research/checker426/output.txt", "w").write("\n".join(out))
