import pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
R='/home/claude/qlab/'
def ld(n,col='Adj Close'):
    d=pd.read_csv(R+f'data_commod/{n}.csv',parse_dates=['Date']).set_index('Date').sort_index()
    d=d[d.index<'2026-12-22']; s=d[col].astype(float); return s[s>0].dropna()
def ldd(n):
    d=pd.read_csv(R+f'data_daily/{n}.csv',index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    s=d['close'].astype(float); s=s[~s.index.duplicated(keep='last')]; return s[s.index<'2026-12-22']
S,E='2006-05-01','2026-12-21'
PER=[('2006-12','2006-05-01','2012-12-31'),('2013-19','2013-01-01','2019-12-31'),('2020-26','2020-01-01','2026-12-21')]
gld,uso=ld('ETF_GLD'),ld('ETF_USO'); gf,wf=ld('GOLD','Close'),ld('WTI','Close')
def stats(net,pos=None,lab=''):
    net=net.dropna(); y=net.groupby(net.index.year).sum(); 
    t=y.mean()/(y.std(ddof=1)/np.sqrt(len(y))); cs=net.cumsum(); dd=(cs-cs.cummax()).min()
    eq=(1+net).cumprod(); yrs=len(net)/252; cagr=eq.iloc[-1]**(1/yrs)-1; mdd=(eq/eq.cummax()-1).min()
    sh=net.mean()/net.std()*np.sqrt(252)
    return dict(lab=lab,sum_yr=y.mean()*100,t=t,pos_yrs=f'{(y>0).sum()}/{len(y)}',dd_sum=dd*100,cagr=cagr*100,mdd=mdd*100,sharpe=sh,
                inmkt=(pos.reindex(net.index)!=0).mean()*100 if pos is not None else 100)
def run(px,sig,s=S,e=E,cost=0.0005,fin=0.0):
    r=px.pct_change(); pos=sig.shift(1).fillna(0)
    net=pos*r-pos.diff().abs().fillna(0)*cost/2-pos.abs()*fin/252
    return net[s:e],pos[s:e]
def trendA(px,L=50,M=20):
    ema=px.ewm(span=M,adjust=False).mean()
    return ((px>px.shift(L))&(ema>ema.shift(1))).astype(float)
def pr(d): print(pd.DataFrame(d).round(2).to_string(index=False))
print('===A')
w=pd.concat([gld,uso],axis=1,keys=['g','o']).dropna().resample('W-FRI').last().pct_change().dropna()[S:E]
print('all',round(w.g.corr(w.o),3),[ (n,round(w[a:b].g.corr(w[a:b].o),3)) for n,a,b in PER])
print('lag oil->gold',round(w.g.corr(w.o.shift(1)),3),'gold->oil',round(w.o.corr(w.g.shift(1)),3))
print('gold wk after oil fell',round(w.g[w.o.shift(1)<0].mean()*100,3),'rose',round(w.g[w.o.shift(1)>0].mean()*100,3))
rc=w.g.rolling(52).corr(w.o).dropna(); print('roll52 now',round(rc.iloc[-1],2),'min',round(rc.min(),2),rc.idxmin().date(),'max',round(rc.max(),2),rc.idxmax().date(),'median',round(rc.median(),2),'2020+ range',round(rc['2020':].min(),2),round(rc['2020':].max(),2))
usd=1/ldd('EURUSD'); spx=ldd('SPX')
W=pd.concat([gld,uso,usd,spx],axis=1,keys=['g','o','usd','spx']).dropna().resample('W-FRI').last().pct_change().dropna()[S:E]
for n,a,b in [('all',S,E)]+PER:
    x=W[a:b]; print(n,'g-usd',round(x.g.corr(x.usd),2),'o-usd',round(x.o.corr(x.usd),2),'g-spx',round(x.g.corr(x.spx),2),'o-spx',round(x.o.corr(x.spx),2),'g-o',round(x.g.corr(x.o),2))
# partial corr g-o given usd, spx in 2020-26
import numpy.linalg as la
x=W['2020':]; X=np.column_stack([np.ones(len(x)),x.usd,x.spx]); rg=x.g-X@la.lstsq(X,x.g,rcond=None)[0]; ro=x.o-X@la.lstsq(X,x.o,rcond=None)[0]
print('partial g-o | usd,spx 2020-26',round(np.corrcoef(rg,ro)[0,1],3))
print('===B')
df=pd.concat([gf,wf],axis=1,keys=['g','o']).dropna(); lr=np.log(df.g/df.o)
z=(lr-lr.rolling(756).mean().shift(1))/lr.rolling(756).std().shift(1)
print('ratio now',round(df.g.iloc[-1]/df.o.iloc[-1],1),'z',round(z.iloc[-1],2),df.index[-1].date())
idx=gld.index.intersection(uso.index); zz=z.reindex(idx).ffill(); pos=pd.Series(0.0,idx); cur=0;held=0
for i,d in enumerate(idx):
    v=zz.iloc[i]
    if cur!=0:
        held+=1
        if (cur==1 and v<0.5) or (cur==-1 and v>-0.5) or held>=250: cur=0
    if cur==0 and not np.isnan(v):
        if v>2: cur=1;held=0
        elif v<-2: cur=-1;held=0
    pos.iloc[i]=cur
sp=uso.pct_change().reindex(idx)-gld.pct_change().reindex(idx); p=pos.shift(1).fillna(0)
net=(p*sp-p.diff().abs().fillna(0)*0.0005)[S:E]   # two legs
pr([stats(net,p,'ratio')])
print('===C/D')
rows=[]
for nm,px in [('GLD',gld),('USO',uso)]:
    n,p=run(px,trendA(px)); rows.append(stats(n,p,nm+' trendA'))
    bh=px.pct_change()[S:E]; rows.append(stats(bh,None,nm+' B&H'))
    m=np.sign(px/px.shift(252)-1); n,p=run(px,m); rows.append(stats(n,p,nm+' mom12'))
    for pn,a,b in PER:
        n2,p2=run(px,trendA(px),a,b); y=n2.groupby(n2.index.year).sum()
        d=stats(n2,p2,f'{nm} trendA {pn}'); rows.append(d)
        d=stats(px.pct_change()[a:b],None,f'{nm} B&H {pn}'); rows.append(d)
pr(rows)
n,p=run(gld,trendA(gld)); r=gld.pct_change()[S:E]
print('per-day in mkt bp',round(r[p!=0].mean()*1e4,2),'out days bp',round(r[p==0].mean()*1e4,2),'B&H bp',round(r.mean()*1e4,2), 'vol in',round(r[p!=0].std()*1e4,1),'vol out',round(r[p==0].std()*1e4,1))
d=r[p!=0].mean()-r[p==0].mean(); se=np.sqrt(r[p!=0].var()/(p!=0).sum()+r[p==0].var()/(p==0).sum()); print('t in-v-out',round(d/se,2))
for pn,a,b in PER: print(pn,'in bp',round(r[a:b][p[a:b]!=0].mean()*1e4,2),'out bp',round(r[a:b][p[a:b]==0].mean()*1e4,2))
rng=np.random.default_rng(1); pv=p.values; rv=r.values; act=(pv*rv).sum(); sims=np.array([(np.roll(pv,k)*rv).sum() for k in rng.integers(60,len(pv)-60,3000)])
print('circular-shift: actual gross sum',round(act*100,1),'random mean',round(sims.mean()*100,1),'pct beaten',round((sims<act).mean()*100,1))
# block shuffle: shuffle the run-lengths
runs=[];k=0
for i in range(1,len(pv)+1):
    if i==len(pv) or pv[i]!=pv[k]: runs.append(pv[k:i]);k=i
s2=[]
for _ in range(3000):
    o=rng.permutation(len(runs)); pp=np.concatenate([runs[j] for j in o]); s2.append((pp*rv).sum())
s2=np.array(s2); print('run-shuffle: random mean',round(s2.mean()*100,1),'pct beaten',round((s2<act).mean()*100,1),'n trades',int((np.diff(pv)>0).sum()))
print('sensitivity GLD sum%/yr | t | sharpe')
for L in [20,50,100,200]:
    o=[]
    for M in [10,20,50]:
        n,p_=run(gld,trendA(gld,L,M)); s_=stats(n,p_); o.append(f"{s_['sum_yr']:.1f}|{s_['t']:.2f}|{s_['sharpe']:.2f}|{s_['inmkt']:.0f}%")
    print('L',L,'  EMA10/20/50: ',o)
print('OOS')
rows=[]
n,p_=run(gf,trendA(gf),'2000-08-01','2006-04-30'); rows.append(stats(n,p_,'GOLD fut 2000-08..2006-04 trendA')); rows.append(stats(gf.pct_change()['2000-08-01':'2006-04-30'],None,'GOLD fut B&H same'))
for nm,col in [('ETF_SLV','Adj Close'),('SILVER','Close'),('ETF_PPLT','Adj Close'),('PLATINUM','Close')]:
    px=ld(nm,col); s0=max(pd.Timestamp(S),px.index[60]); n,p_=run(px,trendA(px),s0); rows.append(stats(n,p_,f'{nm} trendA from {s0.date()}')); rows.append(stats(px.pct_change()[s0:E],None,nm+' B&H'))
    q=px.pct_change()[s0:E]; print(nm,'in bp',round(q[p_!=0].mean()*1e4,2),'out bp',round(q[p_==0].mean()*1e4,2))
n,p_=run(gld,trendA(gld),fin=0.07); rows.append(stats(n,p_,'GLD trendA +7% fin'))
for pn,a,b in PER: n,p_=run(gld,trendA(gld),a,b,fin=0.07); rows.append(stats(n,p_,'GLD trendA +7% fin '+pn))
rows.append(stats(gld.pct_change()[S:E]-0.07/252,None,'GLD B&H +7% fin'))
pr(rows)
print('===E')
c=pd.read_csv(R+'data_cot/cot_legacy.csv',dtype={'cftc_contract_market_code':str}); c['d']=pd.to_datetime(c.report_date_as_yyyy_mm_dd)
def cot(code):
    x=c[c.cftc_contract_market_code==code].sort_values('d').drop_duplicates('d').set_index('d')
    s=(x.noncomm_positions_long_all-x.noncomm_positions_short_all)/x.open_interest_all
    s=s.resample('W-FRI').last().dropna(); return s
def posrule(px,code,thr=0.8,hold=4,usepos=True,entry='fri',s=S,e=E,incl=True):
    wk=px.resample('W-FRI').last().dropna(); n=cot(code).reindex(wk.index)
    rk=n.rolling(104).apply(lambda a:(a<=a[-1]).mean() if incl else (a[:-1]<a[-1]).mean(),raw=True)
    cond=(wk>wk.rolling(26).mean())
    if usepos: cond=cond&(rk>thr)&(n.diff()<0)
    tr=[];nxt=None
    dates=wk.index
    for i,d in enumerate(dates):
        if d<pd.Timestamp(s) or d>pd.Timestamp(e) or i+hold>=len(dates) or not cond.iloc[i]: continue
        if nxt is not None and i<nxt: continue
        if entry=='fri': pin,pout=wk.iloc[i],wk.iloc[i+hold]
        else:
            a=px[px.index>d]; b=px[px.index>dates[i+hold]]
            if len(a)==0 or len(b)==0: continue
            pin,pout=a.iloc[0],b.iloc[0]
        tr.append((d,pout/pin-1-0.0005)); nxt=i+hold
    t=pd.Series(dict(tr)); unc=(wk.shift(-hold)/wk-1)[s:e].dropna()
    return t,unc
def summ(t,unc,lab):
    d=t-unc.mean(); tt=d.mean()/(t.std(ddof=1)/np.sqrt(len(t))) if len(t)>2 else np.nan
    return dict(lab=lab,n=len(t),avg=t.mean()*100,win=(t>0).mean()*100,unc=unc.mean()*100,t_v_unc=tt,t_v_0=t.mean()/(t.std(ddof=1)/np.sqrt(len(t))) if len(t)>2 else np.nan)
rows=[]
t,u=posrule(uso,'067651'); rows.append(summ(t,u,'USO base'))
t,u=posrule(gld,'088691'); rows.append(summ(t,u,'GLD base')); base=t
t2,u=posrule(gld,'088691',incl=False); rows.append(summ(t2,u,'GLD rank excl current'))
rows.append(summ(base[:'2012'],u[:'2012'],'GLD 2006-12')); rows.append(summ(base['2013':],u['2013':],'GLD 2013-26'))
t3,u=posrule(gld,'088691',entry='mon'); rows.append(summ(t3,u,'GLD Monday entry'))
t4,u=posrule(gld,'088691',usepos=False); rows.append(summ(t4,u,'GLD price>26wk only, non-overlap')); 
rows.append(summ(t4[:'2012'],u[:'2012'],' ..2006-12')); rows.append(summ(t4['2013':],u['2013':],' ..2013-26'))
wk=gld.resample('W-FRI').last().dropna(); f4=(wk.shift(-4)/wk-1); ab=(wk>wk.rolling(26).mean())
print('all weeks above 26wk avg: mean fwd 4w',round(f4[ab][S:E].mean()*100,2),'n',int(ab[S:E].sum()),' below:',round(f4[~ab][S:E].mean()*100,2))
for thr in [0.7,0.8,0.9]:
    for h in [2,4,8]:
        t5,u5=posrule(gld,'088691',thr=thr,hold=h); t6,u6=posrule(gld,'088691',usepos=False,hold=h)
        d=summ(t5,u5,f'GLD thr{thr} hold{h}'); d['trend_only_avg']=t6.mean()*100; rows.append(d)
pr(rows)
print('trades by year'); y=base.groupby(base.index.year).agg(['count','mean','sum']); y[['mean','sum']]*=100; print(y.round(2).T.to_string())
print(base.round(4).to_string())
# permutation: random entry among weeks above 26wk avg
elig=f4[ab][S:E].dropna(); rng=np.random.default_rng(2); sims=[]
for _ in range(5000):
    pick=np.sort(rng.choice(len(elig),len(base),replace=False)); sims.append(elig.iloc[pick].mean())
print('random 42 above-26wk weeks: mean',round(np.mean(sims)*100,2),'pct below actual',round((np.array(sims)<base.mean()+0.0005).mean()*100,1))
print('===F')
y10=pd.read_csv(R+'data_macro/DGS10.csv',parse_dates=['observation_date']).set_index('observation_date').DGS10; y10=pd.to_numeric(y10,errors='coerce').dropna().reindex(gld.index).ffill()
n,p_=run(gld,(y10<y10.shift(20)).astype(float),cost=0); n2,p2=run(gld,(y10>=y10.shift(20)).astype(float),cost=0)
pr([stats(n,p_,'yield falling'),stats(n2,p2,'yield rising')])
