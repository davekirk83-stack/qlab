import pandas as pd, numpy as np, re
pd.set_option('display.width',200)
def dc(y,n):  # y decimal, n years, semiannual par bond
    c=y/2; m=2*n; k=np.arange(1,m+1); v=1/(1+y/2)
    cf=np.full(m,c*100/1.0); cf=np.full(m,c); cf[-1]+=1
    P=(cf*v**k).sum()
    D=(cf*k*v**k).sum()/2/P/(1+y/2)
    C=(cf*k*(k+1)*v**(k+2)).sum()/4/P
    return D,C
def proxy(path,col,n):
    s=pd.read_csv(path,index_col=0,parse_dates=True)[col]
    s=pd.to_numeric(s,errors='coerce').dropna()
    y=s/100; dy=y.diff()
    DC=np.array([dc(v,n) for v in y.shift(1).fillna(y.iloc[0])])
    r=-DC[:,0]*dy+0.5*DC[:,1]*dy**2
    return pd.Series(r,index=y.index).iloc[1:]
cost=0.00015
a=pd.read_csv('/home/claude/qlab/data_macro/treasury_auctions.csv',parse_dates=['auctionDate'])
def fam(kind):
    t=a.term
    if kind=='10': m=(t=='10-Year')|t.str.match(r'^9-Year (9|10|11)-Month$')
    else: m=(t=='30-Year')|t.str.match(r'^29-Year .*')
    return a[m]
cpi=pd.Timestamp
cp=sorted(pd.to_datetime(re.findall(r'\d{4}-\d{2}-\d{2}',open('/home/claude/qlab/data_cpi_dates.txt').read())))
cps=set(cp)
def trades(r,dates,shift=0,entry_off=4,exit_off=1):
    idx=r.index; out=[]
    # r index = return days. position of day A in observed yields = loc in r idx (A observed)
    for A in dates:
        if A not in idx: continue
        i=idx.get_loc(A)+shift
        # window return days i-(entry_off-1) .. i-exit_off
        lo=i-entry_off+1; hi=i-exit_off
        if lo<0 or hi>=len(idx) or hi<lo: continue
        w=r.iloc[lo:hi+1]
        out.append((idx[lo-1] if lo>0 else idx[0], idx[hi], -w.sum()-cost, -w.sum(), idx[i-shift]))
    return pd.DataFrame(out,columns=['entry','exit','net','gross','A'])
def st(x,lab):
    x=np.asarray(x)*1e4
    if len(x)<2: return f'{lab}: n={len(x)}'
    t=x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
    return f'{lab:34s} n={len(x):4d} mean={x.mean():7.2f}bp hit={np.mean(x>0):.2f} t={t:5.2f} worst={x.min():8.1f}'
def per(df,lo,hi): return df[(df.entry>=lo)&(df.entry<=hi)]
P={'TEST':('2010-01-01','2026-12-10'),'2010-17':('2010-01-01','2017-12-31'),'2018-26':('2018-01-01','2026-12-10'),'TRAIN':('1990-01-01','2009-12-31')}
r10=proxy('/home/claude/qlab/data_macro/DGS10.csv','DGS10',10)
d10=fam('10').auctionDate
print('dups',d10.duplicated().sum(),'weekend',(d10.dt.dayofweek>=5).sum(),'not in DGS10',(~d10.isin(r10.index)&(d10>='1990')).sum())
print(d10[d10>='2010'].groupby(d10.dt.year).size().to_dict())
print(d10[~d10.isin(r10.index)&(d10>='1990')].tolist())
T=trades(r10,d10)
for k,(lo,hi) in P.items(): print(st(per(T,lo,hi).net,k+' short net'))
# baseline: mean of 3-day sum over all days, net of nothing (gross short)
roll3=-(r10.rolling(3).sum()).dropna()
for k,(lo,hi) in P.items():
    tt=per(T,lo,hi); b=roll3[(roll3.index>=lo)&(roll3.index<=hi)]
    ex=tt.gross.mean()*1e4-b.mean()*1e4
    print(k,'baseline short 3d mean bp %.2f  trade gross %.2f  excess(gross) %.2f  excess net %.2f'%(b.mean()*1e4,tt.gross.mean()*1e4,ex,ex-1.5))
# excess t-stat vs baseline (test)
tt=per(T,*P['TEST']);b=roll3[(roll3.index>='2010')&(roll3.index<='2026-12-10')].mean()
print(st(tt.gross-b,'TEST excess gross vs base'))
# placebo
for s in (10,-10,5,-5):
    Tp=trades(r10,d10,shift=s)
    print(st(per(Tp,*P['TEST']).net,f'placebo shift {s:+d}'))
# yearly
tt=per(T,*P['TEST']).copy(); tt['y']=tt.entry.dt.year
print((tt.groupby('y').net.mean()*1e4).round(1).to_dict())
print('years positive',(tt.groupby('y').net.mean()>0).sum(),'of',tt.y.nunique())
x=tt.net.sort_values()*1e4
print('drop top5',st(x.iloc[:-5],'TEST drop top5'),'| drop top10',st(x.iloc[:-10],'drop top10'))
print('median',x.median(), 'top5',x.tail(5).round(0).tolist(),'bottom3',x.head(3).round(0).tolist())
# timing
print(st(per(trades(r10,d10,entry_off=3,exit_off=1),*P['TEST']).net,'entry 1 day later (A-3..A-1)'))
print(st(per(trades(r10,d10,entry_off=4,exit_off=2),*P['TEST']).net,'exit 1 day earlier (A-4..A-2)'))
print(st(per(trades(r10,d10,entry_off=4,exit_off=0),*P['TEST']).net,'exit at A close (incl auction day)'))
for k in range(1,6):
    print('single day A-%d'%k, st(per(trades(r10,d10,entry_off=k+1,exit_off=k),*P['TEST']).net+cost*0,'  gross-ish (net, cost incl)'))
# events
def has_event(df,r):
    idx=r.index; res=[]
    for _,t in df.iterrows():
        days=idx[(idx>t.entry)&(idx<=t.exit)]
        c=any(d in cps for d in days)
        nfp=any((d.dayofweek==4 and d.day<=7) for d in days)
        res.append((c,nfp))
    return np.array(res)
ev=has_event(tt,r10)
print('cpi in window',ev[:,0].sum(),'nfp',ev[:,1].sum(),'either',ev.any(1).sum())
for lab,m in (('with CPI',ev[:,0]),('no CPI',~ev[:,0]),('with NFP',ev[:,1]),('no NFP',~ev[:,1]),('no event',~ev.any(1)),('event',ev.any(1))):
    print(st(tt.net[m],lab))
print('cpi dates range',cp[0],cp[-1],len(cp))
# futures
f=pd.read_csv('/home/claude/qlab/data_daily/TNOTE.csv',index_col=0); f.index=pd.to_datetime(f.index,utc=True).tz_localize(None).normalize()
fr=f.close.pct_change().dropna()
def rollbad(d0,d1):
    for d in pd.date_range(d0,d1):
        if d.month in(3,6,9,12) and 15<=d.day<=26: return True
    return False
def ftr(r,dates,idxsrc=None):
    out=[]
    idx=r.index
    for A in dates:
        j=idx.searchsorted(A)
        if j>=len(idx) or idx[j]!=A: continue
        lo=j-3;hi=j-1
        if lo<1: continue
        w=r.iloc[lo:hi+1]
        e=idx[lo-1];x=idx[hi]
        if rollbad(e,x): continue
        out.append((e,x,-w.sum()-cost,-w.sum(),A))
    return pd.DataFrame(out,columns=['entry','exit','net','gross','A'])
Tf=ftr(fr,d10)
print(f.index[0],f.index[-1])
for k,(lo,hi) in P.items(): print(st(per(Tf,lo,hi).net,'TNOTE '+k))
for k in('TEST',):
    b=-(fr.rolling(3).sum()).dropna(); b=b[(b.index>='2010')&(b.index<='2026-12-10')].mean()
    print('TNOTE baseline',b*1e4,'excess',st(per(Tf,*P[k]).gross-b,'TNOTE excess gross'))
# IEF
ief=pd.read_csv('/home/claude/qlab/data_alpaca/IEF_1day.csv.gz'); ief.index=pd.to_datetime(ief.ts,utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
ir=ief.close.pct_change().dropna()
Ti=ftr(ir,d10); Ti=Ti  # no roll issue but dropped for rolls; recompute without
def ftr2(r,dates):
    out=[];idx=r.index
    for A in dates:
        j=idx.searchsorted(A)
        if j>=len(idx) or idx[j]!=A or j-3<1: continue
        w=r.iloc[j-3:j]; out.append((idx[j-4],idx[j-1],-w.sum()-cost,-w.sum(),A))
    return pd.DataFrame(out,columns=['entry','exit','net','gross','A'])
Ti=ftr2(ir,d10); Ti=Ti[Ti.entry>='2016']
b=-(ir.rolling(3).sum()).dropna().mean()
print(st(Ti.net,'IEF 2016+ net (no div adj)'),'baseline %.2f'%(b*1e4)); print(st(Ti.gross-b,'IEF excess gross'))
# DGS10 same period for comparison
print(st(T[T.entry>='2016'].net,'DGS10 proxy 2016+'))
# 30y
r30=proxy('/home/claude/qlab/data_macro/DGS30.csv','DGS30',30); d30=fam('30').auctionDate
print('30y dates',len(d30[d30>='2010']),'missing',(~d30.isin(r30.index)&(d30>='1990')).sum())
T30=trades(r30,d30); b30=-(r30.rolling(3).sum()).dropna()
for k,(lo,hi) in P.items():
    tt3=per(T30,lo,hi); bb=b30[(b30.index>=lo)&(b30.index<=hi)].mean()
    print(st(tt3.net,'30y '+k),'excess gross %.2f'%((tt3.gross.mean()-bb)*1e4))
for s in (10,-10): print(st(per(trades(r30,d30,shift=s),*P['TEST']).net,f'30y placebo {s:+d}'))
# DGS10 data gaps: holiday handling
s=pd.read_csv('/home/claude/qlab/data_macro/DGS10.csv',index_col=0,parse_dates=True).DGS10
print('NaN rows 2010+',s['2010':].isna().sum(),'max calendar gap 2010+',s['2010':].dropna().index.to_series().diff().max())
# list last 10 test dates & a spot check
print(d10[d10>='2025-06'].dt.strftime('%Y-%m-%d (%a)').tolist())
T.to_csv('runs/research/checker374a/trades10.csv',index=False)
