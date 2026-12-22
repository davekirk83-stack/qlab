import pandas as pd, numpy as np
SCR='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
U=pd.read_csv('/home/claude/qlab/runs/research/value_history_panel.csv.gz',parse_dates=['date','avail','fy_end'])
F=pd.read_pickle(f'{SCR}/facts.pkl'); 
for c in ('start','end','filed'): F[c]=pd.to_datetime(F[c])
A=F[F.form.isin(['10-K','10-K/A','10-KT','20-F','20-F/A'])]
# earliest filing date of any annual-form fact dated at the fiscal year end
first=A.groupby(['ticker','end']).filed.min().rename('first_filed').reset_index()
X=U.merge(first,left_on=['ticker','fy_end'],right_on=['ticker','end'],how='left')
print('rows',len(X),'no match on fy_end',X.first_filed.isna().sum())
print('avail == earliest annual filed:',(X.avail==X.first_filed).mean().round(4),' avail earlier than earliest filed:',(X.avail<X.first_filed).sum(),' avail later:',(X.avail>X.first_filed).sum())
print('avail > formation date:',(X.avail>X.date).sum(),' earliest filed > formation date:',(X.first_filed>X.date).sum())
l=X[X.avail>X.first_filed]; print('later cases (distinct ticker-years):', l.drop_duplicates(['ticker','fy_end'])[['ticker','fy_end','avail','first_filed']].head(12).to_string())
# stale: a newer annual report was already filed by formation date
fy=first[first.end.dt.month.notna()]
nf=A[A.start.isna()&(A.tag=='Assets')].groupby(['ticker','filed']).end.max().reset_index()
nf=nf.sort_values('filed').drop_duplicates(['ticker','end'])
st=0; ex=[]
g=dict(list(nf.groupby('ticker')))
for tk,d in U.groupby('ticker'):
    if tk not in g: continue
    n=g[tk].sort_values('filed')
    i=np.searchsorted(n.filed.values,d.date.values,side='right')-1
    latest=np.where(i>=0,n.end.values[np.clip(i,0,None)],np.datetime64('NaT'))
    bad=d[(pd.to_datetime(latest)>d.fy_end.values)]
    st+=len(bad)
    if len(bad): ex.append((tk,len(bad)))
print('rows using an older year although a newer annual report was already filed:',st,'of',len(U), sorted(ex,key=lambda x:-x[1])[:12])
# 20 random rows
S=X.sample(20,random_state=419)[['date','ticker','fy_end','avail','first_filed']]
S['ok']=(S.avail==S.first_filed)&(S.avail<=S.date); print(S.to_string())
# restatement: is his operating figure the first-filed or a later value?
F['val']=F.val.astype(float)
O=F[(F.tag=='OperatingIncomeLoss')&F.start.notna()&((F.end-F.start).dt.days.between(340,385))&F.form.isin(['10-K','10-K/A','10-KT'])].sort_values('filed')
fi=O.drop_duplicates(['ticker','end'],keep='first').set_index(['ticker','end']).val.rename('first_val')
la=O.drop_duplicates(['ticker','end'],keep='last').set_index(['ticker','end']).val.rename('last_val')
Y=U.join(fi,on=['ticker','fy_end']).join(la,on=['ticker','fy_end'])
Y=Y[Y.first_val.notna()&Y.opx.notna()]
r=Y[Y.first_val!=Y.last_val]
print('rows with op income tag',len(Y),'; of which later restated',len(r),'; his value = first-filed in',(np.isclose(r.opx,r.first_val)).sum(),'= restated in',(np.isclose(r.opx,r.last_val)&~np.isclose(r.opx,r.first_val)).sum(),'neither',(~np.isclose(r.opx,r.first_val)&~np.isclose(r.opx,r.last_val)).sum())
n=Y[~np.isclose(Y.opx,Y.first_val)]; print('all rows where his value != first-filed:',len(n), n.drop_duplicates(['ticker','fy_end'])[['ticker','fy_end','avail','opx','first_val','last_val']].head(15).to_string())
