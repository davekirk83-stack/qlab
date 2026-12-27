from common import *
tn=load_tn(); c=tn.close; ret=(c/c.shift(1)-1)*1e4
ym=c.index.to_period('M'); pos=pd.Series(np.arange(len(c)),index=c.index)
frm_end=pos.groupby(ym).transform('max')-pos   # 0 = last session
df=pd.DataFrame({'ret':ret,'k':frm_end,'mo':c.index.month,'yr':c.index.year,'gap':(tn.open/c.shift(1)-1)*1e4})
df['q']=df.mo.isin([3,6,9,12])
for era,(a,b) in {'2000-12':(2000,2012),'2013-26':(2013,2026)}.items():
    d=df[(df.yr>=a)&(df.yr<=b)]
    print(era,'mean daily ret bp by sessions-from-month-end (rows) x quarter-month / pre-quarter(2,5,8,11) / other')
    d=d.assign(grp=np.where(d.q,'Q',np.where(d.mo.isin([2,5,8,11]),'preQ','other')))
    print(d[d.k<=12].pivot_table(index='k',columns='grp',values='ret',aggfunc='mean').round(1).to_string())
    print('overnight gap mean'); print(d[d.k<=12].pivot_table(index='k',columns='grp',values='gap',aggfunc='mean').round(1).to_string())
