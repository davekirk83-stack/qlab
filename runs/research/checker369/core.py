import pandas as pd, numpy as np
S="/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker369"
def load():
    d=pd.read_csv(S+"/SPX_refreshed.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_convert(None).normalize()
    h=pd.read_csv("/home/claude/qlab-git/data_hist/SPX_yahoo.csv",index_col=0,parse_dates=True).rename(columns=str.lower)[["open","high","low","close"]]
    h=h[(h.index>="1998-01-01")&(h.index<d.index[0])]
    return pd.concat([h,d]).astype(float)
def rsi(c,n=2):
    x=c.diff(); up=x.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-x.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
def atr(d,n=20):
    tr=np.maximum(d.high-d.low,np.maximum((d.high-d.close.shift()).abs(),(d.low-d.close.shift()).abs())); return tr.rolling(n).mean()
NAMES=["D7","CRSI","3DHL","R3","TT"]
def signals(d):
    c,h,l=d.close,d.high,d.low; ma200=c.rolling(200).mean(); ma5=c.rolling(5).mean(); r2=rsi(c); up=c>ma200
    lh=(h<h.shift(1))&(h.shift(1)<h.shift(2))&(h.shift(2)<h.shift(3)); ll=(l<l.shift(1))&(l.shift(1)<l.shift(2))&(l.shift(2)<l.shift(3))
    mon=pd.Series(c.index.dayofweek==0,index=c.index)&(c<c.shift(1))
    E={"D7":up&(c==c.rolling(7).min()),"CRSI":up&((r2+r2.shift(1))<35),"3DHL":up&(c<ma5)&lh&ll,
       "R3":up&(r2<r2.shift(1))&(r2.shift(1)<r2.shift(2))&(r2.shift(2)<60)&(r2<10),"TT":mon}
    X={"D7":c==c.rolling(7).max(),"CRSI":r2>65,"3DHL":c>ma5,"R3":r2>70,"TT":pd.Series(True,index=c.index)}
    return {k:E[k].fillna(False).values for k in E},{k:X[k].fillna(False).values for k in X}
def state(E,X):
    """in-trade flag after each close"""
    n=len(E); o=np.zeros(n,bool); inn=False
    for i in range(n):
        if inn:
            if X[i]: inn=False
        elif E[i]: inn=True
        o[i]=inn
    return o
def sleeves(d):
    E,X=signals(d); return pd.DataFrame({k:state(E[k],X[k]) for k in NAMES},index=d.index)
