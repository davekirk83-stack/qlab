import numpy as np, pandas as pd
MK="AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split()
def load(m):
    d=pd.read_csv(f"/home/claude/qlab/data_daily/{m}.csv",index_col=0,parse_dates=True)
    d.index=pd.DatetimeIndex(d.index).tz_localize(None).normalize()
    d=d[~d.index.duplicated()].sort_index().dropna(subset=["close"])
    return d
def atr20(d):
    pc=d.close.shift(1)
    tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    return tr.rolling(20).mean()
def key_state(d):
    c=d.close.values; T=(4*atr20(d)).shift(1).values; n=len(c)
    st=np.zeros(n); cur=0; sh=np.nan; sl=np.nan; mode=0; rh=rl=None
    for i in range(n):
        t=T[i]
        if np.isnan(t): continue
        if rh is None: rh=rl=c[i]
        if mode>=0:
            if c[i]>rh: rh=c[i]
        if mode<=0:
            if c[i]<rl: rl=c[i]
        if mode>=0 and c[i]<=rh-t:
            sh=rh; mode=-1; rl=c[i]
        elif mode<=0 and c[i]>=rl+t:
            sl=rl; mode=1; rh=c[i]
        if not np.isnan(sh) and c[i]>sh+t/2: cur=1
        elif not np.isnan(sl) and c[i]<sl-t/2: cur=-1
        st[i]=cur
    return pd.Series(st,index=d.index)
def rsi(c,n):
    dl=c.diff(); up=dl.clip(lower=0); dn=(-dl).clip(lower=0)
    au=up.ewm(alpha=1/n,adjust=False,min_periods=n).mean(); ad=dn.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    return 100-100/(1+au/ad)
def tt_sig(d):
    return (d.index.weekday==0)&(d.close<d.close.shift(1)).values
def trades_from_pos(d,ent,ex_fn_or_pos):
    pass
def mk_trades(d,pos):
    """pos[i]=1 means held from close i to close i+1. contiguous runs = trades."""
    p=np.asarray(pos).astype(int); c=d.close.values; idx=d.index; out=[]; i=0;n=len(p)
    while i<n-1:
        if p[i]==1:
            j=i
            while j<n-1 and p[j]==1: j+=1
            if p[j]==1: break  # open at end
            out.append((i,j)); i=j
        else: i+=1
    return out
def book_pos(d,book):
    c=d.close; n=len(d); ma=c.rolling(200).mean(); pos=np.zeros(n,int)
    cv=c.values
    if book=="TT":
        s=tt_sig(d); pos[s]=1; return pos
    if book=="IBS":
        ibs=((c-d.low)/(d.high-d.low)).values; h=d.high.values; i=0; held=0; inpos=False
        for i in range(n):
            if inpos:
                held+=1
                if cv[i]>h[i-1] or held>=5: inpos=False
            if not inpos and ibs[i]<0.2:   # may re-enter same close after exit
                if not (held>0 and pos[i-1]==1 and False): pass
                inpos=True; held=0
            pos[i]=inpos
        return pos
    if book=="RSI4":
        r=rsi(c,4).values; m=ma.values; inpos=False; held=0
        for i in range(n):
            if inpos:
                held+=1
                if r[i]>55 or held>=10: inpos=False
            elif cv[i]>m[i] and r[i]<25: inpos=True; held=0
            pos[i]=inpos
        return pos
    if book=="CON":
        r2=rsi(c,2); m=ma.values; ab=cv>m
        lo7=c.rolling(7).min().values; hi7=c.rolling(7).max().values
        ma5=c.rolling(5).mean().values; r=r2.values
        cum=(r2+r2.shift(1)).values
        h=d.high; l=d.low
        ll=((h<h.shift(1))&(l<l.shift(1)))
        l3=(ll&ll.shift(1)&ll.shift(2)).values
        r3e=((r2<r2.shift(1))&(r2.shift(1)<r2.shift(2))&(r2.shift(2)<r2.shift(3))&(r2.shift(3)<60)&(r2<10)).values
        def run(ent,ex):
            p=np.zeros(n,int); on=False
            for i in range(n):
                if on and ex[i]: on=False
                elif (not on) and ent[i]: on=True
                p[i]=on
            return p
        with np.errstate(invalid="ignore"):
            s1=run(ab&(cv<=lo7),cv>=hi7)
            s2=run(ab&(cum<35),r>65)
            s3=run(ab&l3&(cv<ma5),cv>ma5)
            s4=run(ab&r3e,r>70)
        s5=np.zeros(n,int); s5[tt_sig(d)]=1
        return ((s1+s2+s3+s4+s5)>0).astype(int)
def build(book,cost=3.0,lag=1):
    rows=[]
    spx=load("SPX"); ks_spx=key_state(spx)
    for m in MK:
        d=load(m); ks=key_state(d); ma=(d.close>d.close.rolling(200).mean()).astype(float).where(d.close.rolling(200).mean().notna())
        a=(atr20(d)/d.close)
        kspx=ks_spx.reindex(d.index,method="ffill")
        # KEYSPX: SPX state as of the last SPX close strictly before entry date
        pos=book_pos(d,book); c=d.close.values; idx=d.index
        for i,j in mk_trades(d,pos):
            if i<lag: continue
            nights=(idx[j]-idx[i]).days
            g=c[j]/c[i]-1
            ks_prior=ks_spx[ks_spx.index<idx[i]]
            rows.append(dict(mkt=m,entry=idx[i],exit=idx[j],gross=g,nights=nights,
                net=g-cost/1e4-0.07*nights/365,key=ks.iloc[i-lag],ma=ma.iloc[i-lag],
                keyspx=ks_prior.iloc[-1] if len(ks_prior) else 0,atr=a.iloc[i-1],
                prevgap=(idx[i]-idx[i-1]).days,bars=j-i))
    return pd.DataFrame(rows)
