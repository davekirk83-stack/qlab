import numpy as np, pandas as pd, glob, os
R="/home/claude/qlab/"
def ld(n):
    d=pd.read_csv(R+f"data_daily/{n}.csv",index_col=0); d.index=pd.to_datetime(d.index).tz_localize(None).normalize(); return d[~d.index.duplicated()].sort_index()
def fred(n):
    d=pd.read_csv(R+f"data_macro/{n}.csv"); d.columns=["d","v"]; d["d"]=pd.to_datetime(d.d); d["v"]=pd.to_numeric(d.v,errors="coerce"); return d.dropna().set_index("d").v
def nwt(x,y,L):
    m=x.notna()&y.notna(); x=x[m].values.astype(float); y=y[m].values.astype(float); n=len(x)
    if n<30 or x.std()==0: return np.nan,np.nan
    xc=x-x.mean(); b=(xc*(y-y.mean())).sum()/(xc**2).sum(); e=y-y.mean()-b*xc; u=xc*e
    S=(u*u).sum()
    for l in range(1,L+1): S+=2*(1-l/(L+1))*(u[l:]*u[:-l]).sum()
    return b, b/(np.sqrt(S)/(xc**2).sum())
def tri(up,dn): return up.astype(float)-dn.astype(float)
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/dn)
def desc(S,f,a,b,L,label=""):
    s=S.loc[a:b]; ff=f.reindex(s.index); bb,t=nwt(s,ff,L); out=f"{label}: t {t:+.2f} n={ff.notna().sum()}"
    for nm,m in (("BULL",s>0),("neut",s==0),("BEAR",s<0)):
        sh=m.mean(); m=m&ff.notna()
        out+=f" | {nm} {100*sh:.0f}% -> {100*ff[m].mean():+.2f}% (up {100*(ff[m]>0).mean():.0f}%)" if m.any() else f" | {nm} never"
    print(out); return t
def follow(S,c,a,b,ppy,cost=0.001):
    r=c.pct_change().reindex(S.index).fillna(0); pos=(S>0).shift(1).fillna(False).astype(float); x=(r*pos-pos.diff().abs().fillna(0)*cost).loc[a:b]; h=r.loc[a:b]
    q=lambda z:((1+z).cumprod().iloc[-1]**(ppy/len(z))-1, ((1+z).cumprod()/(1+z).cumprod().cummax()-1).min())
    return q(x),q(h),pos.loc[a:b].mean()
def breadth():
    p=os.path.dirname(__file__)+"/breadth.pkl"
    if os.path.exists(p): return pd.read_pickle(p)
    ab={}
    for f in glob.glob(R+"data_stocks/*.csv.gz"):
        if ".L." in os.path.basename(f): continue
        d=pd.read_csv(f,usecols=["Date","Close"],index_col=0,parse_dates=True).Close.dropna(); d=d[~d.index.duplicated()]; ma=d.rolling(200).mean(); ab[os.path.basename(f)]=(d>ma).astype(float).where(ma.notna())
    A=pd.DataFrame(ab).sort_index(); print("breadth stocks",A.shape[1]); br=A.mean(axis=1); br.to_pickle(p); return br
spx=ld("SPX"); vix=ld("VIX"); ndx=ld("NDX"); btc=ld("BTC"); c=spx.close
def mac(n,lag=0):
    s=fred(n)
    if lag: s.index=s.index+pd.tseries.offsets.BDay(lag)
    return s.reindex(c.index.union(s.index)).ffill().reindex(c.index)
def netliq(lb=65,lag=0,rrplag=0):
    nl=mac("WALCL",lag)-mac("WTREGEN",lag)-1000*mac("RRPONTSYD",rrplag); return tri(nl>nl.shift(lb),nl<=nl.shift(lb)).where(nl.shift(lb).notna(),0), nl
fs=c.shift(-20)/c-1
V=pd.DataFrame(index=c.index)
V["mom12"]=tri(c>c.shift(252),c<=c.shift(252))
brraw=breadth(); br=brraw.reindex(c.index).ffill(); V["breadth_rev"]=tri(br<0.4,br>0.6)
cv=mac("T10Y2Y"); V["curve_rev"]=tri(cv<0,cv>=0)
V["netliq"]=netliq()[0]
r2=rsi(c,2); V["rsi2"]=tri(r2<10,r2>90)
vx=vix.close.reindex(c.index).ffill(); V["vix"]=tri(vx>25,vx<13)
# BTC
bc=btc.close; fb=bc.shift(-28)/bc-1; B=pd.DataFrame(index=bc.index)
r14=rsi(bc,14); B["rsi14_rev"]=tri(r14>70,r14<30)
fu=pd.read_csv(R+"data_binance/BTCUSDT_fund.csv.gz"); fu.index=pd.to_datetime(fu.t,unit="ms"); f7=fu.f.resample("1D").mean().rolling(7).mean()
# value known at start of day D = avg of funding through D-1
f7d=f7.shift(1).reindex(bc.index); f7same=f7.reindex(bc.index)
B["funding"]=tri(f7same<0,f7same>0.0003).where(f7same.notna(),0)
nd=ndx.close; ndt=tri(nd>nd.rolling(200).mean(),nd<=nd.rolling(200).mean()).shift(1); B["ndx_trend"]=ndt.reindex(bc.index.union(ndt.index)).ffill().reindex(bc.index)
vp=vix.close.shift(1); vp=vp.reindex(bc.index.union(vp.index)).ffill().reindex(bc.index); B["vix_rev"]=tri(vp>30,vp<20)
hi=bc.rolling(365).max(); B["near_high"]=tri(bc>0.9*hi,bc<=0.9*hi)
if __name__=="__main__":
    print("fund sample",len(fu),fu.index[0],fu.index[-1],fu.f.describe().to_dict())
    S5=V[["mom12","breadth_rev","curve_rev","netliq"]].sum(1)
    for k in V: desc(V[k],fs,"2022","2026",20,k+" 22-26")
    desc(S5,fs,"2022","2026",20,"S5 best4 2022-26"); desc(S5,fs,"2022-01-01","2024-06-30",20,"S5 H1"); desc(S5,fs,"2024-07-01","2026",20,"S5 H2")
    desc(V.netliq,fs,"2024-07-01","2026",20,"NL H2")
    S20=V[["rsi2","vix","curve_rev"]].sum(1); desc(S20,fs,"2006","2026",20,"S20 best3"); desc(S20,fs,"2006","2015",20,"S20 06-15"); desc(S20,fs,"2016","2026",20,"S20 16-26")
    SB=B[["rsi14_rev","funding","ndx_trend","vix_rev"]].sum(1); desc(SB,fb,"2017","2026",28,"BTC best4"); desc(SB,fb,"2017","2021",28,"BTC 17-21"); desc(SB,fb,"2022","2026",28,"BTC 22-26")
    print(follow(SB,bc,"2017","2026",365)); print(follow(SB,bc,"2022","2026",365))
    desc(B.rsi14_rev,fb,"2022","2026",28,"BTC5 rsi14rev"); desc(B.rsi14_rev,fb,"2022","2023",28,"  22-23"); desc(B.rsi14_rev,fb,"2024","2026",28,"  24-26")
    S4=B[["rsi14_rev","near_high","funding","vix_rev"]].sum(1); desc(S4,fb,"2022","2026",28,"BTC H1pick on 22-26")
    print("END S&P",c.index[-1].date(),V.iloc[-1].to_dict(),"S5",S5.iloc[-1],"S20",S20.iloc[-1],"rsi2",r2.iloc[-1],"vix",vx.iloc[-1],"br",br.iloc[-1],"curve",cv.iloc[-1])
    print("END BTC",bc.index[-1].date(),B.iloc[-1].to_dict(),"SB",SB.iloc[-1],"rsi14",r14.iloc[-1],"f7",f7same.iloc[-1],"vixp",vp.iloc[-1])
