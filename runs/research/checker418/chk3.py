import numpy as np, pandas as pd
from chk import load
import sys
df=load('USA500IDXUSD',False)
if len(sys.argv)>1:
    fl=pd.read_csv('/home/claude/qlab/data_dukas/USA500IDXUSD_fill_1m.csv.gz',parse_dates=['ts']); df=pd.concat([df,fl]).drop_duplicates('ts').sort_values('ts').reset_index(drop=True)
df['ny']=df.ts.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
df=df.set_index('ny')
ent=df[(df.index.hour==14)&(df.index.minute==0)][['open']]; ent['d']=ent.index.date
ex=df[(df.index.hour==13)&(df.index.minute==59)][['close']]; ex['d']=ex.index.date
ent=ent.set_index('d'); ex=ex.set_index('d')
days=sorted(ent.index)
ann="""2020: 01-29,03-18,04-29,06-10,07-29,09-16,11-05,12-16
2021: 01-27,03-17,04-28,06-16,07-28,09-22,11-03,12-15
2022: 01-26,03-16,05-04,06-15,07-27,09-21,11-02,12-14
2023: 02-01,03-22,05-03,06-14,07-26,09-20,11-01,12-13
2024: 01-31,03-20,05-01,06-12,07-31,09-18,11-07,12-18
2025: 01-29,03-19,05-07,06-18,07-30,09-17,11-05,12-17
2026: 01-28,03-18,04-29,06-17,07-29,09-16,10-28"""
A=set()
for line in ann.split('\n'):
    y,r=line.split(':'); 
    for md in r.split(','): A.add(pd.Timestamp(f'{y}-{md.strip()}').date())
rows=[]
exd=set(ex.index)
alld=sorted(set(ent.index)|exd)
for k,dd in enumerate(days):
    # next trading day with exit bar
    nxt=[x for x in sorted(exd) if x>dd]
    if not nxt: continue
    x=nxt[0]
    if (x-dd).days>4: continue
    o=ent.loc[dd,'open']; cl=ex.loc[x,'close']
    gross=(cl-o)/o*1e4; net=gross-0.4/o*1e4-3
    rows.append((dd,x,x in A,gross,net))
r=pd.DataFrame(rows,columns=['ent','exit','ann','gross','net'])
print('ann days found with window:',r.ann.sum(),'of',len(A),'missing',sorted(A-set(r[r.ann].exit)))
r['late']=pd.to_datetime(r.exit)>=pd.Timestamp('2023-01-01')
for hl,m in (('2020-22',~r.late),('2023-26',r.late),('all',r.late|~r.late)):
    a=r[m&r.ann]; b=r[m&~r.ann]
    print(f'{hl}: FOMC n={len(a)} net={a.net.mean():.1f}bp gross={a.gross.mean():.1f} hit(net>0)={(a.net>0).mean():.3f} hit(gross>0)={(a.gross>0).mean():.3f} | bench n={len(b)} net={b.net.mean():.1f} gross={b.gross.mean():.1f} hit={(b.net>0).mean():.3f}')
a=r[r.ann]; print('t vs 0 (net):',a.net.mean()/(a.net.std()/np.sqrt(len(a))))
print('---')
for dd in [pd.Timestamp(s).date() for s in ('2021-11-02','2021-11-03','2023-03-21','2023-03-22','2026-06-16','2026-06-17')]:
    print(dd, dd in ent.index, dd in exd)
sub=df[(df.index.date>=pd.Timestamp('2021-11-02').date())&(df.index.date<=pd.Timestamp('2021-11-03').date())]
print(sub.index.hour.value_counts().sort_index().to_dict())
