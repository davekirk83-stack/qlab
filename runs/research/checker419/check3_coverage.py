import pandas as pd, numpy as np
SCR='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
U=pd.read_csv('/home/claude/qlab/runs/research/value_history_panel.csv.gz',parse_dates=['date','avail','fy_end'])
P=pd.read_pickle(f'{SCR}/my_panel_clean.pkl'); P=P[(P.date<='2026-10-31')&(P.mcap>3e8)]
EXC=['Financial Services','Utilities','Real Estate']
o=[]
nf=U[~U.sector.isin(EXC)&U.sector.notna()]
o.append(f'HIS PANEL: {len(U)} share-months; non-financial {len(nf)}; with a Magic rank {U.mf_pct.notna().sum()} ({nf.mf_pct.notna().mean():.1%} of non-financial); excluded sectors carrying a rank: {U[U.sector.isin(EXC)].mf_pct.notna().sum()}')
o.append(f'non-financial share-months without Magic rank: {nf.mf_pct.isna().sum()} = no operating figure {nf.opx.isna().sum()}, operating figure but no return-on-capital {(nf.opx.notna()&nf.roc.isna()).sum()}, both present but unranked {(nf.opx.notna()&nf.roc.notna()&nf.mf_pct.isna()).sum()}')
t=nf.assign(miss=nf.mf_pct.isna()).groupby('sector').miss.agg(['mean','sum','size']); o.append('by sector (share missing, count, of):\n'+t.round(3).to_string())
t=nf.assign(miss=nf.mf_pct.isna(),y=nf.date.dt.year).groupby('y').miss.agg(['mean','sum','size']); o.append('by year:\n'+t.round(3).to_string())
# which raw item is missing (from my build, same share-months)
M=nf.merge(P,on=['date','ticker'],how='left',suffixes=('_u',''))
m=M[M.mf_pct.isna()]
o.append('of his unranked non-financial share-months, raw item missing in the first-filed 10-K (my reading): '+str({k:int(m[k].isna().sum()) for k in ['ebit','ca','cl','ppe','cash']})+f'; no debt tag at all {int((m.debt_any==False).sum())}; total {len(m)}')
o.append('his ranked rows where OperatingIncomeLoss tag is absent (operating figure is a substitute): '+str(int((M.mf_pct.notna()&M.ebit.isna()).sum()))+f' of {int(M.mf_pct.notna().sum())}; tickers {M[M.mf_pct.notna()&M.ebit.isna()].ticker.nunique()}')
x=M[M.mf_pct.notna()&M.ebit.isna()]; sub=(x.opx/(x.pretax+x.intexp.fillna(0))).describe(); o.append('   substitute / (pre-tax income + interest): median %.3f, 25%% %.3f, 75%% %.3f'%(sub['50%'],sub['25%'],sub['75%']))
# never-reporters
F=pd.read_pickle(f'{SCR}/facts.pkl'); snap=pd.read_csv('/home/claude/qlab/data_fund/yf/snapshot.csv').set_index('ticker').sector
A=F[F.form.isin(['10-K'])]
tk_all=set(U.ticker); has={t:set(A[A.tag==t].ticker) for t in ['OperatingIncomeLoss','AssetsCurrent','LiabilitiesCurrent','PropertyPlantAndEquipmentNet','CashAndCashEquivalentsAtCarryingValue','NetIncomeLoss','WeightedAverageNumberOfDilutedSharesOutstanding']}
nft=[t for t in tk_all if snap.get(t) not in EXC]
for t,s in has.items():
    miss=sorted(set(nft)-s); o.append(f'non-financial companies with NO {t} in any 10-K: {len(miss)} of {len(nft)}: {miss[:45]}')
# years of OperatingIncomeLoss per company
P2=P[~P.sector.isin(EXC)]
c=P2.groupby('ticker').ebit.apply(lambda s:s.notna().mean()); o.append(f'non-financial companies by share of months with OperatingIncomeLoss: never {int((c==0).sum())}, <50% {int(((c>0)&(c<.5)).sum())}, 50-99% {int(((c>=.5)&(c<1)).sum())}, always {int((c==1).sum())}')
big=P2[P2.ebit.isna()].groupby('ticker').mcap.mean().sort_values(ascending=False).head(25); o.append('largest names lacking the tag (avg market value $bn): '+str((big/1e9).round(0).to_dict()))
# bias: returns of names in / out of the Magic-eligible set
ur=P2.groupby('date').ret1.mean()
a=P2[P2.ebit.notna()&P2.ca.notna()&P2.ppe.notna()].groupby('date').ret1.mean(); b=P2[~(P2.ebit.notna()&P2.ca.notna()&P2.ppe.notna())].groupby('date').ret1.mean()
d=(a-b).dropna(); o.append(f'non-financial eligible minus ineligible names, equal weight: {d.mean()*1200:+.1f}%/yr (t {d.mean()/d.std()*np.sqrt(len(d)):+.1f})')
# rows he drops entirely (no NetIncomeLoss tag)
K=P.merge(U[['date','ticker','mcap']],on=['date','ticker'],how='left',suffixes=('','_u')); K['lost']=K.mcap_u.isna()
o.append(f'share-months with usable accounts+price+membership in my build: {len(K)}; absent from his panel: {int(K.lost.sum())} ({K.lost.mean():.1%}), {K[K.lost].ticker.nunique()} tickers; of the absent, first-filed 10-K has no NetIncomeLoss tag: {(~K[K.lost].ni_tag.astype(bool)).mean():.1%}; history joined across a ticker rename (my addition): {int((K.lost&K.ticker.isin(["META","BALL","COR","CPAY","DOC","BNY","ELV","BKR","WTW","CTRA","LHX","RTX","GL","EG","FI","RVTY","GEN","WBD","PARA","LUMN","J","BBWI","TFC"])).sum())}')
o.append('absent by sector: '+str(K.groupby('sector').lost.mean().round(3).to_dict()))
o.append('absent by year: '+str(K.groupby(K.date.dt.year).lost.mean().round(3).to_dict()))
d=(K[K.lost].groupby('date').ret1.mean()-K[~K.lost].groupby('date').ret1.mean()).dropna(); o.append(f'absent minus present names, equal weight: {d.mean()*1200:+.1f}%/yr (t {d.mean()/d.std()*np.sqrt(len(d)):+.1f})')
open('/home/claude/qlab/runs/research/checker419/check3_coverage.txt','w').write('\n'.join(o)+'\n'); print('\n'.join(o))
