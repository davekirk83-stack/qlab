import numpy as np, pandas as pd, sys
COST=0.00015; H=5
def dc(y):
    c=y/100; k=c/2; n=20; t=np.arange(1,n+1); cf=np.full(n,k); cf[-1]+=1
    pv=cf/(1+k)**t; P=pv.sum(); D=(pv*t/2).sum()/P/(1+k)
    C=(pv*t*(t+1)/4).sum()/P/(1+k)**2   # convexity in years^2
    return D,C
x=pd.read_csv("data_macro/DGS10.csv"); x.columns=["d","y"]; raw=x.copy()
x["y"]=pd.to_numeric(x.y,errors="coerce"); x=x.dropna().reset_index(drop=True); x["d"]=pd.to_datetime(x.d)
y=x.y.values; n=len(y); dates=x.d
DC=np.array([dc(v) for v in y]); 
dy=np.r_[np.nan,np.diff(y)]/100
r=np.full(n,np.nan)
for i in range(1,n): r[i]=-DC[i-1,0]*dy[i]+0.5*DC[i-1,1]*dy[i]**2
d5=np.r_[[np.nan]*5,y[5:]-y[:-5]]
sd=np.full(n,np.nan)
for i in range(255,n):  # d5 values at i-250..i-1 (need 250 values; d5 valid from idx5)
    sd[i]=np.std(d5[i-250:i],ddof=1)
z=d5/sd
cs=np.nancumsum(np.nan_to_num(r)); 
def r5(i,j): return cs[j]-cs[i]   # sum r[i+1..j]
def run(strict=False, thr=1.5, Hh=5):
    trades=[]; i=0; busy=-1
    for t in range(n-Hh-1):
        if np.isnan(z[t]) or abs(z[t])<thr: continue
        if (t<=busy if strict else t<busy): continue
        e=t+1; x_=e+Hh; side=-1 if z[t]>0 else 1  # z<=-1.5 -> LONG; z>=1.5 -> SHORT
        side = 1 if z[t]<=-thr else -1
        trades.append((t,e,x_,side,r5(e,x_))); busy=x_
    return pd.DataFrame(trades,columns=["t","e","x","side","R"])
per={"PRE":("1962-01-01","1989-12-31"),"TRAIN":("1990-01-01","2009-12-31"),"TEST":("2010-01-01","2026-12-10"),"T1":("2010-01-01","2017-12-31"),"T2":("2018-01-01","2026-12-10")}
def base(a,b,Hh=5):
    m=[r5(i,i+Hh) for i in range(n-Hh) if pd.Timestamp(a)<=dates[i]<=pd.Timestamp(b)]  # entry day i in period
    return np.mean(m)
def stats(T,lab,fade=False,bs=None):
    if len(T)==0: print(lab,"n=0");return
    s=T.side*(-1 if fade else 1)
    g=s*T.R; net=g-COST; ex=s*(T.R-bs) if bs is not None else np.nan
    def f(m): return f"{m.mean()*1e4:6.2f}(n{m.sum() if False else len(m)})" if len(m) else "  na"
    L=net[s==1]; S=net[s==-1]
    t=net.mean()/net.std(ddof=1)*np.sqrt(len(net)) if len(net)>1 else np.nan
    print(f"{lab:14s} n={len(T):3d} net={net.mean()*1e4:7.2f}bp long={L.mean()*1e4 if len(L) else np.nan:7.2f}(n{len(L)}) short={S.mean()*1e4 if len(S) else np.nan:7.2f}(n{len(S)}) hit={np.mean(net>0):.2f} t={t:5.2f} EXC={np.mean(ex)*1e4 if bs is not None else np.nan:7.2f}")
def tdate(df,col): return dates.values[df[col].values]
def periodsel(T,p):
    a,b=per[p]; d=dates.values[T.t.values]; return T[(d>=np.datetime64(a))&(d<=np.datetime64(b))]
if __name__=="__main__":
    for strict in (False,True):
        print("== one-at-a-time, signal allowed on exit day" if not strict else "== ALT: signal on exit day ignored")
        T=run(strict)
        B={p:base(*per[p]) for p in per}
        for fade in (False,True):
            print("FADE" if fade else "RULE")
            for p in per: stats(periodsel(T,p),p,fade,B[p])
        if strict: continue
        # tradable
        tn=pd.read_csv("data_daily/TNOTE.csv",index_col=0); tn.index=pd.to_datetime(tn.index.str[:10]); tn=tn.close
        ie=pd.read_csv("data_alpaca/IEF_1day.csv.gz",index_col=0); ie.index=pd.to_datetime(ie.index.str[:10]); ie=ie.close
        def roll(a,b):
            for d in pd.date_range(a,b):
                if d.month in (3,6,9,12) and 15<=d.day<=26: return True
            return False
        def conf(px,name,dropr):
            rows=[]
            for _,q in T.iterrows():
                d0,d1=dates[q.e],dates[q.x]
                if d0 in px.index and d1 in px.index:
                    if dropr and roll(d0,d1): continue
                    rows.append((q.t,q.e,q.x,q.side,px[d1]/px[d0]-1))
            C=pd.DataFrame(rows,columns=["t","e","x","side","R"])
            # baseline: all days in range with date in px: mean 5-day return fwd using FRED day alignment
            bl=[]
            for i in range(n-6):
                d0,d1=dates[i+1],dates[i+6]
                if d0 in px.index and d1 in px.index and px.index[0]<=d0:
                    if dropr and roll(d0,d1): continue
                    bl.append((d0,px[d1]/px[d0]-1))
            return C,pd.DataFrame(bl,columns=["d","r"])
        for name,px,dr in (("TNOTE",tn,True),("IEF",ie,False)):
            C,bl=conf(px,name,dr)
            for lab,a,b in [("ALL","2000-01-01","2026-12-10")]+[(p,)+per[p] for p in ("TRAIN","TEST","T1","T2")]:
                d=dates.values[C.t.values.astype(int)] if len(C) else []
                Cs=C[(d>=np.datetime64(a))&(d<=np.datetime64(b))] if len(C) else C
                bs=bl[(bl.d>=pd.Timestamp(a))&(bl.d<=pd.Timestamp(b))].r.mean()
                for fade in (False,True):
                    if len(Cs): stats(Cs,f"{name}{'-FADE' if fade else ''} {lab}",fade,bs)
        # audit
        print("proxy vs TNOTE/IEF daily-aligned 5d returns")
        for name,px in (("TNOTE",tn),("IEF",ie)):
            a=[];b=[]
            for i in range(n-6):
                d0,d1=dates[i+1],dates[i+6]
                if d0 in px.index and d1 in px.index and (name=="TNOTE" and not roll(d0,d1) or name=="IEF"):
                    a.append(r5(i+1,i+6)); b.append(px[d1]/px[d0]-1)
            a=np.array(a);b=np.array(b); print(name,len(a),"corr",np.corrcoef(a,b)[0,1],"std proxy/real",a.std()/b.std(),"slope",np.polyfit(a,b,1)[0])
        # data checks
        print("FRED rows",len(raw),"blank",len(raw)-n,"last",dates.iloc[-1].date(),y[-3:]); 
        gaps=dates.diff().dt.days; print("gaps>5d",(gaps>5).sum(), gaps.max())
        print("tail:",x.tail(5).to_string())
        print("z>=1.5 signals total",(np.abs(z)>=1.5).sum(),"trades",len(T), "first sd date",dates[255].date())
        print("TNOTE dates missing vs FRED days 2000+:",sum(1 for d in dates[dates>='2000-09-22'] if d not in tn.index), "IEF:",sum(1 for d in dates[dates>='2016-01-04'] if d not in ie.index))
        print("FRED blank rows by year>2015:",raw[pd.to_numeric(raw.y,errors='coerce').isna()].d.str[:4].value_counts().sort_index().tail(3).to_dict())
        print("nan max |z|",np.nanmax(np.abs(z)))
