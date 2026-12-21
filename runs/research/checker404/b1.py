from a import *
def comp(c,vix=None):
    r=rsi(c,2); s=boll(c)+tri(r<10,r>90)
    if vix is not None:
        v=vix.reindex(c.index).ffill(); s=s+tri(v>25,v<13).where(v.notna(),0)
    return s
def rep(name,c,s,a,b,h=20):
    f=fwd(c,h); m=(c.index>=a)&(c.index<=b)&f.notna()&s.notna(); f=f[m]; s=s[m]
    out=f"{name:26s} n={len(f):5d} all {f.mean()*100:+.2f}%"
    for lab,k in (("pos",s>0),("zero",s==0),("neg",s<0)):
        out+=f" | {lab} {k.mean()*100:4.1f}% -> {f[k].mean()*100:+.2f}% up {100*(f[k]>0).mean():.0f}%"
    tp=nw(f.values,(s>0).values.astype(float),h)[1]; tn=nw(f.values,(s<0).values.astype(float),h)[1]; ts=nw(f.values,s.values,h)[1]
    out+=f" | NW t pos-dummy {tp:+.2f} neg-dummy {tn:+.2f} sum(bull-signed) {ts:+.2f}"
    print(out); return f,s
vix=fred("VIXCLS"); h=hist("SPX"); h=h[h.index>="1949"]
sp=comp(h,vix)
for a,b in (("1950","1969-12-31"),("1970","1989-12-31"),("1990","1999-12-31"),("1950","1999-12-31"),("2000","2012-12-31"),("2013","2027"),("1950","2027")): rep("SPX "+a+"-"+b[:4],h,sp,a,b)
spo=comp(h)
rep("SPX price-only 2000-12",h,spo,"2000","2012-12-31"); rep("SPX price-only 2013-26",h,spo,"2013","2027")
# VIX pieces alone 1990-99
v=vix.reindex(h.index).ffill()
rep("SPX VIX-only 1990-99",h,tri(v>25,v<13),"1990","1999-12-31"); rep("SPX VIX-only 1990-2026",h,tri(v>25,v<13),"1990","2027")
dj=hist("DJI"); dj=dj[dj.index>="1949"]; rep("DJI 1950-1999 price",dj,comp(dj),"1950","1999-12-31")
# 5-day
rep("SPX 1950-99 5d",h,sp,"1950","1999-12-31",5)
names="AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 RUT SMI STOXX50 TSX".split()
F={};S={}
for n in names:
    c=ld(n); s=comp(c); f,s2=rep(n+f" {c.index[0].year}-",c,s,"2000","2027"); F[n]=f;S[n]=s2
F=pd.DataFrame(F);S=pd.DataFrame(S)
# pooled, date-clustered: daily cross-sectional mean of fwd return in each state, minus daily mean of all; NW on daily series
for nm,sub in (("all14",names),("non-US12",[n for n in names if n not in("DJI","RUT")])):
  for a,b in (("2000","2027"),("2000","2012-12-31"),("2013","2027")):
    f=F[sub][a:b]; s=S[sub][a:b]
    tot=f.stack().mean(); out=f"POOL {nm} {a}-{b[:4]} all {tot*100:+.2f}%"
    for lab,k in (("pos",s>0),("zero",s==0),("neg",s<0)):
        x=f.where(k); out+=f" | {lab} {k.sum().sum()/f.notna().sum().sum()*100:.1f}% -> {x.stack().mean()*100:+.2f}% up {100*(x.stack()>0).mean():.0f}%"
    # clustered t: panel regression with date clustering approximated: daily sum of x_i*e_i scores, NW lag 20
    for lab,sgn in (("pos",1),("neg",-1)):
        y=f.stack(); x=((s*sgn)>0).astype(float).stack().reindex(y.index)
        xm=x.mean(); ym=y.mean(); beta=((x-xm)*(y-ym)).sum()/((x-xm)**2).sum()
        e=(y-ym)-beta*(x-xm); g=((x-xm)*e).groupby(level=0).sum().values
        Sg=(g*g).sum()
        for l in range(1,21): Sg+=2*(1-l/21)*(g[l:]*g[:-l]).sum()
        out+=f" | {lab} beta {beta*100:+.2f}% t(date-clust+NW20) {beta/(np.sqrt(Sg)/((x-xm)**2).sum()):+.2f}"
    print(out)
# by-index count of pos>zero and neg<zero
pz=sum(F[n][S[n]>0].mean()>F[n][S[n]==0].mean() for n in names); nz=sum(F[n][S[n]<0].mean()<F[n][S[n]==0].mean() for n in names)
print("indices with pos>zero:",pz,"/14; neg<zero:",nz,"/14")
# strength gradient SPX 1950-2026
f=fwd(h,20)
for k in sorted(sp["1950":].unique()): m=(sp==k)&(h.index>="1950"); print("SPX comp",k,"n",m.sum(),f"{f[m].mean()*100:+.2f}% up {100*(f[m]>0).mean():.0f}%")
