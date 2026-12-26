import pandas as pd,numpy as np,json,os
D='/home/claude/qlab/data_poly/'
def load(f):
    m=pd.read_csv(D+f)
    m['endt']=pd.to_datetime(m.end,utc=True,errors='coerce')
    m['clt']=pd.to_datetime(m.closed,utc=True,errors='coerce')
    return m
def hist(cid):
    p=D+'hist/%s.json'%cid
    if not os.path.exists(p): return None
    h=json.load(open(p))
    return np.array(h,float) if h else None
def build(m,H):
    rows=[];drop={'nohist':0,'noend':0,'noyes':0,'nobucket':0,'stale>1.5d':0,'closed':0,'outside_band':0}
    for r in m.itertuples():
        if pd.isna(r.yes): drop['noyes']+=1;continue
        if pd.isna(r.endt): drop['noend']+=1;continue
        h=hist(r.cid)
        if h is None: drop['nohist']+=1;continue
        tgt=r.endt.timestamp()-H*86400
        k=np.searchsorted(h[:,0],tgt,side='right')-1
        if k<0: drop['nobucket']+=1;continue
        ts,p=h[k]
        if tgt-ts>1.5*86400: drop['stale>1.5d']+=1;continue
        if pd.notna(r.clt) and not ts<r.clt.timestamp(): drop['closed']+=1;continue
        if not(0.02<=p<=0.98): drop['outside_band']+=1;continue
        rows.append((r.cid,r.event,r.endt,p,int(r.yes)))
    return pd.DataFrame(rows,columns=['cid','event','end','p','yes']),drop
def stats(x,c):
    return x
def run(df,rule,c):
    if rule=='P1': s=df[(df.p>=.02)&(df.p<=.10)].copy();s['cost']=1-s.p+c;s['pay']=1-s.yes
    else: s=df[(df.p>=.90)&(df.p<=.98)].copy();s['cost']=s.p+c;s['pay']=s.yes
    s['r']=s.pay/s.cost-1;s['ev']=(s.pay-s.cost)*100
    return s
def summ(s):
    n=len(s)
    if n==0:return dict(n=0)
    tr=s[s.end<pd.Timestamp('2025-10-01',tz='UTC')];te=s[s.end>=pd.Timestamp('2025-10-01',tz='UTC')]
    d5=s.r.sort_values().iloc[5:].mean() if n>5 else np.nan
    g=s.groupby(s.event.fillna(s.cid)).r.mean();ne=len(g)
    t=g.mean()/(g.std(ddof=1)/np.sqrt(ne)) if ne>1 else np.nan
    return dict(n=n,mean=100*s.r.mean(),ev=s.ev.mean(),win=s.pay.mean(),trn=len(tr),tr=100*tr.r.mean() if len(tr) else np.nan,ten=len(te),te=100*te.r.mean() if len(te) else np.nan,d5=100*d5,nev=ne,t=t)
def calib(df):
    b=pd.cut(df.p,np.linspace(.02,.98,11),include_lowest=True)
    g=df.groupby(b,observed=True).agg(n=('p','size'),mp=('p','mean'),win=('yes','mean'))
    return g.round(4)
pd.set_option('display.width',200)
for f,name in [('markets.csv','PRIMARY'),('markets_confirm.csv','CONFIRM')]:
    m=load(f);print('\n=====',name,len(m),'rows; missing end',m.endt.isna().sum())
    for H in (30,7):
        df,drop=build(m,H);print('\n--',name,'H=%d'%H,'kept',len(df),'drops',drop)
        for rule in ('P1','P2'):
            for c in (.01,0,.02):
                print(name,'H',H,rule,'c',c,{k:(round(v,3) if isinstance(v,float) else v) for k,v in summ(run(df,rule,c)).items()})
        print('calibration');print(calib(df))
