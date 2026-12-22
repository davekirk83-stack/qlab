import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
pd.set_option("display.width",250); pd.set_option("display.max_columns",30); pd.set_option("display.max_rows",200)
O=pd.read_pickle("runs/research/checker438/indep_mcap.pkl"); LA=pd.read_pickle("runs/research/checker438/lookahead.pkl"); meta=pd.read_csv("runs/research/checker438/meta.csv").set_index("ticker")
Z=pd.read_csv("runs/research/value_wide_panel.csv.gz",parse_dates=["date"]).sort_values(["ticker","date"]).reset_index(drop=True)
O=O.sort_values(["ticker","date"]).reset_index(drop=True); assert (O.ticker.values==Z.ticker.values).all() and (O.date.values==Z.date.values).all()
SP=pd.read_csv("data_fund/wide_px/splits.csv",parse_dates=["date"]); SPd={t:g.set_index("date").ratio for t,g in SP.groupby("ticker")}
K=O[["ticker","filed"]].drop_duplicates().dropna(); K["fac"]=[float(SPd[t][SPd[t].index>f].prod()) if t in SPd else 1.0 for t,f in zip(K.ticker,K.filed)]; O=O.merge(K,on=["ticker","filed"],how="left")
# prices in monthly_raw are split-adjusted to today (Yahoo close), so scale the filed count by ALL later splits
Z["imcap"]=(O.ish*O.fac*O.px).values; Z["imsum"]=(O.ishsum*O.fac*O.px).values; Z["shage"]=O.shage.values; Z["unit"]=Z.ticker.map(meta.unit); Z["forms"]=Z.ticker.map(meta.forms)
Z["foreign"]=Z.forms.fillna("").str.contains("20-F|40-F"); Z["r"]=Z.mcap/Z.imcap; Z["r2"]=Z.mcap/Z.imsum
MB="MICRO $50-300m"
print("== 2a jumps"); g=Z.groupby("ticker"); mr=Z.mcap/g.mcap.shift(1); pr=Z.px/g.px.shift(1); consec=(Z.date-g.date.shift(1)).dt.days<35
J=consec&((mr>3)|(mr<1/3))&(pr.between(.7,1.3)); print("jump rows",J.sum(),"tickers",Z[J].ticker.nunique(),"by band",Z[J].band.value_counts().to_dict()); print(Z[J].assign(mr=mr[J]).sort_values("mr")[["date","ticker","band","mcap","px","mr","r"]].iloc[::max(1,J.sum()//25)])
print("== 2b independent share count (cover page) x price; fresh count (<=400d old)")
F=Z[Z.imcap.notna()&(Z.shage<=400)]; print("rows comparable",len(F),"of",len(Z))
for b,G in F.groupby("band"): print(b,"median ratio %.2f"%G.r.median(),"| >3x: %.2f%%  <1/3: %.2f%% | 500-2000x: %d rows / %d tickers; 1/2000-1/500: %d rows"%(100*(G.r>3).mean(),100*(G.r<1/3).mean(),G.r.between(500,2000).sum(),G[G.r.between(500,2000)].ticker.nunique(),G.r.between(1/2000,1/500).sum()), "| foreign share of >3x: %.0f%%"%(100*G[G.r>3].foreign.mean()))
bad=(Z.imcap.notna()&(Z.shage<=400)&((Z.r>3)|(Z.r<1/3))); bad2=bad&~((Z.r2<=3)&(Z.r2>=1/3))  # excuse multi-class where sum of classes agrees
print("bad rows",bad.sum(),"after multi-class excuse",bad2.sum(),"= %.2f%% of panel; tickers"%(100*bad2.mean()),Z[bad2].ticker.nunique(),"; domestic only",(bad2&~Z.foreign).sum(),Z[bad2&~Z.foreign].ticker.nunique())
print("micro bad rows",(bad2&(Z.band==MB)).sum(),"of",(Z.band==MB).sum(),"; micro rows where indep mcap would be outside 50-300m (band misassignment, fresh counts): %.1f%%"%(100*(~Z[(Z.band==MB)&Z.imsum.notna()&(Z.shage<=400)].imsum.between(5e7,3e8)).mean()))
print("worst tickers:",Z[bad2].groupby("ticker").agg(n=("r","size"),r=("r","median"),foreign=("foreign","first")).sort_values("n",ascending=False).head(25).round(3).to_dict("index"))
print("mcap>1e12 rows by ticker:",Z[Z.mcap>4e12].groupby("ticker").mcap.agg(["size","max"]).to_dict("index"))
print("non-USD reporters: tickers",(meta.unit.reindex(Z.ticker.unique())!="USD").sum(),"rows %.1f%%"%(100*(Z.unit!="USD").mean()),"; micro rows %.1f%%"%(100*(Z[Z.band==MB].unit!="USD").mean()),"; foreign-form rows by band %",(100*Z.groupby("band").foreign.mean()).round(1).to_dict())
M=Z[Z.band==MB]; print("micro lists share non-USD: F7-9 %.1f%% MAGIC5 %.1f%% ACQ5 %.1f%% ; foreign: F7-9 %.1f%% MAGIC5 %.1f%% ACQ5 %.1f%%"%tuple(100*x for x in [(M[M.f>=7].unit!="USD").mean(),(M[M.mf_pct<=.2].unit!="USD").mean(),(M[M.acq_pct<=.2].unit!="USD").mean(),M[M.f>=7].foreign.mean(),M[M.mf_pct<=.2].foreign.mean(),M[M.acq_pct<=.2].foreign.mean()]))
last=Z[Z.date==Z.date.max()].set_index("ticker"); rng=np.random.default_rng(438); sm=list(rng.choice(last[last.band.isin([MB,"SMALL $300m-2bn"])].index,15,replace=False))
names=["AAPL","MSFT","XOM","JPM","KO","F","ETSY","CROX","WMT","NVDA"]+sm
print(last.reindex(names)[["band","mcap","imcap","imsum","r","px","shage","forms","unit"]].assign(mcap_bn=lambda d:d.mcap/1e9,i_bn=lambda d:d.imsum/1e9).drop(columns=["mcap","imcap","imsum"]).round(3))
def st(x): x=x.dropna(); return 1200*x.mean(), x.mean()/(x.std()/len(x)**.5)
def sc(D,m): return "%+5.1f (t %+.1f)"%st(D[m].groupby("date").ret1.mean()-D.groupby("date").ret1.mean())+" n %.0f"%D[m].groupby("date").size().median()
def rerank(D):
    D=D.copy(); e=D.mf_pct.notna(); D.loc[e,"mf_pct"]=D[e].groupby("date").mf_pct.rank(pct=True); D.loc[e,"acq_pct"]=D[e].groupby("date").acq_pct.rank(pct=True); return D
def line(lab,D): D=rerank(D); print(f" micro {lab}: rows {len(D)} | MAGIC5",sc(D,D.mf_pct<=.2),"| MAGIC10",sc(D,D.mf_pct<=.1),"| ACQ5",sc(D,D.acq_pct<=.2),"| F7-9",sc(D,D.f>=7))
print("== 2c micro results after drops"); badt=set(Z[bad2].ticker); jt=set(Z[J].ticker)
line("base",M); line("drop bad share-months + jump rows",M[~(bad2|J)[M.index]]); line("drop every ticker ever flagged",M[~M.ticker.isin(badt|jt)]); line("USD 10-K filers only",M[(M.unit=="USD")&~M.foreign]); line("USD, unflagged, indep mcap also 50-300m",M[(M.unit=="USD")&~M.foreign&~M.ticker.isin(badt|jt)&M.imsum.between(5e7,3e8)])
print("== 3 look-ahead"); print(LA.status.value_counts().to_dict()); ok=LA[LA.status=="ok"]; print("ok rows: filed<=date all:",(ok.filed<=ok.date).all(),"; uses newest available fiscal year: %.2f%%"%(100*(ok.fy_end==ok.newest_end_avail).mean()),"; older than newest: %d, 'newer' than newest: %d"%((ok.fy_end<ok.newest_end_avail).sum(),(ok.fy_end>ok.newest_end_avail).sum()),"; median days filed->date",(ok.date-ok.filed).dt.days.median(),"max",(ok.date-ok.filed).dt.days.max())
bl=LA[LA.status=="LOOKAHEAD"]; print("LOOKAHEAD rows",len(bl),"tickers",bl.ticker.nunique(),"median days early",(bl.filed-bl.date).dt.days.median()); print(bl.groupby("ticker").size().sort_values(ascending=False).head(10).to_dict())
lam=LA.merge(Z[["ticker","date","band","f","mf_pct","acq_pct"]],on=["ticker","date"]); print("lookahead share by band %:",(100*lam.groupby("band").status.apply(lambda s:(s=="LOOKAHEAD").mean())).round(2).to_dict(),"; derived/nomatch %:",(100*lam.groupby("band").status.apply(lambda s:(s!="ok").mean())).round(1).to_dict())
s20=LA[LA.status!="derived/nomatch"].sample(20,random_state=438); print(s20.assign(lag=(s20.date-s20.filed).dt.days)[["ticker","date","opx","fy_end","filed","newest_end_avail","lag","status"]].to_string())
lk=set(zip(bl.ticker,bl.date)); keep=~pd.Series(list(zip(M.ticker,M.date)),index=M.index).isin(lk); line("drop look-ahead rows",M[keep])
