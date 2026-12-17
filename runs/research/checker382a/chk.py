import pandas as pd, numpy as np
M=['GOLD','SILVER','COPPER','OIL','NATGAS','SPX','NDX','RUT','TNOTE','EURUSD','GBPUSD','AUDUSD','USDJPY','USDCAD']
FX=['EURUSD','GBPUSD','AUDUSD','USDJPY','USDCAD']; EQ=['SPX','NDX','RUT']
cot=pd.read_csv('data_cot/cot_legacy.csv'); cot['d']=pd.to_datetime(cot.report_date_as_yyyy_mm_dd).dt.normalize()
def cost(m,nights):
    if m in EQ: return (0.9+1.9*nights)/1e4
    if m in FX: return (1.5+1.0*nights)/1e4
    return (3+1.9*nights)/1e4
P0=pd.Timestamp('2000-01-01');P1=pd.Timestamp('2012-12-31');T1=pd.Timestamp('2026-12-03')
rows=[]; info={}
for m in M:
    px=pd.read_csv(f'data_daily/{m}.csv',index_col=0)
    idx=pd.to_datetime(px.index,utc=True).tz_localize(None).normalize()
    c=pd.Series(px['close'].values,index=idx); c=c[~c.index.duplicated(keep='last')].sort_index().dropna()
    c=c[c>0]
    sg=-1 if m in('USDJPY','USDCAD') else 1
    lc=np.log(c.values)*sg; dates=c.index
    r20=pd.Series(lc).diff(20).shift(-20).values  # fwd 20-row return
    c_=cot[cot.name==m].drop_duplicates('d').sort_values('d').reset_index(drop=True)
    ns=(c_.noncomm_positions_long_all-c_.noncomm_positions_short_all)/c_.open_interest_all
    v=ns.values; pct=np.full(len(v),np.nan)
    for i in range(155,len(v)): w=v[i-155:i+1]; pct[i]=(w<=v[i]).mean()
    last=-1; ntr=0
    for i in range(len(c_)):
        if np.isnan(pct[i]): continue
        side=-1 if pct[i]>=0.9 else (1 if pct[i]<=0.1 else 0)
        if side==0: continue
        D=c_.d[i]; e=dates.searchsorted(D+pd.Timedelta(days=6))
        if e>=len(dates) or e+20>=len(dates): continue
        if e<=last: continue
        x=e+20; nights=(dates[x]-dates[e]).days
        if nights>35: continue   # skipped: does not set last
        g=side*(lc[x]-lc[e]); last=x
        rows.append(dict(m=m,ed=dates[e],side=side,gross=g,net=g-cost(m,nights),ex=side*(lc[x]-lc[e]-0) ,i=e,nights=nights))
        info.setdefault(m,[]).append(e)
    # baseline per period: mean r20 of rows with entry-date in period
    rr=pd.DataFrame({'d':dates,'r':r20}).dropna(); info[m+'_b']=rr
df=pd.DataFrame(rows)
def per(d): 
    return {'TRAIN':(P0,P1),'TEST':(pd.Timestamp('2013-01-01'),T1),'TA':(pd.Timestamp('2013-01-01'),pd.Timestamp('2019-12-31')),'TB':(pd.Timestamp('2020-01-01'),T1)}[d]
def base(m,a,b):
    rr=info[m+'_b']; s=rr[(rr.d>=a)&(rr.d<=b)].r; return s.mean()
df['ex']=[r.side*(r.gross*r.side - base(r.m,*per('TEST') if False else (pd.Timestamp('2000-01-01'),T1)))*0+0 for r in df.itertuples()]
def stat(d,a,b,pn):
    s=d[(d.ed>=a)&(d.ed<=b)].copy()
    if len(s)==0: return f'{pn} n=0'
    s['ex']=[r.gross-r.side*base(r.m,a,b) for r in s.itertuples()]
    n=len(s); sd=s.net.std(ddof=1)
    return f'n={n:4d} net={s.net.mean()*1e4:7.1f}bp gross={s.gross.mean()*1e4:7.1f} hit={ (s.net>0).mean():.3f} t={s.net.mean()/(sd/np.sqrt(n)):5.2f} excess={s.ex.mean()*1e4:7.1f}'
for pn in['TRAIN','TEST','TA','TB']:
    a,b=per(pn)
    for nm,d in [('ALL',df),('LONG',df[df.side==1]),('SHORT',df[df.side==-1])]:
        print(pn,nm,stat(d,a,b,pn))
a,b=per('TEST'); t=df[(df.ed>=a)&(df.ed<=b)]
g=t.groupby('m').net.agg(['count','mean']); g['mean']*=1e4; print(g.round(1).T.to_string())
q=g[g['count']>=8]; print('markets>=8:',len(q),'positive share',(q['mean']>0).mean())
print(df.groupby('m').ed.agg(['min','count']).T.to_string())
