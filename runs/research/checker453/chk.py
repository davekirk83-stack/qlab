import pandas as pd,numpy as np
d=pd.read_csv('data_binance/BTCUSDT_5m.csv.gz');t=d.t.astype('int64').values
o=d.o.values;c=d.c.values
idx={v:i for i,v in enumerate(t)}
lc=np.log(c)
print(pd.to_datetime(t[0],unit='ms'),pd.to_datetime(t[-1],unit='ms'))
H=3600000;D=24*H
days=pd.date_range(pd.to_datetime(t[0],unit='ms').normalize(),pd.to_datetime(t[-1],unit='ms').normalize(),freq='D')
rows=[];drop=0
for dd in days:
    wd=dd.weekday()
    if wd>4: continue
    E=int(dd.value//10**6)+8*H
    if not all(x in idx for x in (E-D,E-12*H,E+12*H-300000,E+D)): drop+=1;continue
    i=idx[E]
    # returns of 5m closes: bar k return = lc[k]-lc[k-1]; window [E-12h,E): bars with open time in [E-12h-5m? ] 
    # bar open time s covers [s,s+5m); close return for bar s ends at s+5m. pre: bars opening E-12h..E-5m (ret = c-c_prev)
    a=idx[E-12*H];b=i;e=idx[E+12*H]
    pre=np.diff(lc[a-1:b]); post=np.diff(lc[b-1:e])  # post: bars E..E+12h-5m
    pv=np.sqrt((pre**2).sum());qv=np.sqrt((post**2).sum())
    ep=pd.Timestamp(E,unit='ms')
    cls=None
    if wd==4:
        nxt=ep+pd.Timedelta(days=7)
        last=nxt.month!=ep.month
        cls=('Q' if ep.month in(3,6,9,12) else 'M') if last else 'W'
    else: cls='P'
    p=o[i];dd_=abs(p-5000*round(p/5000))/5000
    x=o[idx[E+D]]/p-1; pr=p/o[idx[E-D]]-1
    rows.append(dict(cls=cls,wd=wd,yr=ep.year,pv=pv,qv=qv,r=qv/pv,d=dd_,g=x,pr=pr))
df=pd.DataFrame(rows);print('events',len(df),'dropped',drop)
df['half']=np.where(df.yr<=2023,'TRAIN','TEST')
for h in ['ALL','TRAIN','TEST']:
    s=df if h=='ALL' else df[df.half==h]
    print(h)
    for k,g in s.groupby('cls'): print(' ',k,len(g),'medratio %.3f medpre %.5f meand %.4f'%(g.r.median(),g.pv.median(),g.d.mean()))
cost=0.00235
def rep(nm,s,fade=False):
    n=len(s)
    if n==0:return
    gr=(-np.sign(s.pr)*s.g) if fade else s.g
    net=(gr-cost)*1e4
    out=f'{nm}: n={n} net={net.mean():.1f}bp hit={(net>0).mean():.3f}'
    for h in('TRAIN','TEST'):
        m=s.half==h; out+=f' {h}[n={m.sum()} {net[m].mean():.1f}]'
    print(out)
F=df[df.wd==4];rep('Q+M',F[F.cls.isin(['Q','M'])]);rep('allFri',F)
for k in 'QMW':rep(k,F[F.cls==k])
rep('MonThu',df[df.wd<4]);rep('fade Q+M',F[F.cls.isin(['Q','M'])],True)
# gross
print('gross allFri bp',(F.g.mean()*1e4),'MonThu',df[df.wd<4].g.mean()*1e4)
