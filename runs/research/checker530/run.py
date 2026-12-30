import pandas as pd, numpy as np
df=pd.read_csv('/home/claude/qlab/data_alpaca/QQQ_1m.csv.gz',parse_dates=['ts'])
df['ts']=df.ts.dt.tz_convert('America/New_York')
df=df.set_index('ts')
df=df[(df.index.time>=pd.Timestamp('09:30').time())&(df.index.time<pd.Timestamp('16:00').time())]
df=df[df.index.dayofweek<5]
b=df.resample('5min',closed='left',label='left').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
b['d']=b.index.date; b['k']=((b.index.hour*60+b.index.minute-570)//5)  # bar index 0..77
days=sorted(b.d.unique())
D={}
for d,g in b.groupby('d'):
    D[d]=(g.k.values,g.open.values,g.high.values,g.low.values,g.close.values)
# drop tiny days
days=[d for d in days if len(D[d][0])>=30]
nd=len(days)
C=np.full((nd,78),np.nan)
for i,d in enumerate(days):
    k,o,h,l,c=D[d]; C[i,k]=c/o[0]-1
absr=np.abs(C)
vix=pd.read_csv('/home/claude/qlab/data_macro/VIXCLS.csv'); vix['VIXCLS']=pd.to_numeric(vix.VIXCLS,errors='coerce'); vix=vix.dropna()
vix['observation_date']=pd.to_datetime(vix.observation_date); vix=vix.set_index('observation_date').VIXCLS
vd=vix.index.values
ratio=vix/vix.rolling(14).mean()
def getratio(d):
    i=np.searchsorted(vd,np.datetime64(d),side='left')-1
    return ratio.iloc[i] if i>=14 else np.nan
HS=0.87/1e4/2
def run(mode):
    eq=1.0; rows=[]; trades=[]
    for i in range(14,nd):
        d=days[i]; k,o,h,l,c=D[d]
        prev=D[days[i-1]][4][-1]; prev2=D[days[i-2]][4][-1]
        r=getratio(d)
        F=1.0
        if mode!='base':
            F=np.clip(r,0.75,1.33) if r==r else 1.0
            if mode=='ctrl': F=1/F
        if abs(prev/prev2-1)>0.03:
            rows.append((d,0.0,r)); continue
        sig=np.nanmean(absr[i-14:i],axis=0)*F
        op=o[0]; hi=max(op,prev); lo=min(op,prev)
        tw=np.cumsum((h+l+c)/3)/np.arange(1,len(k)+1)
        pos=0; entry=None; dayret=1.0
        kk=list(k)
        def close_pos(px_raw,j):
            nonlocal pos,entry,dayret
            ex=px_raw*(1-pos*HS); rr=pos*(ex/entry-1)
            trades.append((d,rr,r)); dayret*=1+rr; pos=0
        for j in range(len(k)):
            e=k[j]+1  # bar end, in 5min units
            if e%6 not in (0,): 
                # decisions at HH:00 and HH:30 -> end minutes since 9:30 multiples of 30
                pass
            m=e*5
            if m%30!=0 or m<30 or j+1>=len(k): continue
            # 10:00..15:30 => m 30..360
            if m>360: continue
            ub=hi*(1+sig[e-1]); lb=lo*(1-sig[e-1])
            if sig[e-1]!=sig[e-1]: continue
            cl=c[j]; nxt=o[j+1]
            want=0
            if cl>ub: want=1
            elif cl<lb: want=-1
            if pos==0:
                if want!=0:
                    pos=want; entry=nxt*(1+pos*HS)
            elif want==-pos:
                close_pos(nxt,j); pos=want; entry=nxt*(1+pos*HS)
            else:
                stop = (cl<max(ub,tw[j])) if pos==1 else (cl>min(lb,tw[j]))
                if stop: close_pos(nxt,j)
        if pos!=0: close_pos(c[-1],len(k)-1)
        rows.append((d,dayret-1,r))
    return pd.DataFrame(rows,columns=['d','r','ratio']).set_index('d'),pd.DataFrame(trades,columns=['d','r','ratio'])
res={m:run(m) for m in ['base','var','ctrl']}
def stats(s,t,a,bb):
    s=s[(s.index>=a)&(s.index<bb)]; t=t[(t.d>=a)&(t.d<bb)]
    ann=s.r.mean()*252; sh=s.r.mean()/s.r.std()*np.sqrt(252)
    idx=pd.to_datetime(s.index); mon=s.r.groupby([idx.year,idx.month]).sum().min()
    eqc=(1+s.r).cumprod(); dd=(eqc/eqc.cummax()-1).min()
    return f"ann {ann*100:6.2f}% Sh {sh:5.2f} worstM {mon*100:6.2f}% MDD {dd*100:6.2f}% n {len(t):5d} mean/trade {t.r.mean()*1e4:6.2f}bp"
import datetime as dt
P=[('FULL',dt.date(2016,1,1),dt.date(2100,1,1)),('TEST22+',dt.date(2022,1,1),dt.date(2100,1,1)),('H1 16-20',dt.date(2016,1,1),dt.date(2021,1,1)),('H2 21-26',dt.date(2021,1,1),dt.date(2100,1,1))]
out=[]
out.append(f"days {nd}, first traded {days[14]}, last {days[-1]}")
for m in res:
    for n,a,bb in P: out.append(f"{m:5s} {n:9s} "+stats(*res[m],a,bb))
a=res['var'][0]; b0=res['base'][0]
df_=(a.r-b0.r); df_=df_[df_.index>=dt.date(2022,1,1)]
out.append(f"paired var-base TEST: mean {df_.mean()*1e4:.3f}bp/day t={df_.mean()/df_.std()*np.sqrt(len(df_)):.2f} n={len(df_)}")
c0=res['ctrl'][0]; dc=(c0.r-b0.r); dc=dc[dc.index>=dt.date(2022,1,1)]
out.append(f"paired ctrl-base TEST: t={dc.mean()/dc.std()*np.sqrt(len(dc)):.2f}")
t=res['base'][1].dropna()
for nm,a_,bb in [('2016-2021',dt.date(2016,1,1),dt.date(2022,1,1)),('2022-2026',dt.date(2022,1,1),dt.date(2100,1,1))]:
    x=t[(t.d>=a_)&(t.d<bb)].copy()
    x['q']=pd.qcut(x.ratio,3,labels=['low','mid','high'])
    g=x.groupby('q',observed=True).r.agg(['mean','count']); g['mean']*=1e4
    out.append(f"base per-trade bp by ratio tercile {nm}: "+"; ".join(f"{q} {r['mean']:.2f} (n={int(r['count'])})" for q,r in g.iterrows()))
open('RESULT_own.txt','w').write("\n".join(out)); print("\n".join(out))
