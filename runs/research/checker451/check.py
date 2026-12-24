import pandas as pd, numpy as np
def ld(n):
    x=pd.read_csv(f"data_daily/{n}.csv",index_col=0); x.index=pd.to_datetime(x.index,utc=True); return x
U=ld("USDJPY"); U.index=U.index.tz_localize(None).normalize()
print("USDJPY rows",len(U),"dups",U.index.duplicated().sum(),"sundays",(U.index.dayofweek==6).sum(),"sat",(U.index.dayofweek==5).sum())
u=U.close[~U.index.duplicated(keep='last')].sort_index()
def trig(s):
    out=[];last=None
    for i in np.where(s.values)[0]:
        if last is None or i-last>10: out.append(u.index[i]); last=i
        # ignore next 10 rows after a trigger; choose: window from last EVENT
    return out
def trig2(s): # ignore rows within 10 after event (event-anchored)
    out=[];last=-999
    for i in np.where(s.values)[0]:
        if i-last>10: out.append(u.index[i]); last=i
    return out
def trig3(s): # script-style: any trigger resets
    out=[];last=-999
    for i in np.where(s.values)[0]:
        if i-last>10: out.append(u.index[i])
        last=i
    return out
A=(u/u.shift(5)-1<=-0.031); B=(u/u.shift(1)-1<=-0.02)
EV={}
for nm,s in(("A",A),("B",B)):
    print(nm,"event-anchored",len(trig2(s)),"chain",len(trig3(s)))
    EV[nm]=trig2(s)
COST={"SPX":(4,1.9),"NDX":(5,1.9)}
D={}
for n in("SPX","NDX"):
    x=ld(n); 
    print(n,"rows",len(x),"dupdate",x.index.normalize().duplicated().sum(),"weekend",(x.index.dayofweek>=5).sum(),"zeros",(x[['open','close']]<=0).any(axis=1).sum(),
      "jump>25%",(x.close.pct_change().abs()>.25).sum(),"open/close jump>25%",((x.open/x.close.shift()-1).abs()>.25).sum(),"hours",sorted(set(x.index.hour)),"gaps>5d",(x.index.to_series().diff().dt.days>5).sum(), "range",x.index[0].date(),x.index[-1].date())
    x.index=x.index.tz_localize(None).normalize(); D[n]=x[~x.index.duplicated(keep='last')]
def alltr(x,n,h):
    rt,f=COST[n]; ix=x.index; o=x.open.values;c=x.close.values; N=len(ix)
    e=np.arange(N-h); xi=e+h-1
    ok=(ix[xi]-ix[e]).days<=3*h+4; e,xi=e[ok],xi[ok]
    days=np.maximum((ix[xi]-ix[e]).days.values,1)
    return pd.Series(c[xi]/o[e]-1-(rt+f*days)/1e4,index=ix[e])
def ev_tr(x,n,h,dates):
    r=alltr(x,n,h); res=[]
    for d in dates:
        e=x.index.searchsorted(d,side='right')
        if e>=len(x.index): continue
        t=x.index[e]
        if (t-d).days>7: continue
        assert t>d
        if t in r.index: res.append((t,r[t]))
    return res
rng=np.random.default_rng(7)
rows=[]
for ev in("A","B"):
  for n in("SPX","NDX"):
    for h in(1,5,20):
        res=ev_tr(D[n],n,h,EV[ev]); d=np.array([a for a,b in res],dtype='datetime64[ns]'); r=np.array([b for a,b in res]); o=np.argsort(d); r=r[o]; d=d[o]
        k=len(r); base=alltr(D[n],n,h).values
        med=np.median(d.astype('int64')); m=d.astype('int64')<=med  # split by date median
        h1=r[:k//2].mean(); h2=r[k//2:].mean()
        ex2=np.sort(r)[:-2].mean()
        pct=(rng.choice(base,(10000,k)).mean(1)<r.mean()).mean()*100
        print(f"{ev} {n} h{h}: n {k} mean {r.mean()*100:+.2f} win {(r>0).mean()*100:.0f} halves {h1*100:+.2f}/{h2*100:+.2f} ex2 {ex2*100:+.2f} pct {pct:.0f} base {base.mean()*100:+.2f}")
