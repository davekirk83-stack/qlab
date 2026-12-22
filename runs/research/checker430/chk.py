import numpy as np, pandas as pd, itertools, json, time
from scipy import stats as ss
T0=time.time()
CL={"Stock indices":"AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split(),"Crypto":["BTC","ETH"],
    "Metals and energy":["GOLD","SILVER","COPPER","OIL","NATGAS"],"Currencies":["EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD"]}
TR=["up","down"];STX=["oversold","neutral","overbought"];WK=["bad","flat","strong"];DY=["hard day","normal day"]
SN=[f"{a} / {b} / {c} week / {d}" for a in TR for b in STX for c in WK for d in DY]
H={"f1":1,"f5":5,"f20":20}
def load(n):
    d=pd.read_csv(f"data_daily/{n}.csv"); d.columns=["dt"]+list(d.columns[1:])
    d["dt"]=pd.to_datetime(d.dt,utc=True).dt.tz_localize(None).dt.normalize()
    d=d.drop_duplicates("dt").dropna(subset=["close"]).set_index("dt").sort_index(); return d.close.astype(float)
def wilder(c,n=14):
    x=c.diff().values; up=np.where(x>0,x,0.); dn=np.where(x<0,-x,0.); au=np.zeros(len(x)); ad=np.zeros(len(x)); au[0]=0; ad[0]=0
    for i in range(1,len(x)):
        au[i]=au[i-1]+(up[i]-au[i-1])/n; ad[i]=ad[i-1]+(dn[i]-ad[i-1])/n
    with np.errstate(divide="ignore",invalid="ignore"): r=100-100/(1+au/ad)
    return pd.Series(r,index=c.index)
def build(c):
    ma=c.rolling(200).mean(); r=wilder(c)
    # own week logic: week id = the Friday on/after each date
    dow=c.index.dayofweek; wid=c.index+pd.to_timedelta((4-dow)%7,unit="D")
    wk=c.groupby(wid).last(); wr=wk/wk.shift(1)-1; z=wr/wr.rolling(104).std().shift(1)
    prevz=z.shift(1)
    zz=pd.Series(prevz.reindex(wid).values,index=c.index)
    isfri=(dow==4)
    zz[isfri]=z.reindex(wid).values[isfri]
    dr=c.pct_change(); dz=dr/dr.rolling(60).std().shift(1)
    t=np.where(c>ma,0,1); s=np.where(r<30,0,np.where(r>70,2,1)); w=np.where(zz<-1,0,np.where(zz>1,2,1)); d=np.where(dz<-1,0,1)
    df=pd.DataFrame({"st":t*18+s*6+w*2+d,"f1":c.shift(-2)/c.shift(-1)-1,"f5":c.shift(-6)/c.shift(-1)-1,"f20":c.shift(-21)/c.shift(-1)-1,"ret":dr},index=c.index)
    return df[ma.notna()&zz.notna()]
class Cls:
    def __init__(s,name,mk):
        s.name=name; s.mk=mk; B={m:build(load(m)) for m in mk}
        s.D=pd.DatetimeIndex(sorted(set().union(*[b.index for b in B.values()]))); s.yr=s.D.year.values
        s.S=np.full((len(s.D),len(mk)),-1,int); s.F={h:np.full((len(s.D),len(mk)),np.nan) for h in H}
        for j,m in enumerate(mk):
            ix=s.D.get_indexer(B[m].index); s.S[ix,j]=B[m].st.values
            for h in H: s.F[h][ix,j]=B[m][h].values
    def excess(s,h,cols=None,base="same"):
        F=s.F[h] if cols is None else s.F[h][:,cols]
        if base=="same": b=np.nanmean(np.where(np.isnan(F),np.nan,F),axis=1,keepdims=True) if True else 0
        elif base=="const": b=np.nanmean(F)
        elif base=="mkt": b=np.nanmean(F,axis=0,keepdims=True)
        elif base=="prior": # trailing 252-date class mean of forward returns already realised (lag h+1)
            dm=pd.Series(np.nanmean(F,axis=1)); b=dm.rolling(252,min_periods=126).mean().shift(H[h]+2).values[:,None]
        return F-b
def cells(E,S,yr,dmask=None,rec0=2018,full=False):
    D,M=E.shape; ok=(S>=0)&~np.isnan(E)
    if dmask is not None: ok&=dmask[:,None]
    di=np.repeat(np.arange(D),M).reshape(D,M)[ok]; idx=di*36+S[ok]
    sm=np.bincount(idx,weights=E[ok],minlength=D*36).reshape(D,36); cn=np.bincount(idx,minlength=D*36).reshape(D,36)
    has=cn>0; byd=np.where(has,sm/np.maximum(cn,1),0.)
    ys=np.unique(yr); Y=(yr[None,:]==ys[:,None]).astype(float)
    num=Y@byd; den=Y@has; 
    with np.errstate(divide="ignore",invalid="ignore"):
        ya=np.where(den>0,num/den,np.nan); k=(den>0).sum(0); mu=np.nanmean(ya,0); sd=np.nanstd(ya,0,ddof=1); t=np.where(k>2,mu/(sd/np.sqrt(k)),np.nan)
        r=yr>=rec0; rec=(byd[r].sum(0))/np.maximum(has[r].sum(0),1)
    n=has.sum(0)
    out=dict(n=n,edge=100*mu,t=t,k=k,rec=100*rec)
    if full: out["byd"]=np.where(has,byd,np.nan)
    return out
def label(c):
    t=np.nan_to_num(c["t"]); rel=(c["n"]>=60)&(abs(t)>3)&(np.sign(c["rec"])==np.sign(c["edge"])); lean=(c["n"]>=40)&(abs(t)>2)
    return np.where(rel,"RELIABLE",np.where(lean,"LEAN","no edge"))
C={k:Cls(k,v) for k,v in CL.items()}
R=[]; P=lambda *a: (print(*a), R.append(" ".join(str(x) for x in a)))
# ---------- 1 rebuild
ref=pd.read_csv("runs/predict/read_states.csv"); rows=[]
for cn,c in C.items():
    for h in H:
        x=cells(c.excess(h),c.S,c.yr); lb=label(x)
        for i in range(36):
            if x["n"][i]>0: rows.append(dict(cls=cn,horizon=h,state=SN[i],dates=x["n"][i],edge=x["edge"][i],t=x["t"][i],k=x["k"][i],rec=x["rec"][i],label=lb[i]))
mine=pd.DataFrame(rows); mine.to_csv("runs/research/checker430/my_states.csv",index=False)
m=mine.merge(ref,on=["cls","horizon","state"],how="outer",suffixes=("","_ref"))
P("## 1 rebuild"); P("cells mine",len(mine),"ref",len(ref),"merged",len(m),"| max abs edge diff %.4f"%(m.edge-m.edge_ref).abs().max(),"| max abs t diff %.3f"%(m.t-m.t_ref).abs().max(),"| dates mismatches",int((m.dates!=m.dates_ref).sum()),"| label mismatches",int((m.label!=m.label_ref).sum()))
P("ref labelled:",ref.label.value_counts().to_dict(),"mine:",mine.label.value_counts().to_dict())
lab=m[(m.label_ref!="no edge")|(m.label!="no edge")].sort_values(["cls","horizon"])
P(lab[["cls","horizon","state","dates","dates_ref","edge","edge_ref","t","t_ref","label","label_ref"]].round(3).to_string(index=False))
# ---------- 2 baseline
P("\n## 2 baseline / muting")
for cn,c in C.items():
    S=c.S; v=S>=0; nv=v.sum(1); same=np.array([len(set(r[r>=0]))==1 for r in S]); 
    P(cn,"dates",len(S),"| dates with 1 market only %.1f%%"%(100*(nv==1).mean()),"| dates all markets same state (excess=0) %.1f%%"%(100*same.mean()),"| share of market-day obs on such dates %.1f%%"%(100*nv[same].sum()/nv.sum()))
for base in ["same","const","mkt","prior"]:
    tot=[];
    for cn,c in C.items():
        for h in H:
            x=cells(c.excess(h,base=base),c.S,c.yr); lb=label(x); t=np.nan_to_num(x["t"]); e=x["n"]>=40
            tot.append(dict(cls=cn,h=h,elig=int(e.sum()),t2=int((e&(abs(t)>2)).sum()),t3=int((e&(abs(t)>3)).sum()),rel=int((lb=="RELIABLE").sum())))
    tt=pd.DataFrame(tot); P("baseline",base,"| per class [elig,|t|>2,|t|>3,RELIABLE]:",{k:g[["elig","t2","t3","rel"]].sum().tolist() for k,g in tt.groupby("cls")})
REL=[("Stock indices","f5","up / neutral / bad week / hard day"),("Metals and energy","f1","up / neutral / flat week / hard day"),("Metals and energy","f5","down / oversold / bad week / hard day"),("Metals and energy","f20","down / neutral / strong week / normal day")]
for cn,h,st in REL:
    i=SN.index(st); o=[]
    for base in ["same","const","mkt","prior"]:
        x=cells(C[cn].excess(h,base=base),C[cn].S,C[cn].yr); o.append(f"{base} {x['edge'][i]:+.2f}% t{x['t'][i]:+.1f}")
    P(cn,h,st,"->"," | ".join(o))
# ---------- 3 multiple testing
P("\n## 3 multiple testing")
e=mine[mine.dates>=40]; tt=e.t.fillna(0).abs()
P("cells total",len(mine),"| >=40 dates",len(e),"| |t|>2:",int((tt>2).sum()),"| |t|>3:",int((tt>3).sum()),"| >=60 & |t|>3:",int(((e.dates>=60)&(tt>3)).sum()))
ok=e[e.k>2]; P("expected by chance (t dist, df=years-1): |t|>2 %.1f, |t|>3 %.1f"%( (2*ss.t.sf(2,ok.k-1)).sum(),(2*ss.t.sf(3,ok.k-1)).sum()),"| years per cell median",int(ok.k.median()))
rng=np.random.default_rng(430)
for L in (20,252):
    c2=[];c3=[];cr=[]
    for p in range(200):
        a2=a3=ar=0
        for cn,c in C.items():
            D=len(c.D); nb=int(np.ceil(D/L)); off=rng.integers(0,L); idx=np.roll(np.arange(D),off); bl=[idx[i*L:(i+1)*L] for i in range(nb)]; pm=np.concatenate([bl[i] for i in rng.permutation(nb)]); Sp=c.S[pm]
            for h in H:
                x=cells(c.excess(h),Sp,c.yr); t=np.abs(np.nan_to_num(x["t"])); a2+=int(((x["n"]>=40)&(t>2)).sum()); a3+=int(((x["n"]>=40)&(t>3)).sum()); ar+=int((label(x)=="RELIABLE").sum())
        c2.append(a2);c3.append(a3);cr.append(ar)
    c2,c3,cr=map(np.array,(c2,c3,cr)); o2=int((tt>2).sum()); o3=int((tt>3).sum()); orl=int((mine.label=="RELIABLE").sum())
    P(f"shuffle block {L}d x200: |t|>2 count mean {c2.mean():.1f} (5-95%: {np.percentile(c2,5):.0f}-{np.percentile(c2,95):.0f}) obs {o2} p={np.mean(c2>=o2):.2f} | |t|>3 mean {c3.mean():.1f} (5-95%: {np.percentile(c3,5):.0f}-{np.percentile(c3,95):.0f}, max {c3.max()}) obs {o3} p={np.mean(c3>=o3):.2f} | RELIABLE mean {cr.mean():.1f} (max {cr.max()}) obs {orl} p={np.mean(cr>=orl):.2f}")
print("t",time.time()-T0)
# ---------- 4 split half
P("\n## 4 split-half (label = >=40 dates & |t|>2 in-sample)")
allr=[]
for cn,c in C.items():
    cut=2021 if cn=="Crypto" else 2013
    for nm,(a,b) in {"early->late":(c.yr<cut,c.yr>=cut),"late->early":(c.yr>=cut,c.yr<cut)}.items():
        for h in H:
            E=c.excess(h); xi=cells(E,c.S,c.yr,a,rec0=0); xo=cells(E,c.S,c.yr,b,rec0=0); t=np.nan_to_num(xi["t"])
            for i in np.where((xi["n"]>=40)&(abs(t)>2))[0]:
                allr.append(dict(cls=cn,dir=nm,h=h,state=SN[i],ein=xi["edge"][i],tin=xi["t"][i],nout=xo["n"][i],eout=xo["edge"][i],tout=xo["t"][i]))
sh=pd.DataFrame(allr); sh.to_csv("runs/research/checker430/split_half.csv",index=False)
sh=sh[sh.nout>=20].copy(); sh["same"]=np.sign(sh.ein)==np.sign(sh.eout); sh["sout"]=sh.eout*np.sign(sh.ein); sh["sin"]=sh.ein.abs()
def summ(g): return pd.Series(dict(cells=len(g),same_sign_pct=100*g.same.mean(),mean_abs_edge_in=g.sin.mean(),mean_signed_edge_out=g.sout.mean(),median_signed_out=g.sout.median(),out_t2_same=int(((g.tout*np.sign(g.ein))>2).sum())))
P(sh.groupby(["cls","dir"]).apply(summ).round(3).to_string()); P("ALL:",summ(sh).round(3).to_dict())
for hh in H: P(hh,summ(sh[sh.h==hh]).round(3).to_dict())
# the full-sample labelled cells: edge in each half
P("full-sample labelled cells by half:")
for _,r in mine[mine.label!="no edge"].iterrows():
    c=C[r.cls]; i=SN.index(r.state); cut=2021 if r.cls=="Crypto" else 2013; E=c.excess(r.horizon)
    a=cells(E,c.S,c.yr,c.yr<cut); b=cells(E,c.S,c.yr,c.yr>=cut)
    P(f"  {r.cls[:7]} {r.horizon} {r.state} [{r.label}] full {r.edge:+.2f} t{r.t:+.1f} | <{cut}: {a['edge'][i]:+.2f} t{a['t'][i]:+.1f} n{a['n'][i]} | >={cut}: {b['edge'][i]:+.2f} t{b['t'][i]:+.1f} n{b['n'][i]}")
# ---------- 5 rolls
P("\n## 5 futures / jumps")
for mkt in ["OIL","NATGAS","GOLD","SILVER","COPPER"]:
    c=load(mkt); r=c.pct_change(); big=r[r.abs()>.15]
    P(mkt,"n",len(c),"min close %.2f"%c.min(),"| days |ret|>15%:",len(big),"| >10%:",int((r.abs()>.10).sum()),"|",", ".join(f"{d.date()} {100*v:+.0f}%" for d,v in big.items()))
ng=load("NATGAS"); r=ng.pct_change(); g=r.groupby([r.index.year,r.index.month]); rk=g.cumcount(ascending=False)
P("NATGAS mean daily ret by trading days to month end (roll ~3-4 days before): "+", ".join(f"T-{k}: {100*r[rk.values==k].mean():+.2f}%" for k in range(6)),"| all days %+.3f%%"%(100*r.mean()))
oil=load("OIL"); r=oil.pct_change(); dd=r.index.day
P("OIL mean daily ret day-of-month 19-23: %+.3f%% vs other %+.3f%%"%(100*r[(dd>=19)&(dd<=23)].mean(),100*r[(dd<19)|(dd>23)].mean()))
c=C["Metals and energy"]
for cn,h,st in REL[1:]:
    i=SN.index(st); o=[]
    for nm,cols in {"all5":[0,1,2,3,4],"exNATGAS":[0,1,2,3],"exOIL":[0,1,2,4],"metals only":[0,1,2],"energy only":[3,4]}.items():
        x=cells(c.excess(h,cols=cols),c.S[:,cols],c.yr); o.append(f"{nm} {x['edge'][i]:+.2f}% t{x['t'][i]:+.1f} n{x['n'][i]}")
    x=cells(c.excess(h),c.S,c.yr,full=True); b=x["byd"][:,i]; sg=np.sign(x["edge"][i]); top=np.argsort(-np.nan_to_num(b*sg))[:5]; dm=np.ones(len(b),bool); dm[top]=False
    y=cells(c.excess(h),c.S,c.yr,dm); o.append(f"ex 5 best dates {y['edge'][i]:+.2f}% t{y['t'][i]:+.1f} ({', '.join(str(c.D[k].date()) for k in top)})")
    # non-overlap for 20d
    if h=="f20":
        ts=[]
        for off in range(20):
            dm=(np.arange(len(b))%20)==off; y=cells(c.excess(h),c.S,c.yr,dm); ts.append((y["edge"][i],y["t"][i]))
        ts=np.array(ts); o.append(f"non-overlapping (every 20th date, 20 offsets): mean edge {np.nanmean(ts[:,0]):+.2f}% median t {np.nanmedian(ts[:,1]):+.1f}")
    # which markets populate the cell
    occ=(c.S==i).sum(0); o.append("obs by mkt "+str(dict(zip(c.mk,occ.tolist()))))
    P(h,st,"\n   "+"\n   ".join(o))
# indices reliable cell ex 5 best + per-market
c=C["Stock indices"]; i=SN.index(REL[0][2]); x=cells(c.excess("f5"),c.S,c.yr,full=True); b=x["byd"][:,i]; top=np.argsort(-np.nan_to_num(b))[:5]; dm=np.ones(len(b),bool); dm[top]=False; y=cells(c.excess("f5"),c.S,c.yr,dm)
P(f"indices f5 {SN[i]}: ex 5 best dates {y['edge'][i]:+.2f}% t{y['t'][i]:+.1f}")
open("runs/research/checker430/raw_output.txt","w").write("\n".join(R)); print("t",time.time()-T0)
