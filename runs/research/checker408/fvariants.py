"""Search definitional variants of the 9 Piotroski tests to see which reproduces the published scores."""
import pandas as pd, numpy as np, itertools
R='/home/claude/qlab'
st=pd.read_csv(f'{R}/data_fund/yf/statements.csv.gz')
j=pd.read_csv(f'{R}/runs/research/checker408/joined.csv').set_index('ticker')
P=st.pivot_table(index=['ticker','end'],columns='item',values='val',aggfunc='first')
def v(t,e,*names):
    for n in names:
        try:
            x=P.at[(t,e),n]
            if pd.notna(x): return x
        except KeyError: pass
    return np.nan
rows={}
for t in j.index:
    if pd.isna(j.at[t,'fscore_t']) or pd.isna(j.at[t,'acct_year']): continue
    ends=sorted(P.loc[t].index); e0=j.at[t,'acct_year']
    if e0 not in ends: continue
    k=ends.index(e0)
    if k<1: continue
    e1=ends[k-1]; e2=ends[k-2] if k>=2 else None
    d={}
    for tag,e in (('0',e0),('1',e1),('2',e2)):
        if e is None: continue
        d['ni'+tag]=v(t,e,'Net Income','Net Income Common Stockholders'); d['cfo'+tag]=v(t,e,'Operating Cash Flow','Cash Flow From Continuing Operating Activities')
        d['ta'+tag]=v(t,e,'Total Assets'); d['ltd'+tag]=v(t,e,'Long Term Debt'); d['ltdl'+tag]=v(t,e,'Long Term Debt And Capital Lease Obligation')
        d['ca'+tag]=v(t,e,'Current Assets'); d['cl'+tag]=v(t,e,'Current Liabilities')
        d['osn'+tag]=v(t,e,'Ordinary Shares Number'); d['si'+tag]=v(t,e,'Share Issued'); d['das'+tag]=v(t,e,'Diluted Average Shares'); d['bas'+tag]=v(t,e,'Basic Average Shares')
        d['iss'+tag]=v(t,e,'Issuance Of Capital Stock','Common Stock Issuance')
        d['tr'+tag]=v(t,e,'Total Revenue'); d['orv'+tag]=v(t,e,'Operating Revenue'); d['gp'+tag]=v(t,e,'Gross Profit'); d['cor'+tag]=v(t,e,'Cost Of Revenue')
    rows[t]=d
D=pd.DataFrame(rows).T.astype(float)
D['target']=j.fscore_t; D['known_t']=j.f_known_t
nz=lambda s: s.fillna(0)
base=(D.ni0>0).astype(int)+(D.cfo0>0)+(D.cfo0>D.ni0)
opts={
 'roa':{'end':(D.ni0/D.ta0>D.ni1/D.ta1),'beg':(D.ni0/D.ta1>D.ni1/D.ta2),'avg':(D.ni0/((D.ta0+D.ta1)/2)>D.ni1/((D.ta1+D.ta2)/2))},
 'lev':{'ltd_end':(nz(D.ltd0)/D.ta0<nz(D.ltd1)/D.ta1),'ltd_end_le':(nz(D.ltd0)/D.ta0<=nz(D.ltd1)/D.ta1),'ltdl_end':(nz(D.ltdl0)/D.ta0<nz(D.ltdl1)/D.ta1),'ltd_nan':(D.ltd0/D.ta0<D.ltd1/D.ta1),'ltd_avg':(nz(D.ltd0)/((D.ta0+D.ta1)/2)<nz(D.ltd1)/((D.ta1+D.ta2)/2))},
 'liq':{'cr':(D.ca0/D.cl0>D.ca1/D.cl1)},
 'eq':{'osn':(D.osn0<=D.osn1),'osn_tol':(D.osn0<=D.osn1*1.001),'osn_tol1':(D.osn0<=D.osn1*1.01),'si':(D.si0<=D.si1),'das':(D.das0<=D.das1),'bas':(D.bas0<=D.bas1),'iss':(nz(D.iss0)<=0)},
 'gm':{'tr':(D.gp0/D.tr0>D.gp1/D.tr1),'fb':(D.gp0/D.tr0.fillna(D.orv0)>D.gp1/D.tr1.fillna(D.orv1)),'gpcor':(D.gp0/(D.gp0+D.cor0)>D.gp1/(D.gp1+D.cor1))},
 'turn':{'tr_end':(D.tr0/D.ta0>D.tr1/D.ta1),'fb_end':(D.tr0.fillna(D.orv0)/D.ta0>D.tr1.fillna(D.orv1)/D.ta1),'fb_beg':(D.tr0.fillna(D.orv0)/D.ta1>D.tr1.fillna(D.orv1)/D.ta2),'fb_avg':(D.tr0.fillna(D.orv0)/((D.ta0+D.ta1)/2)>D.tr1.fillna(D.orv1)/((D.ta1+D.ta2)/2))},
}
sub=D[(D.known_t==9)]
res=[]
keys=list(opts)
for combo in itertools.product(*[opts[k].items() for k in keys]):
    sc=base.copy()
    for name,ser in combo: sc=sc+ser.astype(int)
    m=(sc[sub.index]==sub.target)
    res.append((m.mean(),tuple(n for n,_ in combo)))
res.sort(reverse=True)
print('n 9-known',len(sub))
for r in res[:8]: print(round(r[0],4),r[1])
best=res[0][1]
sc=base.copy()
for k,n in zip(keys,best): sc=sc+opts[k][n].astype(int)
mm=sub.index[sc[sub.index]!=sub.target]
print('remaining mismatches under best variant:',[(t,int(sc[t]),int(D.target[t])) for t in mm])
# textbook (my) definition share by test: which tests drive difference
for k in keys:
    for n,ser in opts[k].items():
        print(k,n,'true share',round(ser[sub.index].mean(),3))
