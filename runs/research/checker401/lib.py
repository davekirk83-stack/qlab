import numpy as np, pandas as pd, glob, os
R='/home/claude/qlab/'
IDX='AEX,ASX,CAC,DAX,DJI,FTSE,HSI,IBEX,KOSPI,N225,NDX,RUT,SMI,SPX,STOXX50,TSX'.split(',')
def load_idx(n):
    d=pd.read_csv(R+f'data_daily/{n}.csv',index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    d=d[~d.index.duplicated()].sort_index().dropna(subset=['close']); return d
def load_fx():
    x=pd.read_csv(R+'data_fxmacro/BIS_WS_XRU.csv.gz',low_memory=False)
    x=x[(x.FREQ=='D')&(x.COLLECTION=='A')&x.REF_AREA.isin('AU CA CH DE GB JP NO NZ SE'.split())]
    x['v']=pd.to_numeric(x.OBS_VALUE,errors='coerce'); x=x.dropna(subset=['v']); x=x[x.v>0]
    out={}
    for a,g in x.groupby('REF_AREA'):
        s=pd.Series(1/g.v.values,index=pd.to_datetime(g.TIME_PERIOD)).sort_index(); s=s[~s.index.duplicated()]
        s=s[s.index>='1976-01-01']; out[a]=pd.DataFrame({'close':s})
    return out
def state(c,T,conf=0.5):
    """c closes, T array of swing sizes usable at day i (already lagged). returns state (+1/-1/0) known at close i"""
    n=len(c); st=np.zeros(n); d=0; hi=lo=c[0]; SH=SL=np.nan; s=0
    for i in range(1,n):
        t=T[i]; x=c[i]
        if not (t>0): st[i]=s; hi=max(hi,x) if d>=0 else hi; lo=min(lo,x) if d<=0 else lo; continue
        if d==0:
            hi=max(hi,x); lo=min(lo,x)
            if x<=hi-t: SH=hi; d=-1; lo=x
            elif x>=lo+t: SL=lo; d=1; hi=x
        elif d==1:
            if x>hi: hi=x
            elif x<=hi-t: SH=hi; d=-1; lo=x
        else:
            if x<lo: lo=x
            elif x>=lo+t: SL=lo; d=1; hi=x
        if SH==SH and x>SH+conf*t: s=1
        elif SL==SL and x<SL-conf*t: s=-1
        st[i]=s
    return st
def swingT(df,mult=4,n=20):
    c=df.close.values; pc=np.r_[c[0],c[:-1]]
    if 'high' in df: h=df.high.values; l=df.low.values; tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
    else: tr=abs(c-pc)
    return mult*pd.Series(tr).rolling(n).mean().shift(1).values
def run(df,st,cost,finL,finS,mode='open',longonly=False,hold=False):
    """mode open: decide close i, trade open i+1. nextclose: trade close i+1. sameclose: trade close i (optimistic)."""
    c=df.close.values; n=len(c); dates=df.index
    pos=st.copy()
    if longonly: pos=np.where(pos>0,1.,0.)
    if hold: pos=np.ones(n)
    days=np.r_[1,np.diff(dates.values).astype('timedelta64[D]').astype(float)]
    p1=np.r_[0,pos[:-1]]; p2=np.r_[0,0,pos[:-2]]
    cc=np.r_[0,c[1:]/c[:-1]-1]
    if mode=='open' and 'open' in df:
        o=df.open.values; pc=np.r_[c[0],c[:-1]]
        ok=(o>0)&np.isfinite(o)
        o=np.where(ok,o,pc)
        g=p2*(o/pc-1)+p1*(c/o-1); g[0]=0
        tc=abs(p1-p2)*cost; held=p1
    elif mode=='sameclose':
        g=p1*cc; tc=abs(pos-p1)*cost; held=p1
    else:
        g=p2*cc; tc=abs(p1-p2)*cost; held=p2
    fin=np.where(held>0,finL,np.where(held<0,finS,0))*abs(held)*days/365
    return pd.DataFrame({'g':g,'c':tc+fin,'tc':tc,'fin':fin,'pos':held},index=dates)
def stats(r,a=None,b=None):
    r=r.loc[a:b]
    if len(r)==0: return np.nan,np.nan
    yrs=(r.index[-1]-r.index[0]).days/365.25
    ann=r.sum()/yrs*100
    eq=(1+r).cumprod(); dd=(eq/eq.cummax()-1).min()*100
    return ann,dd
