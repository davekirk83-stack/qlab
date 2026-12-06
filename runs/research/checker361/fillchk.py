from data import *
import glob
NY='America/New_York'
a=main(); f=fill()
T=pd.read_csv(R+'data_nq_cache/nq_true_delta_5m.csv.gz'); T['ts']=pd.to_datetime(T.ts_recv,utc=True).dt.tz_localize(None)
print('true span',T.ts.min(),T.ts.max(),len(T))
def cmp(name,b,ref,lo=None,hi=None):
    j=b.merge(ref,on='ts',suffixes=('','_r'))
    if lo is not None: j=j[(j.ts>=lo)&(j.ts<hi)]
    x=j.close-j.open; y=j.close_r-j.open_r
    r=(j.high-j.low); rr=(j.high_r-j.low_r)
    ok=(rr>0)&(r>0)
    # lead/lag using consecutive-bar pairs only
    j=j.sort_values('ts'); dt=j.ts.diff().dt.total_seconds()
    xs=x.values; ys=y.values; c=(dt.values[1:]==300)
    lagp=np.corrcoef(xs[1:][c],ys[:-1][c])[0,1]   # mine(t) vs ref(t-1): mine lags
    lagm=np.corrcoef(xs[:-1][c],ys[1:][c])[0,1]   # mine(t) vs ref(t+1): mine leads
    cc=np.corrcoef(j.close.diff().values[1:][c],j.close_r.diff().values[1:][c])[0,1]
    print('%s: n %d days %d | corr(c-o) %.4f | corr close-to-close chg %.4f | lag-1 (bars vs ref t-1) %.4f | lead+1 (vs ref t+1) %.4f | median range ratio %.4f | mean %.4f | median basis(close-ref) %.2f sd %.2f | hi/lo corr of basis-adj: %.4f'%(
        name,len(j),j.ts.dt.date.nunique(),np.corrcoef(xs,ys)[0,1],cc,lagp,lagm,(r[ok]/rr[ok]).median(),r.sum()/rr.sum(),(j.close-j.close_r).median(),(j.close-j.close_r).std(),np.corrcoef(r,rr)[0,1]))
F5=to5(f); A5=to5(a)
cmp('FILL-only vs true futures',F5,T)
cmp('MAIN-only vs true futures',A5,T)
# earlier years vs nq_5m yearly cache files
Y=pd.concat([pd.read_csv(x) for x in sorted(glob.glob(R+'data_nq_cache/nq_5m_20*.csv.gz'))]); Y['ts']=pd.to_datetime(Y.ts,utc=True).dt.tz_localize(None)
for y in range(2020,2026):
    lo=pd.Timestamp('%d-01-01'%y);hi=pd.Timestamp('%d-01-01'%(y+1))
    cmp('FILL vs nq_5m_%d'%y,F5,Y,lo,hi); cmp('MAIN vs nq_5m_%d'%y,A5,Y,lo,hi)
N=pd.read_csv(R+'data_nq_cache/nq_5m.csv'); N['ts']=pd.to_datetime(N.ts,utc=True).dt.tz_localize(None)
cmp('FILL vs nq_5m.csv',F5,N); cmp('MAIN vs nq_5m.csv',A5,N)
print('--- 1-minute texture ---')
def tex(name,x):
    x=x.sort_values('ts').reset_index(drop=True)
    o,h,l,c=[x[k].values for k in ('open','high','low','close')]
    cons=(np.diff(x.ts.values)/np.timedelta64(1,'m'))==1
    rep=((o[1:]==o[:-1])&(h[1:]==h[:-1])&(l[1:]==l[:-1])&(c[1:]==c[:-1]))[cons].mean()
    gapoc=np.abs(o[1:]-c[:-1])[cons]
    ret=np.diff(c)[cons]; ac=np.corrcoef(ret[1:],ret[:-1])[0,1]
    dec=pd.Series(np.round((c*1000)%10).astype(int)).value_counts(normalize=True).round(3).to_dict()
    print('%s: n %d | zero-range %.4f%% | o==c %.4f%% | identical-to-prev bar %.4f%% | open==prev close %.2f%% | med|open-prevclose| %.3f | med range %.3f mean %.3f | 1m ret autocorr %.4f | vol==0 %.3f%% med vol %.5f | OHLC bad %d | min-of-hour uniq %d'%(
        name,len(x),100*(h==l).mean(),100*(o==c).mean(),100*rep,100*(gapoc==0).mean(),np.median(gapoc),np.median(h-l),(h-l).mean(),ac,100*(x.vol==0).mean(),x.vol.median(),((h<np.maximum(o,c))|(l>np.minimum(o,c))).sum(),x.ts.dt.minute.nunique()))
    print('    3rd-decimal digit dist of close:',dec, '| seconds!=0:',(x.ts.dt.second!=0).sum())
tex('FILL all',f); tex('MAIN all',a)
for y in (2024,2025,2026):
    tex('FILL %d'%y,f[f.ts.dt.year==y]); tex('MAIN %d'%y,a[a.ts.dt.year==y])
# same-weekday comparison of range: fill days vs main days within +-10 days? compare daily range / fut daily range
print('--- seams ---')
m=merged(); src=np.where(m.ts.isin(f.ts),1,0); m['src']=src
dt=(m.ts.diff().dt.total_seconds()/60).values; ch=np.r_[0,np.diff(src)]
seam=(ch!=0)
s=m[seam]; jump=(m.open.values[seam]-m.close.shift(1).values[seam]); gap=dt[seam]
print('seams',seam.sum(),'gap minutes dist',pd.Series(gap).value_counts().head(5).to_dict())
one=gap==1
print('seam (1-min apart) |open-prevclose|: n %d median %.3f p95 %.3f max %.3f'%(one.sum(),np.median(np.abs(jump[one])),np.quantile(np.abs(jump[one]),.95),np.abs(jump[one]).max()))
allj=np.abs(m.open.values[1:]-m.close.values[:-1])[dt[1:]==1]
print('all 1-min-apart |open-prevclose|: median %.3f p95 %.3f'%(np.median(allj),np.quantile(allj,.95)))
# time shift at finer level: fill 1m vs true 5m can't; test fill 5m built with +-1..3 minute shifts vs true
for sh in (-3,-2,-1,0,1,2,3):
    g=f.copy(); g['ts']=g.ts+pd.Timedelta(minutes=sh); b=to5(g); j=b.merge(T,on='ts',suffixes=('','_r'))
    g2=a[(a.ts>=T.ts.min())].copy(); g2['ts']=g2.ts+pd.Timedelta(minutes=sh); b2=to5(g2); j2=b2.merge(T,on='ts',suffixes=('','_r'))
    print('shift %+d min: FILL corr(c-o) %.4f | MAIN corr(c-o) %.4f'%(sh,np.corrcoef(j.close-j.open,j.close_r-j.open_r)[0,1],np.corrcoef(j2.close-j2.open,j2.close_r-j2.open_r)[0,1]))
# duplicated days: any fill day equal to another day (returns pattern)?
f['d']=f.ts.dt.date; sig=f.groupby('d').apply(lambda g: hash(tuple(np.round(g.close.diff().dropna().values,3)[:300])))
print('fill days with duplicated return-pattern hash:',sig.duplicated().sum())
a['d']=a.ts.dt.date; sa=a.groupby('d').apply(lambda g: hash(tuple(np.round(g.close.diff().dropna().values,3)[:300])))
print('fill days whose pattern equals a main day:',sig.isin(set(sa)).sum())
