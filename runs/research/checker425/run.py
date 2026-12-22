"""Independent check of doc 425 (WSL1). Own code; rules from docstrings only."""
import pandas as pd, numpy as np, sys
R='/home/claude/qlab'
IDX="AEX,ASX,CAC,DAX,DJI,FTSE,HSI,IBEX,KOSPI,N225,NDX,RUT,SMI,SPX,STOXX50,TSX".split(',')
US2=['SPX','NDX']; COST=0.0003; FIN=0.07/365
def load(s):
    b=pd.read_csv(f'{R}/data_daily/{s}.csv',index_col=0); raw=pd.to_datetime(b.index,utc=True)
    b.index=raw.tz_localize(None).normalize(); b=b[~b.index.duplicated()].dropna(subset=['close']).sort_index()
    return b,raw
def rsi(c,n=4,kind='wilder'):
    d=c.diff(); u=d.clip(lower=0); dn=(-d).clip(lower=0)
    if kind=='wilder': au=u.ewm(alpha=1/n,adjust=False,min_periods=n).mean(); ad=dn.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    else: au=u.rolling(n).mean(); ad=dn.rolling(n).mean()
    return 100-100/(1+au/ad.replace(0,np.nan)).fillna(np.inf) if False else (100*au/(au+ad)).where((au+ad)>0,50)
def weekly(d,K=3,LB=104):
    w=d.resample('W-FRI').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna(subset=['close'])
    n=len(w); c=w.close.values; l=w.low.values
    sl=np.zeros(n,bool)
    for i in range(K,n-K): sl[i]= l[i]==l[i-K:i+K+1].min()
    loss=np.zeros(n,bool)
    for t in range(1,n):
        a=max(0,t-1-LB); b=t-1-K
        if b>=a:
            lows=l[a:b+1][sl[a:b+1]]; lo=lows[lows<c[t-1]]
            if len(lo) and c[t]<lo.max(): loss[t]=True
    w['loss']=loss; w['ret']=w.close.pct_change()
    # last trading day position of each week and next day
    lastpos=np.searchsorted(d.index.values,w.index.values,side='right')-1
    w['lastpos']=lastpos
    return w
def trades(d,r,entries,one=False,maxh=10,thr=55):
    """entries: positions (int) where we buy at close. exit first later close with rsi>thr or maxh days."""
    c=d.close.values; rv=r.values; idx=d.index; out=[]; busy=-1
    for p in sorted(entries):
        if p<200 or p>=len(c)-1: continue
        if one and p<=busy: continue
        x=None
        for k in range(1,maxh+1):
            q=p+k
            if q>=len(c): break
            if rv[q]>thr or k==maxh: x=q;break
        if x is None: continue
        nights=(idx[x]-idx[p]).days
        g=c[x]/c[p]-1; net=g-COST-FIN*nights
        d1=c[p+1]/c[p]-1; rest=c[x]/c[p+1]-1
        out.append(dict(ep=p,xp=x,entry=idx[p],exit=idx[x],gross=g,net=net,d1=d1,rest=rest,hold=x-p,nights=nights,dow=idx[p].dayofweek)); busy=x
    return pd.DataFrame(out)
def per(e):
    y=e.year; return '2000-09' if y<2010 else ('2010-17' if y<2018 else '2018-26')
def summ(t,name):
    if len(t)==0: return dict(book=name,n=0)
    t=t.copy(); t['y']=t.entry.dt.year; t['p']=t.entry.map(per)
    ym=t.groupby('y').net.mean(); tt=ym.mean()/(ym.std(ddof=1)/np.sqrt(len(ym))) if len(ym)>2 else np.nan
    o=dict(book=name,n=len(t),net_bp=1e4*t.net.mean(),win=100*(t.net>0).mean(),t_yr=tt,yrs=f"{(ym>0).sum()}/{len(ym)}",worst=100*t.net.min(),hold=t.hold.mean())
    for p in ('2000-09','2010-17','2018-26'): o[p]=1e4*t[t.p==p].net.mean()
    o['d1_bp']=1e4*t.d1.mean(); o['rest_bp']=1e4*t.rest.mean()
    return o
def curve_dd(D,T,syms):
    """equal-weight daily curve: each market 1/N of capital, in position when trade open (overlaps stack)."""
    allr=[]
    for s in syms:
        d=D[s][0]; t=T[T.sym==s]; r=pd.Series(0.0,index=d.index); cr=d.close.pct_change().values
        v=np.zeros(len(d))
        for _,x in t.iterrows():
            v[x.ep+1:x.xp+1]+=cr[x.ep+1:x.xp+1]; v[x.xp]-=COST+FIN*x.nights
        allr.append(pd.Series(v,index=d.index,name=s))
    A=pd.concat(allr,axis=1).fillna(0).mean(axis=1); eq=(1+A).cumprod(); dd=(eq/eq.cummax()-1).min()
    return 100*dd,100*(eq.iloc[-1]-1)
if __name__=='__main__':
    pd.set_option('display.width',250); pd.set_option('display.max_columns',40); pd.set_option('display.float_format',lambda x:f'{x:.1f}')
    D={s:load(s) for s in IDX}
    print('--- data dates: weekday counts of bar dates (0=Mon), UTC hour of stamps, last date')
    for s in IDX:
        d,raw=D[s]; print(s,dict(d.index.dayofweek.value_counts().sort_index()),'hours',dict(pd.Series(raw.hour).value_counts().head(3)),d.index[0].date(),d.index[-1].date(),len(d))
    def build(kind='wilder',one=False,lag=1,thr=55,maxh=10):
        out=[]
        for s in IDX:
            d=D[s][0]; w=weekly(d); r=rsi(d.close,4,kind)
            ent=[p+lag for p in w.lastpos[w.loss].values]
            t=trades(d,r,ent,one,maxh,thr); t['sym']=s; out.append(t)
        return pd.concat(out,ignore_index=True)
    rows=[]
    for kind in ('wilder','simple'):
        for one in (False,True):
            for lag in (1,0):
                T=build(kind,one,lag); nm=f"WSL{lag} {kind} {'one-pos' if one else 'overlap-ok'}"
                rows.append(summ(T,nm+' all16')); rows.append(summ(T[T.sym.isin(US2)],nm+' SPX+NDX'))
    print('\n=== 1/2 WSL books'); print(pd.DataFrame(rows).to_string(index=False))
    T=build(); T1=build(one=True)
    print('overlap: trades blocked by one-position:',len(T)-len(T1),'of',len(T),'| SPX+NDX',(T.sym.isin(US2)).sum()-(T1.sym.isin(US2)).sum())
    for nm,syms in (('all16',IDX),('SPX+NDX',US2)):
        for lab,X in (('overlap-ok',T),('one-pos',T1)):
            dd,tot=curve_dd(D,X[X.sym.isin(syms)],syms); print(f'equal-weight curve {nm} {lab}: maxDD {dd:.1f}%  total {tot:.1f}%')
    print('entry weekday (WSL1 all16):',dict(T.dow.value_counts().sort_index()),' SPX+NDX:',dict(T[T.sym.isin(US2)].dow.value_counts().sort_index()))
    # 3 baselines
    rows=[]; B={}
    for nm,sel in (('any week',lambda w:w.ret.notna()),('down week',lambda w:w.ret<0),('down week not LOSS',lambda w:(w.ret<0)&~w.loss),('week<-2%',lambda w:w.ret<-0.02),('week<-2% not LOSS',lambda w:(w.ret<-0.02)&~w.loss),('LOSS & week>-2%',lambda w:w.loss&(w.ret>=-0.02)),('LOSS & week<-2%',lambda w:w.loss&(w.ret<-0.02))):
        for one in (False,True):
            out=[]
            for s in IDX:
                d=D[s][0]; w=weekly(d); r=rsi(d.close); t=trades(d,r,[p+1 for p in w.lastpos[sel(w)].values],one); t['sym']=s; out.append(t)
            X=pd.concat(out,ignore_index=True); B[(nm,one)]=X
            rows.append(summ(X[X.sym.isin(US2)],f"{nm} {'one' if one else 'ovl'} SPX+NDX")); rows.append(summ(X,f"{nm} {'one' if one else 'ovl'} all16"))
    # control: bad week matched frequency (expanding quantile)
    out=[]
    for s in IDX:
        d=D[s][0]; w=weekly(d); r=rsi(d.close)
        valid=w.lastpos>=199; q=w.loss[valid].mean()
        thr_=w.ret.expanding(52).quantile(q).shift(1); bad=(w.ret<thr_)
        t=trades(d,r,[p+1 for p in w.lastpos[bad].values]); t['sym']=s; out.append(t)
    X=pd.concat(out,ignore_index=True); rows.append(summ(X[X.sym.isin(US2)],'badweek matched SPX+NDX')); rows.append(summ(X,'badweek matched all16'))
    print('\n=== 3 baselines (buy next-day close, same exit)'); print(pd.DataFrame(rows).to_string(index=False))
    U=T[T.sym.isin(US2)]
    print(f"\nday-1 vs rest SPX+NDX WSL1: gross {1e4*U.gross.mean():.1f}bp = day1 {1e4*U.d1.mean():.1f} (win {100*(U.d1>0).mean():.0f}%) + rest {1e4*U.rest.mean():.1f}; trades exiting day 1: {100*(U.hold==1).mean():.0f}%; mean hold {U.hold.mean():.1f}d")
    print(f"all16: gross {1e4*T.gross.mean():.1f} = day1 {1e4*T.d1.mean():.1f} + rest {1e4*T.rest.mean():.1f}")
    # pure 1-day book
    for nm,X in (('SPX+NDX',U),('all16',T)):
        ym=(X.d1-COST-FIN*1).groupby(X.entry.dt.year).mean(); print(f' 1-day-only book {nm}: net {1e4*(X.d1.mean()-COST-FIN):.1f}bp t_yr {ym.mean()/(ym.std(ddof=1)/np.sqrt(len(ym))):.2f}')
    # Friday->Monday gap
    out=[]
    for s in IDX:
        d=D[s][0]; w=weekly(d); c=d.close.values
        for p in w.lastpos[w.loss].values:
            if p>=199 and p+1<len(c): out.append((s,c[p+1]/c[p]-1))
    G=pd.DataFrame(out,columns=['sym','g']); print(f"weekly close -> next day close after LOSS: all16 {1e4*G.g.mean():.1f}bp, SPX+NDX {1e4*G[G.sym.isin(US2)].g.mean():.1f}bp")
    # 4 per market
    pm=pd.DataFrame([summ(T[T.sym==s],s) for s in IDX]); b=B[('down week',False)]; a=B[('any week',False)]
    pm['downwk_bp']=[1e4*b[b.sym==s].net.mean() for s in IDX]; pm['anywk_bp']=[1e4*a[a.sym==s].net.mean() for s in IDX]
    print('\n=== 4 per market WSL1'); print(pm.sort_values('net_bp',ascending=False).to_string(index=False))
    # 5 years
    U=U.copy(); U['y']=U.entry.dt.year
    yl=U.groupby('y').net.agg(['mean','size','min']); yl['mean']*=1e4; yl['min']*=100
    print('\n=== 5 SPX+NDX by year (bp, n, worst %)'); print(yl.T.to_string())
    for nm,m in (('2000-02',U.y.between(2000,2002)),('2008',U.y==2008),('2020',U.y==2020),('2022',U.y==2022),('2024-26',U.y>=2024),('last 3y since 2023-12-22',U.entry>='2023-12-22')):
        x=U[m]; print(f"{nm}: n {len(x)} net {1e4*x.net.mean():.1f}bp win {100*(x.net>0).mean():.0f}% worst {100*x.net.min() if len(x) else float('nan'):.1f}%")
    print('worst 5 SPX+NDX:'); print(U.nsmallest(5,'net')[['sym','entry','exit','net','hold']].assign(net=lambda x:100*x.net).to_string(index=False))
    print('first SPX/NDX entries:',U.groupby('sym').entry.min().to_dict())
    # 7 dip book overlap
    rows=[]
    for syms,nm in ((US2,'SPX+NDX'),(IDX,'all16')):
        held=[];dipall=[]
        for s in syms:
            d=D[s][0]; r=rsi(d.close); ent=list(np.where(r.values<25)[0])
            dip=trades(d,r,ent,one=True); dip['sym']=s; dipall.append(dip)
            inpos=np.zeros(len(d),bool)
            for _,x in dip.iterrows(): inpos[x.ep:x.xp]=True   # holding from entry close up to (not incl) exit close
            t=T[T.sym==s].copy(); t['held']=inpos[t.ep.values]; t['rsi_at_entry']=r.values[t.ep.values]; held.append(t)
        H=pd.concat(held); Dp=pd.concat(dipall)
        print(f"\n=== 7 {nm}: dip book RSI4<25 (no 200d) n {len(Dp)} net {1e4*Dp.net.mean():.1f}bp | WSL1 entries already held by dip: {100*H.held.mean():.0f}% ({H.held.sum()}/{len(H)})")
        print(pd.DataFrame([summ(H[H.held],'WSL1 already held'),summ(H[~H.held],'WSL1 NOT held (new)')]).to_string(index=False))
        nh=H[~H.held]; print('  not-held: mean RSI4 at entry',round(nh.rsi_at_entry.mean(),1),'| share RSI>55 at entry',round(100*(nh.rsi_at_entry>55).mean()),'%')
    T.to_csv('trades_wsl1.csv',index=False)
