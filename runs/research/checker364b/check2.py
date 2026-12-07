exec(open('runs/research/checker364b/check.py').read().split("# last month")[0])
import pandas.tseries.offsets as o
# calendar check: TNOTE vs SPX dates
cal=S.index[(S.index>=T.index[0])&(S.index<=T.index[-1])]
miss=cal.difference(T.index); extra=T.index.difference(cal)
print('SPX days missing in TNOTE',len(miss),'TNOTE days not in SPX',len(extra))
print('missing sample',list(miss.strftime('%Y-%m-%d'))[:15])
# month-end per TNOTE vs per SPX calendar mismatch
def lastd(idx): 
    s=idx.to_series(); return set(s.groupby([s.dt.year,s.dt.month]).max())
lt=lastd(T.index); ls=lastd(cal)
mm=sorted(ls-lt); print('SPX-calendar month-ends not a TNOTE bar:',len(mm),[d.strftime('%Y-%m-%d') for d in mm][:20])
print('bond mkt note: SIFMA early closes/holidays (Columbus, Veterans) differ from equities -> TNOTE has bars on those days:',len(extra))
# partial month drop
T2=T[T.index<'2026-11-01']
sT=w1(T2)
sets2={'TRAIN 00-12':('2000-09','2012-12'),'TEST 13-26':('2013-01','2026-10'),'T1 13-19':('2013-01','2019-12'),'T2 20-26':('2020-01','2026-10')}
print('\nTNOTE excl roll months, Nov-2026 partial dropped');print(rows(sT,sets2,True))
print('\nTNOTE all months');print(rows(sT,sets2,False))
# (1) roll gaps
r=T.close.pct_change()*1e4
tr=T.copy(); tr['ret']=r
print('\nTop 25 |daily ret| bp in TNOTE:'); 
top=tr.ret.abs().sort_values(ascending=False).head(25).index.sort_values()
lm=T.index.to_series().groupby([T.index.year,T.index.month]).transform('max')
for d in top: print(d.date(),round(tr.ret[d],1),'monthend' if d==lm[d] else '', 'days-to-ME',(T.index[(T.index.year==d.year)&(T.index.month==d.month)]>d).sum())
# roll months only Mar/Jun/Sep/Dec for 10y futures (H,M,U,Z). Roll gap day typically ~ last 7-10 days of month prior to delivery month i.e. Feb,May,Aug,Nov end.
# detect via open vs prev close gap: continuous series with back-adjust? check gap open vs prev close
gap=(T.open/T.close.shift()-1)*1e4
print('\nopen-vs-prev-close gap stats bp: std',gap.std().round(1),' |gap|>30bp count',(gap.abs()>30).sum())
big=gap.abs().sort_values(ascending=False).head(15).index.sort_values()
print([(d.strftime('%Y-%m-%d'),round(gap[d],1)) for d in big])
# does close series jump mid-bar? price level near month-ends of Feb/May/Aug/Nov
print('\nMean daily ret by day-of-month-position in roll months vs others, last 5 days of Feb/May/Aug/Nov with abs>40bp:')
rm=tr[tr.index.month.isin([2,5,8,11])]
rm['pos']=-(rm.groupby([rm.index.year,rm.index.month]).cumcount(ascending=False)+1)
print(rm[(rm.ret.abs()>40)&(rm.pos>=-12)][['ret','pos']].round(1).to_string())
# is W1 in roll months different?
x=sT[sT.index.month.isin([2,5,8,11])]; print('\nW1 in roll months (Feb,May,Aug,Nov) all years: n',len(x),'mean bp',round(x.mean()*1e4,2),'TEST mean',round(x[x.index>=pd.Period('2013-01')].mean()*1e4,2))
x=sT[~sT.index.month.isin([2,5,8,11])]
# Also futures roll typically occurs in Feb/May/Aug/Nov for series built on ... also month-end of Mar/Jun/Sep/Dec? check largest ME gaps
me=sT.abs().sort_values(ascending=False).head(8); print('largest |W1| months',(me*1e4).round(1).to_dict())
# (2) by calendar month TEST
t=sT[(sT.index>=pd.Period('2013-01'))]
bm=pd.DataFrame({'n':t.groupby(t.index.month).size(),'gross':t.groupby(t.index.month).mean()*1e4,'hit%':t.groupby(t.index.month).apply(lambda v:((v*1e4-1.5)>0).mean()*100)}).round(1); print('\nW1 by calendar month TEST'); print(bm.T.to_string())
# (3,placebo) positions
def posret(d,end,start='2013-01-01'):
    d=d[d.index<=end]; rr=d.close.pct_change()
    pos=-(d.groupby([d.index.year,d.index.month]).cumcount(ascending=False)+1)
    df=pd.DataFrame({'r':rr,'pos':pos}); df=df[df.index>=start]
    # exclude partial last month not an issue after cut
    return df
df=posret(T,'2026-10-31')
m=df.groupby('pos').r.agg(['mean','count']); m['mean']*=1e4
pl=m.loc[-21:-1].copy(); pl['rank']=pl['mean'].rank(ascending=False)
print('\nPlacebo TNOTE TEST positions (all months), bp:'); print(pl.round(2).T.to_string())
print('W1 rank among 21:',int(pl.loc[-1,'rank']))
dfx=df[~df.index.month.isin([2,5,8,11])]; m=dfx.groupby('pos').r.mean()*1e4; pl2=m.loc[-21:-1]; print('excl roll months: W1 rank',int(pl2.rank(ascending=False)[-1]),' mean of others',round(pl2.drop(-1).mean(),2),' W1',round(pl2[-1],2), ' std of others',round(pl2.drop(-1).std(),2))
print(pl2.round(1).to_dict())
# 3-day blocks
for nm,dd,end in [('TNOTE all',T,'2026-10-31'),('TNOTE ex-roll',T,'2026-10-31')]:
    df=posret(dd,end)
    if 'ex' in nm: df=df[~df.index.month.isin([2,5,8,11])]
    bl={}
    for k in range(-21,-2):
        bl[k]=df[(df.pos>=k)&(df.pos<=k+2)].groupby([df[(df.pos>=k)&(df.pos<=k+2)].index.year,df[(df.pos>=k)&(df.pos<=k+2)].index.month]).r.sum().mean()*1e4
    b=pd.Series(bl); print('\n',nm,'3-day block sums TEST (block starts at pos k; last-3 = -3):'); print('last3',round(b[-3],2),'rank',int(b.rank(ascending=False)[-3]),'of',len(b),'; others mean',round(b.drop(-3).mean(),2),'sd',round(b.drop(-3).std(),2))
# (4) open to close
for nm,d,end in [('TNOTE',T2,'2026-10-31'),('IEF',I,'2026-12-31'),('TLT',L,'2026-12-31'),('SPX',S,'2026-11-30')]:
    d=d[d.index<=end]; oc=(d.close/d.open-1); co=(d.open/d.close.shift()-1)
    pos=-(d.groupby([d.index.year,d.index.month]).cumcount(ascending=False)+1)
    st='2013-01-01' if nm in('TNOTE','SPX') else '2016-01-01'
    q=pd.DataFrame({'oc':oc,'on':co,'pos':pos}); q=q[q.index>=st]
    if nm=='TNOTE': q=q[~q.index.month.isin([2,5,8,11])]
    a=q[q.pos==-1]; o=q[q.pos!=-1]
    print(f'\n{nm} since {st[:4]} last day: n={len(a)} open->close {a.oc.mean()*1e4:.2f}bp (t {a.oc.mean()/a.oc.std()*np.sqrt(len(a)):.2f}), prev close->open {a.on.mean()*1e4:.2f}bp (t {a.on.mean()/a.on.std()*np.sqrt(len(a)):.2f}) | other days mean oc {o.oc.mean()*1e4:.2f} on {o.on.mean()*1e4:.2f}')
# (5) SPX
sS=w1(S[S.index<='2026-11-30'])
print('\nSPX last-day W1 (cost 1.5bp applied for comparability)');print(rows(sS,{'FULL 00-12':('2000-01','2012-12'),'TEST 13-26':('2013-01','2026-11'),'T1':('2013-01','2019-12'),'T2':('2020-01','2026-11')}))
d=S[S.index<='2026-11-30']; rr=d.close.pct_change(); pos=-(d.groupby([d.index.year,d.index.month]).cumcount(ascending=False)+1)
q=pd.DataFrame({'r':rr,'pos':pos}); q=q[q.index>='2013-01-01']; m=q.groupby('pos').r.mean()*1e4; p=m.loc[-21:-1]
print('SPX placebo W1 rank',int(p.rank(ascending=False)[-1]),'W1',round(p[-1],2),'others mean',round(p.drop(-1).mean(),2),'all-days mean',round(q.r.mean()*1e4,2))
# overlap: correlation of TNOTE W1 and SPX W1
j=pd.concat([sT,sS],axis=1,keys=['b','s']).dropna(); print('corr bond W1 vs SPX W1',round(j.corr().iloc[0,1],2))
# IEF placebo
for nm,d in [('IEF',I),('TLT',L)]:
    d=d[d.index<='2026-11-30']; rr=d.close.pct_change(); pos=-(d.groupby([d.index.year,d.index.month]).cumcount(ascending=False)+1)
    q=pd.DataFrame({'r':rr,'pos':pos}).dropna(); m=q.groupby('pos').r.mean()*1e4; p=m.loc[-21:-1]; print(nm,'placebo rank',int(p.rank(ascending=False)[-1]),'W1',round(p[-1],2),'others',round(p.drop(-1).mean(),2),'sd',round(p.drop(-1).std(),2))
    # distributions: IEF ex-div around first biz day
    x=(q.r*1e4); print(nm,'worst 5 days',x.nsmallest(3).round(0).to_dict())
