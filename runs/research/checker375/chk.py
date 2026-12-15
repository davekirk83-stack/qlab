import pandas as pd, numpy as np
R='/home/claude/qlab/'
def px(f):
    d=pd.read_csv(R+f,index_col=0); d.index=pd.to_datetime(d.index.astype(str).str[:10]); return d.close[~d.index.duplicated()].sort_index()
SPX,NDX=px('data_daily/SPX.csv'),px('data_daily/NDX.csv')
a=pd.read_csv(R+'data_finra/shortvol_all_totals.csv'); a.index=pd.to_datetime(a.date.astype(str)); a=a.sort_index()
s=pd.read_csv(R+'data_finra/shortvol_sel.csv.gz'); s['date']=pd.to_datetime(s.date.astype(str))
def zs(r):
    m=r.rolling(60).mean().shift(1); sd=r.rolling(60).std().shift(1); return (r-m)/sd
series={'ALL->SPX':(zs(a.short/a.total),SPX)}
for sym,p,nm in [('SPY',SPX,'SPY->SPX'),('QQQ',NDX,'QQQ->NDX')]:
    d=s[s.symbol==sym].set_index('date').sort_index(); series[nm]=(zs(d.short/d.total),p)
def run(z,P,shift=0):
    dates=P.index; pos={d:i for i,d in enumerate(dates)}
    zz=z.dropna(); sig=[]
    for d,v in zz.items():
        if d not in pos: continue
        if v>=1.5: sig.append((pos[d]+shift,-1))
        elif v<=-1.5: sig.append((pos[d]+shift,1))
    tr=[]; last=-1
    for i,sd in sorted(sig):
        e=i+1; x=e+5
        if x>=len(dates) or e<=last: continue
        last=x
        ed,xd=dates[e],dates[x]
        g=sd*(P.iloc[x]/P.iloc[e]-1)*1e4
        cost=0.9+1.9*(xd-ed).days
        tr.append((ed,sd,g,g-cost))
    return pd.DataFrame(tr,columns=['ed','side','g','n']),
def summ(P,tr):
    f5=(P.shift(-5)/P-1)*1e4
    out={}
    for per,(lo,hi) in {'TRAIN':('2018-08-01','2021-12-31'),'TEST':('2022-01-01','2030')}.items():
        base=f5[lo:hi].dropna().mean()
        for leg,sd in [('ALL',0),('SHORT',-1),('LONG',1)]:
            t=tr[(tr.ed>=lo)&(tr.ed<=hi)]
            if sd: t=t[t.side==sd]
            if len(t)==0: out[(per,leg)]=(0,)*4;continue
            ex=t.g.mean()-(sd if sd else 0)*base if sd else np.nan
            out[(per,leg)]=(len(t),round(t.n.mean(),1),round((t.n>0).mean()*100),round(ex,1) if sd else None)
    return out
for sh in (0,10):
    print('SHIFT',sh)
    for nm,(z,P) in series.items():
        tr=run(z,P,sh)[0]; o=summ(P,tr)
        print(nm,{f'{k[0]}-{k[1]}':v for k,v in o.items()})
# alignment diag
pdts=SPX['2018-08-01':].index
miss_px=[d for d in a.index if d not in SPX.index]; miss_fin=[d for d in pdts if d not in a.index]
print('finra dates not in SPX',len(miss_px),miss_px[:5],'SPX dates not in finra',len(miss_fin),miss_fin[:5])
r=a.short/a.total; print('ratio min/max',r.min(),r.max(),'zmax',zs(r).max(),zs(r).min())
# Part B
mem=pd.read_csv(R+'data_stocks_sp500_membership.csv',parse_dates=['start_date','end_date'])
mm={}
for t,g in mem.groupby('ticker'): mm[t]=list(zip(g.start_date,g.end_date))
import os
close={}
for sym in s.symbol.unique():
    f=R+f'data_stocks/{sym}.csv.gz'
    if os.path.exists(f):
        d=pd.read_csv(f,index_col=0,parse_dates=True); close[sym]=d.Close[~d.index.duplicated()]
C=pd.DataFrame(close).sort_index()
ratio=(s.pivot(index='date',columns='symbol',values='short')/s.pivot(index='date',columns='symbol',values='total'))
vol=s.pivot(index='date',columns='symbol',values='total')
Z=ratio.apply(zs); V=vol.rolling(60).mean().shift(1)
cal=[d for d in SPX['2018-08-01':].index if d in Z.index]
dts=SPX.index; res=[]
for k in range(60,len(cal),5):
    t=cal[k]; i=dts.get_loc(t)
    if i+6>=len(dts): break
    e,x=dts[i+1],dts[i+6]
    rows=[]
    for sym in C.columns:
        if sym=='SPY' or sym=='QQQ' or sym not in mm: continue
        if not any(st<=t and (pd.isna(en) or t<=en) for st,en in mm[sym]): continue
        z=Z.at[t,sym]; v=V.at[t,sym]
        if pd.isna(z) or pd.isna(v) or v<5e5: continue
        c0,c1=C.at[e,sym] if e in C.index else np.nan, C.at[x,sym] if x in C.index else np.nan
        if pd.isna(c0) or pd.isna(c1): continue
        rows.append((z,(c1/c0-1)*1e4))
    if len(rows)<50: continue
    q=pd.DataFrame(rows,columns=['z','r']); n=max(1,len(q)//10); q=q.sort_values('z')
    res.append((t,q.r.iloc[:n].mean(),q.r.iloc[-n:].mean(),q.r.mean(),len(q)))
B=pd.DataFrame(res,columns=['t','lo','hi','all','n']).set_index('t')
for nm,sl in [('TRAIN',B[:'2021-12-31']),('TEST',B['2022-01-01':])]:
    print('B',nm,len(sl),'avgN',round(sl.n.mean()),sl[['lo','hi','all']].mean().round(1).to_dict(),'spread',round((sl.lo-sl.hi).mean(),1))
y=B.groupby(B.index.year).apply(lambda g:(g.lo-g['all']).mean()); print((y>0).sum(),'of',len(y),y.round(1).to_dict())
