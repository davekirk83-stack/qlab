import pandas as pd, numpy as np, glob, os, sys
os.chdir('/home/claude/qlab')
fs=[f for f in glob.glob('data_stocks/*.csv.gz') if not os.path.basename(f).endswith('.L.csv.gz')]
px={}
for f in fs:
    t=os.path.basename(f)[:-7]
    d=pd.read_csv(f,index_col=0,parse_dates=True)
    c=d['Close'].dropna(); c=c[c>0]
    px[t]=c[~c.index.duplicated()]
P=pd.DataFrame(px).sort_index()
cnt=P.notna().sum(axis=1)
# US trading days: days with >=50% of the typical names present (and weekday)
days=P.index[(cnt>=0.5*cnt.rolling(60,min_periods=1).median())&(P.index.dayofweek<5)]
print('US days',len(days),days[0],days[-1], 'tickers',P.shape[1])
P=P.loc[days]
mem=pd.read_csv('data_stocks_sp500_membership.csv',parse_dates=['start_date','end_date'])
def lastday(d): return days[days<=pd.Timestamp(d)][-1]
def members(F):
    m=mem[(mem.start_date<=F)&(mem.end_date.isna()|(mem.end_date>F))]
    return set(m.ticker)
R=P.pct_change(fill_method=None)
def window(Y,k=0):
    s=pd.Timestamp(f'{Y}-12-15')+pd.Timedelta(days=k); e=pd.Timestamp(f'{Y+1}-01-15')+pd.Timedelta(days=k)
    return lastday(s),lastday(e)
def formation(Y):
    base=lastday(f'{Y-1}-12-31'); F=lastday(f'{Y}-11-30')
    return base,F
def universe(Y,need):
    base,F=formation(Y)
    mm=[t for t in members(F) if t in P.columns]
    ok=[t for t in mm if all(pd.notna(P.at[d,t]) for d in [base,F]+need) and P.at[F,t]>=5]
    return ok
def ret(t,a,b): return P.loc[b,t]/P.loc[a,t]-1
def decile(Y,k=0,sort='ytd'):
    base,F=formation(Y); a,b=window(Y,k)
    u=universe(Y,[a,b])
    u=pd.Index(u)
    if sort=='ytd': s=P.loc[F,u]/P.loc[base,u]-1
    else:
        r=R.loc[:F].iloc[-250:][u]; s=r.std()
    n=max(10,int(round(0.1*len(u))))
    s=s.sort_values()
    lo=list(s.index[:n]); hi=list(s.index[-n:])
    w=P.loc[b,u]/P.loc[a,u]-1
    return dict(u=u,n=n,lo=lo,hi=hi,w=w,F=F,a=a,b=b)
def tstat(x):
    x=np.array(x); return x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
rows=[]
for Y in range(2006,2026):
    d=decile(Y); w=d['w']; uni=w.mean()
    rows.append(dict(Y=Y,N=len(d['u']),n=d['n'],L=w[d['lo']].mean(),W=w[d['hi']].mean(),U=uni))
df=pd.DataFrame(rows).set_index('Y')
df['Lnet']=df.L-0.004; df['abn']=df.L-df.U; df['abnW']=df.W-df.U; df['spr']=df.L-df.W
pd.set_option('display.width',200); print(df.round(4))
def summ(df,name):
    print(f"{name}: n={len(df)} Lnet={df.Lnet.mean():.4f} abn={df.abn.mean():.4f} abnNet={(df.abn-0.004).mean():.4f} W-U={df.abnW.mean():.4f} hit(abn>0)={(df.abn>0).mean():.2f} hit(Lnet>0)={(df.Lnet>0).mean():.2f} worstL={df.L.min():.4f}({df.L.idxmin()}) worstAbn={df.abn.min():.4f} t={tstat(df.abn):.2f} L-W={df.spr.mean():.4f} tSpr={tstat(df.spr):.2f}")
summ(df.loc[2006:2015],'TRAIN'); summ(df.loc[2016:2025],'TEST'); summ(df.loc[2016:2020],'T1'); summ(df.loc[2021:2025],'T2'); summ(df,'ALL')
# placebo
ks=list(range(30,331,15)); pl={}
for k in ks:
    ab=[]
    for Y in range(2016,2026):
        a,b=window(Y,k)
        if b>days[-1] or pd.Timestamp(f'{Y}-12-15')+pd.Timedelta(days=k)>days[-1]: ab.append(np.nan);continue
        d=decile(Y,k); ab.append(d['w'][d['lo']].mean()-d['w'].mean())
    pl[k]=np.nanmean(ab); 
print('placebo mean abn',{k:round(v,4) for k,v in pl.items()})
real=df.loc[2016:2025].abn.mean()
print('real',real,'share placebo beaten by real',np.mean([real>v for v in pl.values()]), 'n',len(pl))
# (1) survivorship
base_rows=[]
for Y in range(2016,2026):
    base,F=formation(Y); mm=members(F); nof=[t for t in mm if t not in P.columns and not os.path.exists(f'data_stocks/{t}.csv.gz')]
    rem=0
    for t in nof:
        e=mem[(mem.ticker==t)&(mem.start_date<=F)&(mem.end_date.isna()|(mem.end_date>F))].end_date.iloc[0]
        if pd.notna(e) and e<=F+pd.Timedelta(days=61): rem+=1
    # also members with file but fail filters
    withfile=[t for t in mm if t in P.columns]
    base_rows.append((Y,len(mm),len(nof),rem,len(withfile),len(universe(Y,list(window(Y)))),sorted(nof)[:8]))
for r in base_rows: print('surv',r)
# (2) beta adjusted
res=[]
for Y in range(2006,2026):
    d=decile(Y); u=d['u']; F=d['F']
    r=R.loc[:F].iloc[-250:][u]; m=r.mean(axis=1)
    beta={}
    for t in u:
        x=pd.concat([r[t],m],axis=1).dropna()
        beta[t]=np.nan if len(x)<120 else np.cov(x.iloc[:,0],x.iloc[:,1])[0,1]/x.iloc[:,1].var()
    beta=pd.Series(beta); w=d['w']; U=w.mean()
    med=w.median()
    ba=(w-beta*U)[d['lo']].mean()
    res.append(dict(Y=Y,bL=beta[d['lo']].mean(),bW=beta[d['hi']].mean(),L=w[d['lo']].mean(),U=U,abn=w[d['lo']].mean()-U,med=w[d['lo']].mean()-med,beta_adj=ba,absn_med=0))
rb=pd.DataFrame(res).set_index('Y'); print(rb.round(4))
for nm,s in [('TRAIN',rb.loc[2006:2015]),('TEST',rb.loc[2016:2025])]:
    print(nm,'beta L',s.bL.mean().round(3),'abn',s.abn.mean().round(4),'minus median',s.med.mean().round(4),'beta-adj',s.beta_adj.mean().round(4),'t',round(tstat(s.beta_adj),2),'hit',(s.beta_adj>0).mean())
# (3) vol deciles
rv=[]
for Y in range(2006,2026):
    d=decile(Y,sort='vol'); w=d['w']; rv.append(dict(Y=Y,V=w[d['lo']].mean() if False else w[d['hi']].mean(),U=w.mean()))
rv=pd.DataFrame(rv).set_index('Y'); rv['abn']=rv.V-rv.U
for nm,s in [('TRAIN',rv.loc[2006:2015]),('TEST',rv.loc[2016:2025])]:
    print('VOL',nm,'topvol ret',s.V.mean().round(4),'abn',s.abn.mean().round(4),'t',round(tstat(s.abn),2),'hit',(s.abn>0).mean())
print(rv.round(4))
