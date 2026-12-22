import numpy as np, pandas as pd, os, warnings; warnings.filterwarnings("ignore")
Z=pd.read_csv("runs/research/value_wide_panel.csv.gz",parse_dates=["date"]).sort_values(["ticker","date"])
SP=pd.read_csv("data_fund/wide_px/splits.csv",parse_dates=["date"])
ANN=["10-K","10-K/A","10-KT","20-F","20-F/A","40-F"]
def load(t):
    p=f"data_fund/{t}.csv.gz"; p=p if os.path.exists(p) else f"data_fund/wide/{t}.csv.gz"
    d=pd.read_csv(p); 
    for c in ("start","end","filed"): d[c]=pd.to_datetime(d[c],errors="coerce")
    return d
out=[]; la=[]; meta=[]
for t,G in Z.groupby("ticker"):
    try: d=load(t)
    except Exception as e: meta.append((t,"nofile",None,None)); continue
    a=d[d.form.isin(ANN)]
    units=a[a.tag.isin(["OperatingIncomeLoss","NetIncomeLoss","Assets","ProfitLoss"])].unit.value_counts()
    meta.append((t,"|".join(sorted(set(a.form))), units.index[0] if len(units) else None, "|".join(units.index)))
    # independent shares: cover-page count, else balance-sheet count, any form, latest filed <= date
    s=d[d.tag=="EntityCommonStockSharesOutstanding"]; src="dei"
    if s.empty: s=d[d.tag=="CommonStockSharesOutstanding"]; src="bs"
    G=G[["date","ticker","band","mcap","px","opx","f"]].copy()
    if len(s):
        s=s.sort_values(["filed","end"]).groupby("filed").agg(ish=("val","last"),ishsum=("val",lambda v:v[s.loc[v.index,"end"]==s.loc[v.index,"end"].max()].drop_duplicates().sum())).reset_index()
        spl=SP[SP.ticker==t].set_index("date").ratio
        G=pd.merge_asof(G,s,left_on="date",right_on="filed"); 
        fac=np.array([float(spl[(spl.index>f)&(spl.index<=dd)].prod()) if pd.notna(f) else np.nan for f,dd in zip(G.filed,G.date)])
        G["imcap"]=G.ish*fac*G.px; G["imcap_sum"]=G.ishsum*fac*G.px; G["shsrc"]=src; G["shage"]=(G.date-G.filed).dt.days
    out.append(G)
    # look-ahead: match opx to OperatingIncomeLoss annual value, earliest filing of that value
    fl=a[a.start.notna()]; fl=fl[(fl.end-fl.start).dt.days.between(340,385)]
    op=fl[fl.tag=="OperatingIncomeLoss"].groupby(["end","val"]).filed.min().reset_index()
    ni=fl[fl.tag.isin(["NetIncomeLoss","ProfitLoss","NetIncomeLossAvailableToCommonStockholdersBasic","IncomeLossFromContinuingOperations"])].groupby("end").filed.min()
    ta=a[a.start.isna()&(a.tag=="Assets")].groupby("end").filed.min(); av=pd.concat([ni,ta]).groupby(level=0).min().sort_values()
    for (dt,ox),g in G.groupby(["date","opx"]):
        m=op[np.isclose(op.val,ox,rtol=1e-9,atol=1)]
        newest=av[av<=dt]; nend=newest.index.max() if len(newest) else pd.NaT
        if m.empty: la.append((t,dt,ox,None,None,nend,"derived/nomatch"))
        else:
            ok=m[m.filed<=dt]
            if ok.empty: la.append((t,dt,ox,m.end.min(),m.filed.min(),nend,"LOOKAHEAD"))
            else: e=ok.end.max(); la.append((t,dt,ox,e,ok[ok.end==e].filed.min(),nend,"ok"))
O=pd.concat(out,ignore_index=True); O.to_pickle("runs/research/checker438/indep_mcap.pkl")
LA=pd.DataFrame(la,columns=["ticker","date","opx","fy_end","filed","newest_end_avail","status"]); LA.to_pickle("runs/research/checker438/lookahead.pkl")
pd.DataFrame(meta,columns=["ticker","forms","unit","units"]).to_csv("runs/research/checker438/meta.csv",index=False)
print(len(O),len(LA))
