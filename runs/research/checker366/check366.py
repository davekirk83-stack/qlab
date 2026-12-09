import pandas as pd, numpy as np
NY='America/New_York'; COST=1.5
def load_alp(sym):
    d=pd.read_csv(f'data_alpaca/{sym}_5m.csv.gz',parse_dates=['ts']); d['ny']=d.ts.dt.tz_convert(NY); return d
def load_duk(sym):
    a=pd.read_csv(f'data_dukas/{sym}_1m.csv.gz',parse_dates=['ts']); b=pd.read_csv(f'data_dukas/{sym}_fill_1m.csv.gz',parse_dates=['ts'])
    d=pd.concat([a,b]).drop_duplicates('ts').sort_values('ts'); d['ny']=d.ts.dt.tz_localize('UTC').dt.tz_convert(NY); return d
def index(d):
    d=d.copy(); d['date']=d.ny.dt.date; d['mod']=d.ny.dt.hour*60+d.ny.dt.minute
    return d.set_index(['date','mod'])
def calendar():
    q=index(load_alp('QQQ')); cal=set(); odd=[]
    for dt in sorted(set(q.index.get_level_values(0))):
        if pd.Timestamp(dt).weekday()>=5: continue
        try:
            if q.at[(dt,955),'vol']>0.15*q.at[(dt,570),'vol']: cal.add(dt)
            else: odd.append(dt)
        except KeyError: odd.append(dt)
    return cal,odd
def pxs(t,step,conv,kind):
    """dict (date,T)->price at clock time T. conv='start': stamps are bar start; price at T = close of bar starting T-step (kind close) or open of bar starting T (kind open).
       conv='end': stamps are bar end; price at T = close of bar stamped T, or open = close of bar stamped T-step approx (use open of bar stamped T+step)."""
    if conv=='start' and kind=='close': return t['close'].rename(lambda x:x,level=0), -step
    raise
def trades(t,step,cal,T_e,T_x,conv='start',kind='close',sigclose=960):
    cl=t['close']; op=t['open']
    def P(dt,T,k):
        try:
            if conv=='start': return cl.at[(dt,T-step)] if k=='close' else op.at[(dt,T)]
            else: return cl.at[(dt,T)] if k=='close' else op.at[(dt,T+step)]
        except KeyError: return np.nan
    days=sorted(d for d in set(t.index.get_level_values(0)) if d in cal)
    rows=[];prev=None;pd_=None
    for dt in days:
        if prev is not None and (pd.Timestamp(dt)-pd.Timestamp(pd_)).days<=5:
            pe=P(dt,T_e,kind); px=P(dt,T_x,kind)
            rows.append((dt,prev,pe,px))
        pc=P(dt,960,kind)  # prior regular close (same price convention)
        prev=pc if not np.isnan(pc) else None; pd_=dt
    r=pd.DataFrame(rows,columns=['date','pc','pe','px'])
    r['ok']=r[['pc','pe','px']].notna().all(axis=1)
    r=r[r.ok].copy(); r['r']=r.pe/r.pc-1; r['mv']=r.px/r.pe-1; return r
def tier(r,k):
    s=r[r.r.abs()>=k].copy() if k>0 else r[r.r!=0].copy()
    s['g']=np.sign(s.r)*s.mv*1e4; s['n']=s.g-COST; s['year']=pd.to_datetime(s.date).dt.year; return s
def summ(s):
    if len(s)<3: return f"n={len(s)}"
    t=s.n.mean()/(s.n.std(ddof=1)/np.sqrt(len(s)))
    return f"n={len(s):4d} gross={s.g.mean():6.2f} net={s.n.mean():6.2f} t={t:5.2f} hit={(s.n>0).mean()*100:4.1f}%"
def report(name,r,split,ks=(0,0.005,0.01,0.015),yrs=True):
    print(f"== {name} days={len(r)}")
    for k in ks:
        s=tier(r,k); d=pd.to_datetime(s.date); tr=s[d<split]; te=s[d>=split]
        print(f" k={k*100:.1f}% TRAIN {summ(tr)} | TEST {summ(te)}")
        if k==0.01 and yrs: print("    TEST by year net(n):",{int(y):(round(g.n.mean(),2),len(g)) for y,g in te.groupby('year')})
if __name__=='__main__':
    cal,odd=calendar(); print('cal days',len(cal),'odd',len(odd))
    srcs=[('QQQ',index(load_alp('QQQ')),5,pd.Timestamp('2024-01-01')),('SPY',index(load_alp('SPY')),5,pd.Timestamp('2024-01-01')),
          ('USATECH',index(load_duk('USATECHIDXUSD')),1,pd.Timestamp('2024-01-01')),('USA500',index(load_duk('USA500IDXUSD')),1,pd.Timestamp('2024-01-01'))]
    for nm,t,step,sp in srcs:
        print('\n######',nm)
        r=trades(t,step,cal,930,960); report(nm+' MAIN 15:30->16:00 start-conv close',r,sp)
        p=trades(t,step,cal,660,690); report(nm+' PLACEBO 11:00->11:30',p,sp,ks=(0.01,),yrs=True)
        p.to_pickle(f'runs/research/checker366/{nm}_placebo.pkl'); r.to_pickle(f'runs/research/checker366/{nm}_main.pkl')
        # robustness (2)
        print('-- robustness k=1% TEST')
        for lab,kw in [('stamp=END conv',dict(conv='end')),('open-of-bar prices (open of 15:30 bar -> open of 16:00 bar)',dict(kind='open')),]:
            rr=trades(t,step,cal,930,960,**kw); s=tier(rr,0.01); te=s[pd.to_datetime(s.date)>=sp]; tr=s[pd.to_datetime(s.date)<sp]
            print(f'  {lab}: TRAIN {summ(tr)} | TEST {summ(te)}')
        # exit at 15:59 bar close (last trade before 16:00 => 15:55-> for 5m use bar 15:50 close =15:55)
        if step==1:
            rr=trades(t,step,cal,930,959); s=tier(rr,0.01); te=s[pd.to_datetime(s.date)>=sp]; print('  exit 15:59 (close of 15:58 bar):',summ(te))
        else:
            rr=trades(t,step,cal,930,955); s=tier(rr,0.01); te=s[pd.to_datetime(s.date)>=sp]; print('  exit 15:55 (close of 15:50 bar), prev-close still 16:00:',summ(te))
