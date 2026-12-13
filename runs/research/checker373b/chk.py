import pandas as pd, numpy as np, datetime as dt
def elec(y):
    d=dt.date(y,11,1)
    while d.weekday()!=0: d+=dt.timedelta(1)   # first Monday
    return d+dt.timedelta(1)
for y,e in [(2026,'2026-11-03'),(2022,'2022-11-08'),(2018,'2018-11-06'),(2014,'2014-11-04'),(2016,'2016-11-08'),(1936,'1936-11-03')]:
    print('elec',y,elec(y),str(elec(y))==e)
def load(f):
    s=pd.read_csv(f,parse_dates=['Date']).set_index('Date')['Close'].dropna()
    return s
def run(name,f):
    s=load(f); idx=s.index; v=s.values
    print('\n=====',name,idx[0].date(),idx[-1].date(),len(s))
    # data quality
    r=np.log(s).diff().dropna()
    gaps=idx.to_series().diff().dt.days
    print('1930-50 gaps>6d:',gaps['1930':'1950'][gaps['1930':'1950']>6].to_dict() if False else list(gaps['1930':'1950'][gaps['1930':'1950']>6].items())[:10])
    big=r['1930':'1950'][abs(r['1930':'1950'])>0.07]
    print('1930-50 |ret|>7%:',[(d.date(),round(x,3)) for d,x in big.items()])
    print('1930-50 zero-ret days',(r['1930':'1950']==0).sum(),'of',len(r['1930':'1950']))
    def fo(d):  # first close on/after
        i=idx.searchsorted(pd.Timestamp(d)); return i if i<len(idx) else None
    rows=[]
    for y in range(1930,2026):
        E=elec(y); i=fo(E); j=fo(E+dt.timedelta(365)); k=fo(E+dt.timedelta(182))
        if i is None or j is None: continue
        if (idx[i].date()-E).days>7: continue
        rows.append(dict(y=y,ph=y%4,ei=idx[i].date(),w12=v[j]/v[i]-1,w6=(v[k]/v[i]-1) if k is not None else np.nan))
    df=pd.DataFrame(rows)
    print('entry-date offsets (cal days after E) max',max((pd.Timestamp(r.ei)-pd.Timestamp(elec(r.y))).days for r in df.itertuples()))
    # all-days
    ad=[]
    for i in range(len(idx)):
        if not (1930<=idx[i].year<=2025): continue
        j=fo(idx[i]+dt.timedelta(365))
        if j is None: continue
        ad.append(v[j]/v[i]-1)
    ad=np.array(ad); bench=ad.mean(); print('all-days n',len(ad),'mean %.4f'%bench)
    print('phase table (all 1930-2025): n mean median %up worst')
    for p,l in [(2,'MID'),(3,'pre'),(0,'elec'),(1,'post')]:
        x=df[df.ph==p].w12; print(l,len(x),'%.4f %.4f %.1f %.4f'%(x.mean(),x.median(),100*(x>0).mean(),x.min()))
    m=df[(df.ph==2)&(df.y<=2022)].copy()
    mn=m.w12-0.001
    print('MID n',len(m),'net10bp mean %.4f  %%up(net) %.1f'%(mn.mean(),100*(mn>0).mean()))
    for lab,lo,hi in [('A',1930,1974),('B',1978,2022)]:
        h=df[(df.y>=lo)&(df.y<=hi)]
        print('half',lab,'MID n',((h.ph==2).sum()),'mean net %.4f'%(h[h.ph==2].w12.mean()-0.001),
              'phase means',{ {2:'MID',3:'pre',0:'elec',1:'post'}[p]:round(h[h.ph==p].w12.mean(),4) for p in [2,3,0,1]},
              'n/phase',h.groupby('ph').size().to_dict(),
              'MID-bench(all-days full) %.4f'%(h[h.ph==2].w12.mean()-bench))
        if len(h)==0: continue
        means=h.groupby('ph').w12.mean().sort_values(ascending=False); print('   rank order',[int(p) for p in means.index],'MID rank',list(means.index).index(2)+1 if 2 in means.index else None)
    oth=df[(df.ph!=2)&(df.y<=2025)].w12.mean()
    print('MID gross mean %.4f; other3 mean %.4f; MID-bench %.4f'%(m.w12.mean(),oth,m.w12.mean()-bench))
    d=m.w12-bench; print('t(MID-bench) %.2f'%(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))))
    print('MID list y: W12 / W6'); print(' '.join('%d:%.3f/%.3f'%(r.y,r.w12,r.w6) for r in m.itertuples()))
    # leave out
    def st(x,l): print(l,'n',len(x),'mean net %.4f'%(x.mean()-0.001),'%%up %.1f'%(100*((x-0.001)>0).mean()))
    st(m[~m.y.isin([1934,1942])].w12,'drop 1934,1942')
    top3=m.nlargest(3,'w12').y.tolist(); st(m[~m.y.isin(top3)].w12,'drop top3 %s'%top3)
    st(m[m.y!=1942].w12,'drop 1942 only'); 
    # 2026
    E=elec(2026); i=fo(E); print('2026 entry',idx[i].date(),v[i],'last',idx[-1].date(),v[-1],'ret %.4f'%(v[-1]/v[i]-1))
    # post-hoc
    ph1=[];ph2=[]
    for y in range(1930,2023,4):
        if idx[0].year>y: continue
        ys=s[str(y)]; nv=ys[ys.index.month==11]; i=idx.get_loc(nv.index[0])
        j=fo(nv.index[0]+dt.timedelta(365)); ph1.append((y,v[j]/v[i]-1))
        o=ys[ys.index.month==10]; lo=o.idxmin(); i=idx.get_loc(lo); j=fo(lo+dt.timedelta(365)); ph2.append((y,v[j]/v[i]-1,lo.date()))
    a=np.array([x[1] for x in ph1]); print('POSTHOC first-Nov-close W12 n',len(a),'mean %.4f median %.4f %%up %.1f worst %.4f'%(a.mean(),np.median(a),100*(a>0).mean(),a.min()))
    # same first-Nov start, all phases
    allp={}
    for y in range(1930,2026):
        if idx[0].year>y: continue
        ys=s[str(y)]; nv=ys[ys.index.month==11]; i=idx.get_loc(nv.index[0]); j=fo(nv.index[0]+dt.timedelta(365))
        if j is None: continue
        allp.setdefault(y%4,[]).append(v[j]/v[i]-1)
    print('  first-Nov phase means',{k:round(np.mean(x),4) for k,x in sorted(allp.items())})
    b=np.array([x[1] for x in ph2]); print('POSTHOC Oct-low (HINDSIGHT) W12 n',len(b),'mean %.4f median %.4f %%up %.1f worst %.4f'%(b.mean(),np.median(b),100*(b>0).mean(),b.min()))
    print('  ',' '.join('%d:%.3f'%(x[0],x[1]) for x in ph2))
run('SPX','data_hist/SPX_yahoo.csv'); run('DJI','data_hist/DJI_yahoo.csv')
