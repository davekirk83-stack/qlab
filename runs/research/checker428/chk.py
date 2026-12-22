import pandas as pd, numpy as np, sys
R='/home/claude/qlab/'
COST=3e-4; FIN=0.07/365
def hist(f):
    d=pd.read_csv(R+'data_hist/'+f,parse_dates=['Date']).set_index('Date')['Close'].dropna()
    return d
def daily(n):
    d=pd.read_csv(R+f'data_daily/{n}.csv',index_col=0)
    ix=pd.to_datetime(d.index,utc=True)
    if n=='ASX': ix=ix+pd.Timedelta(hours=12)
    s=pd.Series(d['close'].values,index=ix.tz_localize(None).normalize()).dropna()
    return s[~s.index.duplicated(keep='last')].sort_index()
def trades(c,mon_cut=0.01,wk_cut=-0.02,cost=COST,fin=FIN):
    c=c.sort_index()
    r=c.pct_change()
    nxt=c.shift(-1)/c-1
    nights=pd.Series((c.index[1:]-c.index[:-1]).days,index=c.index[:-1]).reindex(c.index)
    wk=c.resample('W-FRI').last().dropna()      # only weeks with data
    wr=wk.pct_change()
    # previous completed W-FRI week for each date: label of week containing date, then the prior weekly obs
    lab=c.index+pd.offsets.Week(weekday=4)*0
    lab=pd.DatetimeIndex([d+pd.Timedelta(days=(4-d.weekday())%7) for d in c.index])
    pos=wk.index.get_indexer(lab)
    prevwr=pd.Series([wr.iloc[p-1] if p>=1 else np.nan for p in pos],index=c.index)
    t=pd.DataFrame({'mon':r,'gross':nxt,'nights':nights,'pw':prevwr})
    t=t[(c.index.weekday==0)&(t.mon<0)].dropna()
    t['net']=t.gross-cost-fin*t.nights
    t['flag']=t.pw<wk_cut; t['hard']=t.mon<-mon_cut
    t['keep']=t.flag|t.hard
    return t
bp=lambda x:1e4*x
def yt(t,col='net'):
    k=t[t.keep].groupby(t[t.keep].index.year)[col].mean(); d=t[~t.keep].groupby(t[~t.keep].index.year)[col].mean()
    x=(k-d).dropna()
    return bp(x.mean()), x.mean()/x.std(ddof=1)*np.sqrt(len(x)), int((x>0).sum()), len(x)
def summ(t,name,col='net'):
    k=t[t.keep][col];d=t[~t.keep][col]
    m,tt,w,n=yt(t,col)
    return f"{name}: KEEP n {len(k)} {bp(k.mean()):+.1f}bp | DEAD n {len(d)} {bp(d.mean()):+.1f}bp | k-d by yr {m:+.1f}bp t {tt:.2f} {w}/{n}"
def eq(x,c):
    # equal stake, additive; pa over calendar span of the index series
    yrs=(c.index[-1]-c.index[0]).days/365.25
    e=x.cumsum(); dd=(e-e.cummax().clip(lower=0)).min()
    ec=(1+x).cumprod(); ddc=(ec/ec.cummax().clip(lower=1)-1).min()
    return f"n {len(x)} {bp(x.mean()):+.1f}bp, {100*(ec.iloc[-1]**(1/yrs)-1):+.2f}%/yr, worst fall {100*ddc:.1f}%"
out=[]
P=lambda s: (print(s),out.append(s))
spxh=hist('SPX_yahoo.csv'); S=spxh['1952-12-01':'1999-12-31']
t=trades(S); t=t['1953':'1999']
P('## 1. S&P 1953-1999 (OOS)'); P(summ(t,'net')); P(summ(t,'gross','gross'))
for f,h,nm in [(1,1,'badwk&hard'),(1,0,'badwk&soft'),(0,1,'nobadwk&hard'),(0,0,'neither')]:
    x=t[(t.flag==f)&(t.hard==h)]; P(f"  {nm} n {len(x)} net {bp(x.net.mean()):+.1f} gross {bp(x.gross.mean()):+.1f}")
for d0 in range(1950,2000,10):
    x=t[(t.index.year>=d0)&(t.index.year<d0+10)]
    P(f"  {d0}s keep n {x.keep.sum()} {bp(x[x.keep].net.mean()):+.1f} / dead n {(~x.keep).sum()} {bp(x[~x.keep].net.mean()):+.1f}")
P('## 5. split'); 
for a,b in [(1953,1979),(1980,1999),(1953,1986),(1988,1999)]:
    x=t[str(a):str(b)]; P(summ(x,f"{a}-{b} net")); P(summ(x,f"{a}-{b} gross",'gross'))
x=t[t.index.year!=1987]; P(summ(x,'ex-1987 net'))
# welch t on trades
from math import sqrt
def welch(a,b): return (a.mean()-b.mean())/sqrt(a.var()/len(a)+b.var()/len(b))
P(f"trade-level Welch t keep v dead 1953-99: {welch(t[t.keep].net,t[~t.keep].net):.2f}; DEAD t v 0 net {t[~t.keep].net.mean()/t[~t.keep].net.std()*sqrt((~t.keep).sum()):.2f}, gross {t[~t.keep].gross.mean()/t[~t.keep].gross.std()*sqrt((~t.keep).sum()):.2f}")
P('## 2. data checks')
for a,b in [(1928,1949),(1950,1952),(1953,1961),(1962,1979),(1980,1999)]:
    s=spxh[str(a):str(b)]; r=s.pct_change().dropna()
    wd=pd.Series(s.index.weekday).value_counts().sort_index().to_dict()
    P(f"  {a}-{b}: days/yr {len(s)/(b-a+1):.0f}, zero-change {100*(r==0).mean():.1f}%, |r| median {bp(r.abs().median()):.0f}bp, weekdays {wd}")
tm=t.copy(); P(f"  nights distribution of TT trades 53-99: {tm.nights.value_counts().sort_index().to_dict()}")
g=pd.Series(S.index[1:]-S.index[:-1]).dt.days; P(f"  gaps >4 days 1953-99: {[(str(S.index[i].date()),int(v)) for i,v in g[g>4].items()]}")
P('## 1b. in-sample 2000-26')
spx=daily('SPX'); ndx=daily('NDX')
ts=trades(spx); tn=trades(ndx)
P(summ(ts,'SPX'));P(summ(tn,'NDX'))
P('  SPX all: '+eq(ts.net,spx)); P('  SPX keep: '+eq(ts[ts.keep].net,spx)); P('  SPX dead: '+eq(ts[~ts.keep].net,spx))
def pool(lst,c):
    a=pd.concat(lst).sort_index(kind='stable'); return a
both=pd.concat([ts.assign(s='SPX'),tn.assign(s='NDX')]).sort_index(kind='stable')
def eqp(x,nbook=2):
    # each book half the capital
    d=x.groupby(level=0).sum()/nbook; return eq(d,spx).split(', ',1)[1]
for nm,x in [('all',both),('keep',both[both.keep]),('dead',both[~both.keep])]:
    P(f"  S&P+NDX {nm}: n {len(x)} {bp(x.net.mean()):+.1f}bp, {eqp(x.net)}")
P('## 3. other markets')
dj=hist('DJI_yahoo.csv'); td=trades(dj['1991-12-01':'1999-12-31'])['1992':'1999']; P(summ(td,'DJI 1992-99'))
tx=trades(spxh['1927':'1952'])['1928':'1952']; P(summ(tx,'SPX 1928-52 (Sat sessions, S&P90; comment only)'))
allt=[]
for n in 'AEX ASX CAC DAX FTSE HSI IBEX KOSPI N225 SMI STOXX50 TSX DJI RUT'.split():
    c=daily(n); x=trades(c); allt.append(x.assign(s=n)); P('  '+summ(x,n))
for nm,names in [('14 pooled',None),('12 non-US',['DJI','RUT'])]:
    A=pd.concat(allt); 
    if names: A=A[~A.s.isin(names)]
    P(f"  {nm} raw: KEEP n {A.keep.sum()} {bp(A[A.keep].net.mean()):+.1f} DEAD n {(~A.keep).sum()} {bp(A[~A.keep].net.mean()):+.1f}")
    k=A[A.keep].groupby(level=0).net.mean(); d=A[~A.keep].groupby(level=0).net.mean()
    ky=k.groupby(k.index.year).mean(); dy=d.groupby(d.index.year).mean(); z=(ky-dy).dropna()
    P(f"  {nm} one obs/date: KEEP dates {len(k)} {bp(k.mean()):+.1f} t {k.mean()/k.std()*sqrt(len(k)):.2f} | DEAD dates {len(d)} {bp(d.mean()):+.1f} t {d.mean()/d.std()*sqrt(len(d)):.2f} | k-d by yr {bp(z.mean()):+.1f} t {z.mean()/z.std()*sqrt(len(z)):.2f} {(z>0).sum()}/{len(z)}")
P('## 4. threshold grid: DEAD net bp (n) / KEEP net bp / k-d yr t')
for nm,src in [('SPX 1953-99',[(S,'1953','1999')]),('SPX+NDX 2000-26',[(spx,'2000','2026'),(ndx,'2000','2026')])]:
    P(nm)
    for wc in [-0.01,-0.02,-0.03]:
        row=f"  wk {wc:+.0%}:"
        for mc in [0.005,0.0075,0.01,0.015]:
            x=pd.concat([trades(c,mc,wc)[a:b] for c,a,b in src])
            d=x[~x.keep]; k=x[x.keep]
            row+=f"  mon {mc:.2%}: D {bp(d.net.mean()):+.1f}(g {bp(d.gross.mean()):+.1f}, n{len(d)}) K {bp(k.net.mean()):+.1f} t{yt(x)[1]:.1f} |"
        P(row)
P('## 6. SPX 2000-26 detail')
d=ts[~ts.keep]; y=d.groupby(d.index.year).net.agg(['size','mean','sum']); ky=ts[ts.keep].groupby(ts[ts.keep].index.year).net.agg(['size','mean','sum'])
P('  year: dead n, mean bp, sum% | keep n, mean bp, sum%')
for yr in range(2000,2027):
    a=y.loc[yr] if yr in y.index else None; b=ky.loc[yr] if yr in ky.index else None
    fa=f"{int(a['size'])}, {bp(a['mean']):+.0f}, {100*a['sum']:+.2f}" if a is not None else '0'
    fb=f"{int(b['size'])}, {bp(b['mean']):+.0f}, {100*b['sum']:+.2f}" if b is not None else '0'
    P(f"  {yr}: {fa} | {fb}")
P(f"  DEAD years positive {(y['mean']>0).sum()}/{len(y)}; gross dead mean {bp(d.gross.mean()):+.1f}")
w=ts[ts.keep].nsmallest(5,'net'); 
for i,r in w.iterrows(): P(f"  worst keep {i.date()} mon {100*r.mon:+.2f}% prevwk {100*r.pw:+.2f}% net {100*r.net:+.2f}%")
w=ts[~ts.keep].nsmallest(3,'net')
for i,r in w.iterrows(): P(f"  worst dead {i.date()} net {100*r.net:+.2f}%")
def mdd(x): 
    e=x.cumsum(); return 100*(e-e.cummax().clip(lower=0)).min(), 100*e.iloc[-1]
P(f"  additive maxDD / total: all {mdd(ts.net)[0]:.1f}% / {mdd(ts.net)[1]:+.1f}% ; keep {mdd(ts[ts.keep].net)[0]:.1f}% / {mdd(ts[ts.keep].net)[1]:+.1f}% ; dead {mdd(d.net)[0]:.1f}% / {mdd(d.net)[1]:+.1f}%")
for a,b in [('2000','2008'),('2009','2017'),('2018','2023'),('2024','2026'),('2021','2026')]:
    P('  '+summ(ts[a:b],f"SPX {a}-{b}")+f" | sum keep {100*ts[a:b][ts[a:b].keep].net.sum():+.2f}% dead {100*ts[a:b][~ts[a:b].keep].net.sum():+.2f}%")
    P('  '+summ(both[a:b],f"S+N {a}-{b}"))
open('raw_output.txt','w').write('\n'.join(out))
