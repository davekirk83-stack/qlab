import pandas as pd, numpy as np
pd.set_option('display.width',250); pd.set_option('display.max_rows',200); pd.set_option('display.max_columns',40)
R='/home/claude/qlab'
m=pd.read_csv(f'{R}/runs/research/checker408/mine.csv').set_index('ticker')
a=pd.read_csv(f'{R}/runs/valuescan/all.csv').set_index('ticker')
j=m.join(a,rsuffix='_t',how='outer')
print('in mine not theirs',[t for t in m.index if t not in a.index],' theirs elig',a.mf_rank.notna().sum(),'mine',m.mf_roc_simple.notna().sum(), m.mf_roc_g.notna().sum())
print('elig theirs not mine',j.index[j.mf_rank.notna()&j.mf_roc_g.isna()].tolist()); print('elig mine not theirs',j.index[j.mf_rank.isna()&j.mf_roc_g.notna()].tolist())
for roc in ['roc_simple','roc_g']:
    print('==',roc)
    for mk in ['US','UK']:
        k=(j.mkt==mk)
        x=j[k&j['mf_'+roc].notna()&j.mf_rank.notna()]
        print(mk,'n',len(x),'spearman MF',round(x['mf_'+roc].corr(x.mf_rank,method='spearman'),4),'roc spearman',round(x[roc].corr(x.roc,method='spearman'),4),'median |roc ratio-1|',round((x[roc]/x.roc-1).abs().median(),4))
        n=30 if mk=='US' else 10
        mine=j[k&j['comb_'+roc]].sort_values('mf_'+roc).head(n).index.tolist()
        th=j[k&(j.combined==True)].sort_values('mf_rank').head(n).index.tolist()
        print(mk,'top overlap',len(set(mine)&set(th)),'/',len(th),'mine n',len(mine),'only mine',sorted(set(mine)-set(th)),'only theirs',sorted(set(th)-set(mine)))
x=j[j.ev_ebit.notna()&j.ev_ebit_t.notna()]
print('EV/EBIT: n',len(x),'median abs rel diff',((x.ev_ebit/x.ev_ebit_t-1).abs()).median(),'within 2%',((x.ev_ebit/x.ev_ebit_t-1).abs()<0.02).mean(),'within 10%',((x.ev_ebit/x.ev_ebit_t-1).abs()<0.10).mean())
for mk in ['US','UK']:
    y=x[x.mkt==mk]; print(mk,'ev_ebit within 2%',((y.ev_ebit/y.ev_ebit_t-1).abs()<0.02).mean(), 'spearman AM', y.am_rank.corr(y.am_rank_t,method='spearman'))
x=j[j.fscore.notna()&j.fscore_t.notna()]
dd=(x.fscore-x.fscore_t)
print('F: n',len(x),'exact',(dd==0).mean().round(4),'within1',(dd.abs()<=1).mean().round(4)); print(dd.value_counts().sort_index().to_dict())
print('f_known mine v theirs', pd.crosstab(x.f_known,x.f_known_t))
x=j[j.npy.notna()&j.payout_yld.notna()]
print('payout: corr',x.npy.corr(x.payout_yld),'within .002',((x.npy-x.payout_yld).abs()<0.002).mean(), 'neg theirs',(a.payout_yld<0).sum(),'neg mine',(m.npy<0).sum())
print('vol corr',j.vol.corr(j.vol3y),'median ratio',(j.vol/j.vol3y).median(),'mom corr',j.mom.corr(j.mom12_1),'mom within .01',((j.mom-j.mom12_1).abs()<0.01).mean())
print('above200 agree',(j.above200.astype(str)==j.above200_t.astype(str)).mean())
x=j[j.cons_rank.notna()|j.cons_rank_t.notna()]
print('cons: both',(j.cons_rank.notna()&j.cons_rank_t.notna()).sum(),'mine only',(j.cons_rank.notna()&j.cons_rank_t.isna()).sum(),'theirs only',(j.cons_rank.isna()&j.cons_rank_t.notna()).sum(), 'spearman',j.cons_rank.corr(j.cons_rank_t,method='spearman'))
print('acct year differs', (pd.to_datetime(j.end)!=pd.to_datetime(j.acct_year)).sum()); print(j[pd.to_datetime(j.end)!=pd.to_datetime(j.acct_year)][['end','acct_year','newest_end','skipped_newest']])
j.to_csv(f'{R}/runs/research/checker408/joined.csv')
