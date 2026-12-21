import pandas as pd, numpy as np
ev=[];cur=None
for l in open('data_hurdat/hurdat2.txt'):
    p=[x.strip() for x in l.split(',')]
    if len(p)>=4 and p[0][:2]=='AL' and len(p[0])==8 and not p[0][2:4].isdigit()==False and p[1] and not p[0].isdigit():
        cur=[p[0],p[1],set()];continue
    if not p[0].isdigit(): continue
    la=float(p[4][:-1])*(1 if p[4][-1]=='N' else -1); lo=float(p[5][:-1])*(1 if p[5][-1]=='E' else -1); w=int(p[6])
    for th in (64,96):
        if th not in cur[2] and w>=th and 20<=la<=31 and -98<=lo<=-81.5:
            cur[2].add(th);ev.append((cur[0],cur[1],pd.to_datetime(p[0],format='%Y%m%d'),th))
ev=pd.DataFrame(ev,columns=['id','name','date','th'])
print(ev.groupby('th').size())
C=0.003
def L(n): return pd.read_csv(f'data_commod/{n}.csv',index_col=0,parse_dates=True)['Close'].dropna()
def rets(s,e,N):
    idx=s.index;out=[]
    for _,r in e.iterrows():
        i=idx.searchsorted(r.date,side='right')
        if i+N>=len(idx) or (idx[i]-r.date).days>5 or r.date<idx[0]: continue
        out.append((r.date,idx[i],idx[i+N],s.iloc[i+N]/s.iloc[i]-1))
    return pd.DataFrame(out,columns=['ev','ent','ex','r'])
def dedup(d,s,N,gap=5):
    # keep first event; drop later whose entry within gap trading days of kept entry
    pos={t:k for k,t in enumerate(s.index)};keep=[];last=-99
    for _,r in d.iterrows():
        k=pos[r.ent]
        if k-last>gap: keep.append(r);last=k
    return pd.DataFrame(keep)
def summ(d):
    n=len(d);net=d.r.values-C;y=d.ev.dt.year.values;med=np.median(y)
    return n,d.r.mean()*100,net.mean()*100,net[y<=med].mean()*100,net[y>med].mean()*100,net.mean()/(net.std(ddof=1)/np.sqrt(n)) if n>2 else np.nan
for th in (64,96):
    e=ev[ev.th==th]
    print('\nTH',th,len(e))
    for m in ('GASOLINE','HEATOIL','WTI','NATGAS','ORANGEJUICE'):
        s=L(m)
        for N in (3,5,10):
            d=rets(s,e,N)
            if len(d)<3: continue
            b=((s.shift(-N)/s-1)[s.index.month.isin(range(6,12))].dropna()).mean()*100
            n,g,nt,h1,h2,t=summ(d)
            dd=dedup(d,s,N,5); n2,g2,nt2,h1b,h2b,t2=summ(dd)
            print(f'{m:11s}N={N:2d} n={n:2d} gross{g:+.2f} net{nt:+.2f} h{h1:+.2f}/{h2:+.2f} bench{b:+.2f} exc{g-b:+.2f} t{t:.2f} | dedup n={n2} gross{g2:+.2f} net{nt2:+.2f} exc{g2-b:+.2f} h{h1b:+.2f}/{h2b:+.2f}')
# overlap count & big moves for H, N=5
e=ev[ev.th==64]
for m in ('GASOLINE','HEATOIL','WTI','NATGAS','ORANGEJUICE'):
    s=L(m);d=rets(s,e,5);pos={t:k for k,t in enumerate(s.index)}
    k=[pos[t] for t in d.ent];ov=sum(1 for a,b in zip(k[:-1],k[1:]) if b-a<=5)
    dr=s.pct_change();big=[]
    for _,r in d.iterrows():
        w=dr[(dr.index>=r.ent)&(dr.index<=r.ex)]
        w=w.iloc[1:] # moves inside window after entry
        j=w.abs().idxmax();big.append((w[j],j))
    big.sort(key=lambda x:-abs(x[0]))
    gaps=[(s.index[pos[t]]-s.index[pos[t]-1]).days for t in d.ent]
    print(m,'overlaps(entry within5td):',ov,'of',len(d),'top moves',[(round(a*100,1),str(b.date())) for a,b in big[:4]],'max cal gap in entry',max(gaps))
