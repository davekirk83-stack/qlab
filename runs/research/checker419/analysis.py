import pandas as pd, numpy as np
SCR='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
P=pd.read_pickle(f'{SCR}/my_panel_clean.pkl'); P=P[P.date<='2026-10-31'].copy()
U=pd.read_csv('/home/claude/qlab/runs/research/value_history_panel.csv.gz',parse_dates=['date','avail','fy_end'])
EXC=['Financial Services','Utilities','Real Estate']
def stats(d, lab):
    d=d.dropna(); m=d.mean()*12*100; t=d.mean()/d.std(ddof=1)*np.sqrt(len(d))
    h1=d[:'2017-12-31'].mean()*1200; h2=d['2018-01-01':].mean()*1200; l5=d.iloc[-60:].mean()*1200
    yrs=d.groupby(d.index.year).sum(); w12=d.rolling(12).sum().min()*100
    return f'{lab:58s} {m:+5.1f}%/yr t {t:+4.1f} | 2011-17 {h1:+5.1f} | 2018-26 {h2:+5.1f} | last5y {l5:+5.1f} | yrs ahead {(yrs>0).sum()}/{len(yrs)} | worst12m {w12:+5.1f} | n {len(d)}'
def run(D, score, elig, q=0.2, vw=False, annual=False, top=True, univ=None, fixed=None):
    D=D.copy(); D['s']=D[score].where(elig)
    univ = D if univ is None else D[univ]
    def w(g): return np.average(g.ret1, weights=g.mcap) if vw else g.ret1.mean()
    ur=univ.groupby('date').apply(w)
    if fixed is not None: D['pick']=fixed
    else:
        r=D.groupby('date').s.rank(pct=True, ascending=False)
        D['pick']=(r<=q) if top else (r>1-q)
    if annual:
        J=D[D.date.dt.month==6][['date','ticker','pick']].rename(columns={'date':'fd','pick':'p6'})
        D['fd']=pd.to_datetime([f'{y if m>=6 else y-1}-06-30' for y,m in zip(D.date.dt.year,D.date.dt.month)])
        D=D.merge(J,on=['fd','ticker'],how='left'); D['pick']=D.p6.fillna(False).astype(bool)
    L=D[D.pick]
    lr=L.groupby('date').apply(w); n=L.groupby('date').size().mean()
    return (lr-ur), n, lr, ur
def prep(P, ebit='ebit'):
    P=P.copy(); P['ok']=P.mcap.notna()&(P.mcap>3e8)&P.ret1.notna()
    P=P[P.ok].copy()
    e=P[ebit]; P['evx']=P.ev
    P['ey']=np.where(P.evx>0, e/P.evx, np.where(e>0, 1e9, np.nan)); P.loc[e.isna(),'ey']=np.nan
    cap=(P.ca-P.cash-P.cl).clip(lower=0)+P.ppe
    P['roc']=np.where(cap>0, e/cap, np.nan)
    P['nonfin']=~P.sector.isin(EXC)&P.sector.notna()
    el=P.nonfin&P.ey.notna()&P.roc.notna()&P.debt_any
    P['mf']=np.nan
    P.loc[el,'mf']=-(P[el].groupby('date').ey.rank(ascending=False)+P[el].groupby('date').roc.rank(ascending=False))
    P['acq']=np.where(P.nonfin&(e>0)&P.ey.notna(), P.ey, np.nan)
    return P
out=[]
def rep(x): print(x); out.append(x)
# ---- A. his own panel: does his headline come out of his own fields?
u=U.copy(); u['mf']=-u.mf_pct
d,n,lr,ur=run(u,'mf',u.mf_pct.notna()); rep(stats(d,f'HIS PANEL magic fifth (n~{n:.0f})'))
d,n,_,_=run(u,'mf',u.mf_pct.notna(),q=0.1); rep(stats(d,f'HIS PANEL magic tenth (n~{n:.0f})'))
d,n,_,_=run(u,'f',u.f.notna(),fixed=(u.f>=7)); rep(stats(d,f'HIS PANEL F 7-9 (n~{n:.0f})'))
rep(f'his universe {ur.mean()*1200:.1f}%/yr arithmetic, names {u.groupby("date").size().mean():.0f}')
# ---- B. mine
Q=prep(P)
rep(f'MY universe names/month {Q.groupby("date").size().mean():.0f} (min {Q.groupby("date").size().min()}, max {Q.groupby("date").size().max()}); magic-eligible {Q.mf.notna().groupby(Q.date).sum().mean():.0f}; share-months {len(Q)}')
d,n,lr,ur=run(Q,'mf',Q.mf.notna()); rep(stats(d,f'MINE magic fifth, OperatingIncomeLoss only (n~{n:.0f})')); rep(f'my universe {ur.mean()*1200:.1f}%/yr arithmetic')
base=d
d,n,_,_=run(Q,'mf',Q.mf.notna(),top=False); rep(stats(base-d.reindex(base.index)+0*base,'   best fifth minus worst fifth'))
d,n,_,_=run(Q,'mf',Q.mf.notna(),q=0.1); rep(stats(d,f'MINE magic tenth (n~{n:.0f})'))
d,n,_,_=run(Q,'mf',Q.mf.notna(),fixed=Q.groupby('date').mf.rank(ascending=False)<=30); rep(stats(d,f'MINE magic top 30 names'))
d,n,_,_=run(Q,'mf',Q.mf.notna(),fixed=Q.groupby('date').mf.rank(ascending=False)<=20); rep(stats(d,f'MINE magic top 20 names'))
d,n,_,_=run(Q,'acq',Q.acq.notna()); rep(stats(d,f'MINE acquirer cheapest fifth (n~{n:.0f})'))
d,n,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f>=7)); rep(stats(d,f'MINE F-score 7-9 (n~{n:.0f})'))
d2,n2,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f<=3)); rep(stats(d-d2,f'   F 7-9 minus F 0-3 (low n~{n2:.0f})'))
d,n,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f>=7)&Q.have_prior); rep(stats(d,f'MINE F-score 7-9, two filed years present (n~{n:.0f})'))
d,n,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f>=8)); rep(stats(d,f'MINE F-score 8-9 (n~{n:.0f})'))
# his EBIT fallback: pre-tax + interest where no operating income tag
P2=P.copy(); P2['ebit2']=P2.ebit.fillna(P2.pretax+P2.intexp.fillna(0)); Q2=prep(P2,'ebit2')
d,n,_,_=run(Q2,'mf',Q2.mf.notna()); rep(stats(d,f'MINE magic fifth, + pretax+interest fallback (n~{n:.0f}, elig {Q2.mf.notna().groupby(Q2.date).sum().mean():.0f})'))
d,n,_,_=run(Q2,'mf',Q2.mf.notna(),q=0.1); rep(stats(d,f'MINE magic tenth, fallback (n~{n:.0f})'))
# ---- C. sensitivities (on OperatingIncomeLoss-only build)
rep('--- sensitivities')
d,n,_,_=run(Q,'mf',Q.mf.notna(),annual=True); rep(stats(d,f'magic fifth, June formation held 12m (n~{n:.0f})'))
d,n,_,_=run(Q,'mf',Q.mf.notna(),q=0.1,annual=True); rep(stats(d,f'magic tenth, June formation held 12m (n~{n:.0f})'))
d,n,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f>=7),annual=True); rep(stats(d,f'F 7-9, June formation held 12m (n~{n:.0f})'))
d,n,lr,ur=run(Q,'mf',Q.mf.notna(),vw=True); rep(stats(d,f'magic fifth, value-weighted v value-weighted universe')); rep(f'   VW universe {ur.mean()*1200:.1f}%/yr; VW list {lr.mean()*1200:.1f}')
d,n,_,_=run(Q,'mf',Q.mf.notna(),q=0.1,vw=True); rep(stats(d,f'magic tenth, value-weighted v VW universe'))
d,n,_,_=run(Q,'f',Q.f.notna(),fixed=(Q.f>=7),vw=True); rep(stats(d,f'F 7-9, value-weighted v VW universe'))
big=Q.groupby('date').mcap.rank(ascending=False)<=30; Qs=Q[~big]
d,n,_,_=run(Qs,'mf',Qs.mf.notna()); rep(stats(d,f'magic fifth, ex 30 largest (both sides) (n~{n:.0f})'))
d,n,_,_=run(Qs,'mf',Qs.mf.notna(),q=0.1); rep(stats(d,f'magic tenth, ex 30 largest (n~{n:.0f})'))
d,n,_,_=run(Qs,'f',Qs.f.notna(),fixed=(Qs.f>=7)); rep(stats(d,f'F 7-9, ex 30 largest (n~{n:.0f})'))
P3=P.copy(); P3['ebit3']=P3.ttm.fillna(P3.ebit).where(P3.ebit.notna()); Q3=prep(P3,'ebit3')
rep(f'   trailing-12m operating income available (from 10-Qs) on {P3.ttm.notna().mean()*100:.0f}% of share-months')
d,n,_,_=run(Q3,'mf',Q3.mf.notna()); rep(stats(d,f'magic fifth, trailing-4-quarter EBIT (n~{n:.0f})'))
d,n,_,_=run(Q3,'mf',Q3.mf.notna(),q=0.1); rep(stats(d,f'magic tenth, trailing-4-quarter EBIT (n~{n:.0f})'))
# sector-neutral check: list v same-sector universe
Qn=Q[Q.nonfin]; d,n,_,_=run(Qn,'mf',Qn.mf.notna()); rep(stats(d,'magic fifth v non-financial universe only'))
Qe=Q[Q.mf.notna()]; d,n,_,_=run(Qe,'mf',Qe.mf.notna()); rep(stats(d,'magic fifth v magic-eligible names only'))
d,n,_,_=run(Qe,'mf',Qe.mf.notna(),q=0.1); rep(stats(d,'magic tenth v magic-eligible names only'))
# sector mix of the fifth
d_,n_,_,_=run(Q,'mf',Q.mf.notna()); r=Q.groupby('date').mf.rank(pct=True,ascending=False)
rep('sector share of magic fifth: '+str((Q[r<=0.2].sector.value_counts(normalize=True)*100).round(0).to_dict()))
rep('sector share of eligible:    '+str((Q[Q.mf.notna()].sector.value_counts(normalize=True)*100).round(0).to_dict()))
# turnover: avg months held
pk=Q[r<=0.2][['date','ticker']]; pk=pk.sort_values(['ticker','date']); new=(pk.groupby('ticker').date.diff().dt.days.fillna(999)>35).sum(); rep(f'magic fifth average holding spell {len(pk)/new:.1f} months')
open('/home/claude/qlab/runs/research/checker419/results.txt','w').write('\n'.join(out)+'\n')
