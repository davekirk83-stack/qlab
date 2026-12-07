exec(open('runs/research/checker364b/check.py').read().split("# last month")[0])
T=T[T.index<'2026-11-01']
# missing days list
cal=S.index[(S.index>=T.index[0])&(S.index<=T.index[-1])]
print('missing vs SPX:',[d.strftime('%Y-%m-%d') for d in cal.difference(T.index)])
# month-end bars where previous bar is >4 calendar days earlier
lm=T.index.to_series().groupby([T.index.year,T.index.month]).transform('max')
me=T.index[T.index==lm]; gapd=pd.Series(T.index,index=T.index).diff().dt.days
print('month-end bars preceded by >4 cal-day gap:',[(d.strftime('%Y-%m-%d'),int(gapd[d])) for d in me if gapd[d]>4])
print('last bar of June 2008:',T.index[(T.index.year==2008)&(T.index.month==6)].max().date())
# roll gap: per quarter month, day with biggest |open/prev close gap| in days 15-26
gap=(T.open/T.close.shift()-1)*1e4
rows_=[]
for (y,m),g in T.groupby([T.index.year,T.index.month]):
    if m in (3,6,9,12):
        gg=gap[g.index]; gg=gg[(gg.index.day>=17)]
        d=gg.abs().idxmax(); n_after=(g.index>d).sum()
        rows_.append((d,gg[d],-(n_after+1)))
R=pd.DataFrame(rows_,columns=['date','gap','pos']).set_index('date')
print('quarter-month max-gap days: pos counts',R.pos.value_counts().sort_index().to_dict())
print('mean gap bp by era: <2013',R[R.index<'2013'].gap.mean().round(1),' TEST',R[R.index>='2013'].gap.mean().round(1))
print(R[R.index>='2018'].round(1).T.to_string())
# last bar roll-gap on month-end days? top 3 |gap| in quarter months landing at pos -1
print('roll-candidate on pos -1:',(R.pos==-1).sum())
# placebo excluding detected roll days
rd=set(R.index)
def pl(d,excl):
    rr=d.close.pct_change(); pos=-(d.groupby([d.index.year,d.index.month]).cumcount(ascending=False)+1)
    q=pd.DataFrame({'r':rr,'pos':pos}); q=q[q.index>='2013-01-01']
    if excl: q=q[~q.index.isin(rd)]
    m=q.groupby('pos').r.mean().loc[-21:-1]*1e4; return m
for e in (False,True):
    m=pl(T,e); print('excl roll days' if e else 'raw','W1',round(m[-1],2),'rank',int(m.rank(ascending=False)[-1]),'others mean',round(m.drop(-1).mean(),2),'sd',round(m.drop(-1).std(),2),'z',round((m[-1]-m.drop(-1).mean())/m.drop(-1).std(),2))
# W1 TEST, drop quarter-month with rolls? roll never on W1. W1 mean TEST all months by quarter-end months vs not
s=w1(T); s=s[s.index>=pd.Period('2013-01')]
print('W1 TEST quarter-end months(3,6,9,12) mean',round(s[s.index.month.isin([3,6,9,12])].mean()*1e4,2),' others',round(s[~s.index.month.isin([3,6,9,12])].mean()*1e4,2))
# bootstrap-ish: permutation of position label? p-value of W1 mean by random day-in-month draw
rng=np.random.default_rng(0)
d=T[T.index>='2013-01-01']; rr=d.close.pct_change().dropna()
grp=rr.groupby([rr.index.year,rr.index.month])
arrs=[g.values for _,g in grp]; ref=s.mean()*1e4
sims=[np.mean([a[rng.integers(len(a))] for a in arrs])*1e4 for _ in range(5000)]
print('perm: P(random-day-per-month mean >= W1 mean)=',np.mean(np.array(sims)>=ref),' sim mean',round(np.mean(sims),2),'sd',round(np.std(sims),2))
# first-trading-day / ex-div for IEF: first day of month return
for n,dd in [('IEF',I),('TLT',L)]:
    rr=dd.close.pct_change(); pos=(dd.groupby([dd.index.year,dd.index.month]).cumcount()+1)
    print(n,'first-day-of-month mean bp',round(rr[pos==1].mean()*1e4,2),' last-day',round(rr[(-(dd.groupby([dd.index.year,dd.index.month]).cumcount(ascending=False)+1))==-1].mean()*1e4,2))
