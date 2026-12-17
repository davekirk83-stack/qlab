import pandas as pd, numpy as np
R='/home/claude/qlab/'
s=pd.read_csv(R+'data_macro/stablecoin_supply_llama.csv',parse_dates=['date']).set_index('date')['usd_supply']
print('dupes',s.index.duplicated().sum(),'gaps',(s.index.to_series().diff().dt.days>1).sum(),'nonmono dates',not s.index.is_monotonic_increasing)
cal=pd.date_range(s.index.min(),s.index.max(),freq='D'); S=s.reindex(cal).ffill()
print('ffilled days',S.isna().sum(), 'missing days filled',len(cal)-len(s))
def px(n):
    d=pd.read_csv(R+f'data_daily/{n}.csv',index_col=0); d.index=pd.to_datetime(d.index).tz_localize(None).normalize(); return d['close']
def zs(x):  # x series daily
    m=x.rolling(365).mean().shift(1); sd=x.rolling(365).std().shift(1); return (x-m)/sd
g=S/S.shift(28)-1; zS=zs(g)
def run(P,z,label,thr=1.0):
    P=P.dropna(); zl=z.shift(1).reindex(P.index)   # z_{d-1}
    on=(zl>=thr).fillna(False).values; c=P.values; idx=P.index
    ret=np.r_[np.nan,np.diff(np.log(c))]
    trades=[];i=0;n=len(c)
    while i<n:
        if on[i]:
            j=i+1
            while j<n and on[j]: j+=1
            opn=j>=n; j=min(j,n-1)
            if j>i: trades.append((idx[i],idx[j],c[j]/c[i]-1-0.002,j-i,opn))
            i=j+1 if not opn else n
        else: i+=1
    T=pd.DataFrame(trades,columns=['ent','ext','r','days','open'])
    pers={'TRAIN':('2019-01-01','2022-12-31'),'TEST':('2023-01-01','2026-11-06'),'TEST_A':('2023-01-01','2024-12-31'),'TEST_B':('2025-01-01','2026-11-06')}
    print('==',label)
    for k,(a,b) in pers.items():
        t=T[(T.ent>=a)&(T.ent<=b)] if len(T) else T
        m=(idx>=a)&(idx<=b)
        # days in trade: bars after entry through exit (held)
        held=np.zeros(n,bool)
        for _,r in t.iterrows():
            e=idx.get_loc(r.ent);x=idx.get_loc(r.ext);held[e+1:x+1]=True
        rr=pd.Series(ret,idx)
        ex_asstated=np.nanmean(ret[m&on])-np.nanmean(ret[m]) if (m&on).any() else np.nan
        ex_held=np.nanmean(ret[m&held])-np.nanmean(ret[m]) if (m&held).any() else np.nan
        if len(t)==0: print(k,'no trades; ON days',(m&on).sum());continue
        print(f"{k}: n={len(t)} mean={t.r.mean()*1e4:.0f}bp sum={t.r.sum()*100:.1f}% hit={ (t.r>0).mean():.2f} avgdays={t.days.mean():.1f} inTrade={held[m].mean():.3f} ONshare={on[m].mean():.3f} exc/day(ON-state bars)={ex_asstated*1e4:.1f}bp exc/day(held bars)={ex_held*1e4:.1f}bp openlast={t.open.any()}")
    t=T[(T.ent>='2023-01-01')&(T.ent<='2026-11-06')]
    if len(t):
        b=t.r.idxmax(); rest=t.drop(b)
        print('largest TEST trade',t.loc[b].ent.date(),t.loc[b].ext.date(),f"{t.loc[b].r*100:.1f}%",'| without: n',len(rest),f"mean={rest.r.mean()*1e4:.0f}bp sum={rest.r.sum()*100:.1f}% hit={(rest.r>0).mean():.2f}")
    return T
B=px('BTC');E=px('ETH')
tb=B[(B.index>='2023-01-01')&(B.index<='2026-11-06')]
print('BTC B&H TEST (close 2022-12-31 -> end, and first close in TEST->end):',B.iloc[-1]/B[:'2022-12-31'].iloc[-1]-1, tb.iloc[-1]/tb.iloc[0]-1, 'last bar',B.index[-1].date())
print('latest z in file',zS.dropna().index[-1].date(),zS.dropna().iloc[-1],'state(on today)',zS.iloc[-1]>=1,'| z at last BTC bar-1',zS.get(B.index[-1]-pd.Timedelta(days=1)))
print('z first valid',zS.first_valid_index().date(),'ON days total',(zS>=1).sum())
TB=run(B,zS,'BTC stablecoin'); print(TB[TB.ent>='2023-01-01'].to_string())
run(E,zS,'ETH stablecoin')
lr=np.log(B); r28=lr-lr.shift(28); zc=zs(r28)
run(B,zc,'BTC control own-momentum')
# variants: no extra lag (state d uses z_d)
run(B,zS.shift(-1),'BTC stable, lag0 sensitivity')
# overlap of ON days between signal and control
