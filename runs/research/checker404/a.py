import numpy as np, pandas as pd, glob, sys
R="/home/claude/qlab/"
def ld(n):
    d=pd.read_csv(R+f"data_daily/{n}.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    return d[~d.index.duplicated()].dropna(subset=["close"]).astype(float)["close"]
def hist(n):
    d=pd.read_csv(R+f"data_hist/{n}_yahoo.csv",index_col=0,parse_dates=True); return d["Close"].astype(float).dropna()
def fred(n):
    s=pd.read_csv(R+f"data_macro/{n}.csv",index_col=0,parse_dates=True).iloc[:,0]; return pd.to_numeric(s,errors="coerce").dropna()
def rsi(c,n):
    x=c.diff(); u=x.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); d=(-x.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100*d/(u+d)
def nw(y,x,L):
    m=~(np.isnan(y)|np.isnan(x)); y=y[m]; x=x[m]; n=len(y)
    if n<50 or x.std()==0: return np.nan,np.nan
    X=np.column_stack([np.ones(n),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; Xe=X*e[:,None]
    S=Xe.T@Xe
    for l in range(1,L+1):
        w=1-l/(L+1); G=Xe[l:].T@Xe[:-l]; S+=w*(G+G.T)
    iv=np.linalg.inv(X.T@X); V=iv@S@iv
    return b[1], b[1]/np.sqrt(V[1,1])
def fwd(c,h): return c.shift(-h)/c-1
def tstat(c,v,h,a,b):
    f=fwd(c,h); m=(c.index>=a)&(c.index<=b)
    return nw(f[m].values,v[m].values.astype(float),h)[1]
def nonov(c,v,h,a,b):
    f=fwd(c,h); m=(c.index>=a)&(c.index<=b); f=f[m]; vv=v[m]
    ts=[]
    for o in range(0,h,max(1,h//5)):
        y=f.values[o::h]; x=vv.values[o::h].astype(float); k=~np.isnan(y)&~np.isnan(x); 
        if x[k].std()==0: continue
        r=np.corrcoef(x[k],y[k])[0,1]; ts.append(r*np.sqrt((k.sum()-2)/(1-r*r)))
    return np.mean(ts) if ts else np.nan
def tri(up,dn): return pd.Series(np.where(up,1.0,np.where(dn,-1.0,0.0)),index=up.index)
def boll(c):
    m=c.rolling(20).mean(); s=c.rolling(20).std(); return tri(c<m-2*s,c>m+2*s)
if __name__=="__main__":
    spx=ld("SPX"); vix=fred("VIXCLS").reindex(spx.index).ffill()
    print("SPX",spx.index[0],spx.index[-1],len(spx))
    V={"above200":tri(spx>spx.rolling(200).mean(),spx<=spx.rolling(200).mean()),
       "VIX>25/<13":tri(vix>25,vix<13),"VIX>25 only":tri(vix>25,vix<0),
       "Boll":boll(spx),"Boll low only":tri(boll(spx)>0,spx<0),
       "RSI2":tri(rsi(spx,2)<10,rsi(spx,2)>90),"RSI2<10 only":tri(rsi(spx,2)<10,spx<0)}
    # note above200 uses 2000 start -> use hist for warmup
    h=hist("SPX"); hh=h[h.index>="1998"]; V["above200(hist warm)"]=tri(hh>hh.rolling(200).mean(),hh<=hh.rolling(200).mean()).reindex(spx.index)
    for k,v in V.items():
        print(f"S&P {k:22s} train NW {tstat(spx,v,20,'2000','2012-12-31'):+.2f} nonov {nonov(spx,v,20,'2000','2012-12-31'):+.2f} | test NW {tstat(spx,v,20,'2013','2027'):+.2f} nonov {nonov(spx,v,20,'2013','2027'):+.2f} | share+ test {(v['2013':]>0).mean():.2f} -{(v['2013':]<0).mean():.2f}")
    btc=ld("BTC"); print("BTC",btc.index[0],btc.index[-1],len(btc))
    r=rsi(btc,14)
    B={"above200":tri(btc>btc.rolling(200).mean(),btc<=btc.rolling(200).mean()),
       "RSI14 <30bull/>70bear":tri(r<30,r>70),"RSI14<30 only":tri(r<30,btc<0),"RSI14>70 only(bear)":tri(btc<0,r>70),
       "mom30":tri(btc>btc.shift(30),btc<=btc.shift(30))}
    for k,v in B.items():
        print(f"BTC {k:22s} train NW {tstat(btc,v,28,'2015','2020-12-31'):+.2f} nonov {nonov(btc,v,28,'2015','2020-12-31'):+.2f} | test NW {tstat(btc,v,28,'2021','2027'):+.2f} nonov {nonov(btc,v,28,'2021','2027'):+.2f} | n+ train {(v['2015':'2020']>0).sum()} test {(v['2021':]>0).sum()} n- {(v['2015':'2020']<0).sum()} {(v['2021':]<0).sum()}")
    f=fwd(btc,28)
    for a,b in (("2015","2020"),("2021","2027")):
        print(a,"BTC fwd28 mean when RSI<30",f[a:b][r[a:b]<30].mean(),"RSI>70",f[a:b][r[a:b]>70].mean(),"all",f[a:b].mean())
