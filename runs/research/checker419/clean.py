"""Repair share-count unit faults (filed in thousands/millions) and split double-counts. Works on today's-basis share counts per fiscal year."""
import pandas as pd, numpy as np
SCR='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
P=pd.read_pickle(f'{SCR}/my_panel.pkl')
P['base']=P.sh_raw.where(P.sh_raw>0, P.sh_ref)
# splits after the formation date (to bring to today's basis)
import os
later={}
for tk,d in P.groupby('ticker'):
    x=pd.read_csv(f'/home/claude/qlab/data_fund/px/{tk}.csv.gz',parse_dates=['Date']).set_index('Date')['Stock Splits']; s=x[x>0]
    later[tk]=s
fy=P.drop_duplicates(['ticker','avail'])[['ticker','avail','fy_end','base']].sort_values(['ticker','avail']).copy()
fy['allsplit']=[later[t][later[t].index>a].prod() if len(later[t]) else 1.0 for t,a in zip(fy.ticker,fy.avail)]
fy['T']=fy.base*fy.allsplit
lastpx=P.sort_values('date').groupby('ticker').px.last()
log=[]
def fix(g):
    tk=g.ticker.iloc[0]; T=g['T'].values.astype(float).copy(); note=['']*len(T)
    ok=np.isfinite(T)&(T>0)
    if ok.sum()==0: g['Tc']=np.nan; g['note']='none'; return g
    med=np.median(np.log10(T[ok]))
    for i in range(len(T)):
        if not ok[i]: continue
        k=np.round((med-np.log10(T[i]))/3)
        if k!=0 and abs((med-np.log10(T[i]))-3*k)<0.6: T[i]*=10**(3*k); note[i]='unit'
    # level plausibility: median market value at latest price must be > $0.5bn and < $8tn
    mv=np.median(T[ok])*lastpx[tk]
    while mv<5e8: T*=1e3; mv*=1e3; note=[n or 'unit' for n in note]
    while mv>8e12: T/=1e3; mv/=1e3; note=[n or 'unit' for n in note]
    # split double-count / omission: a year out of line with both neighbours by a split ratio
    rat=sorted(set(later[tk].values)) if len(later[tk]) else []
    for i in range(len(T)):
        if not ok[i]: continue
        nb=[T[j] for j in (i-1,i+1) if 0<=j<len(T) and ok[j]]
        if not nb: continue
        r=T[i]/np.array(nb)
        for k in rat:
            if k<1.4: continue
            if np.all(np.abs(np.log(r/k))<0.2): T[i]/=k; note[i]='split/'; break
            if np.all(np.abs(np.log(r*k))<0.2): T[i]*=k; note[i]='split*'; break
        else:
            if np.all(np.abs(np.log(r))>np.log(2.5)) and len(nb)==2 and abs(np.log(nb[0]/nb[1]))<0.3: T[i]=np.nan; note[i]='drop'
    g['Tc']=T; g['note']=note; return g
fy=pd.concat([fix(g) for _,g in fy.groupby('ticker')])
print(fy.note.value_counts().to_dict())
print(fy[fy.note.isin(['split/','split*','drop'])][['ticker','fy_end','avail','T','Tc','note']].to_string())
P=P.merge(fy[['ticker','avail','Tc','note','allsplit']],on=['ticker','avail'],how='left')
# market value at formation date = today's-basis shares x split-adjusted close (yfinance close is on today's basis)
P['mcap_raw']=P.mcap
P['mcap']=P.Tc*P.px
P['ev']=P.mcap+P.debt-P.cash.fillna(0)+P.mi.fillna(0)
P.to_pickle(f'{SCR}/my_panel_clean.pkl')
w=P[P.mcap>0].copy(); w['w']=w.mcap/w.groupby('date').mcap.transform('sum')
print('max single weight',w.w.max().round(3), w.loc[w.w.idxmax(),['date','ticker']].tolist()); print((w.groupby('date').mcap.sum().iloc[[0,60,120,184]]/1e12).round(1).to_dict())
print('rows by repair', P.note.fillna('nofy').value_counts().to_dict())
