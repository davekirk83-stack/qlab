import pandas as pd, numpy as np
D='/home/claude/qlab/data_commod/'
def load(n):
    d=pd.read_csv(D+n+'.csv',parse_dates=['Date']).dropna(subset=['Close']).sort_values('Date').drop_duplicates('Date')
    d=d[d.Close>0].reset_index(drop=True)
    d['ym']=d.Date.dt.to_period('M'); d['bd']=d.groupby('ym').cumcount()+1
    d['r']=d.Close.pct_change()
    return d
def windows(d,a,b,sign):
    # entry close of session a, exit close of session b
    out=[]
    for ym,g in d.groupby('ym'):
        g=g.set_index('bd')
        if a not in g.index or b not in g.index: continue
        i0=g.loc[a]; i1=g.loc[b]
        span=(i1.Date-i0.Date).days
        inner=d.loc[(d.Date>i0.Date)&(d.Date<=i1.Date),'r']
        if span>9 or inner.abs().max()>0.12: continue
        ret=i1.Close/i0.Close-1
        out.append((ym,i1.Date,ret,sign*ret-0.0008))
    return pd.DataFrame(out,columns=['ym','end','gross','net'])
M=['WTI','BRENT','NATGAS','HEATOIL','GASOLINE']
data={m:load(m) for m in M}
def summ(w,label):
    t=w[w.end<'2013-01-01'].net; s=w[w.end>='2013-01-01'].net
    d5=w.net.sort_values().iloc[:-5].mean() if len(w)>5 else np.nan
    print(f"{label:18s} n={len(w):4d} mean={w.net.mean()*1e4:7.1f} hit={np.mean(w.net>0):.3f} train={t.mean()*1e4:7.1f}(n{len(t)}) test={s.mean()*1e4:7.1f}(n{len(s)}) drop5={d5*1e4:7.1f}")
def tstat(ws):
    a=pd.concat(ws).groupby('ym').net.mean()
    return a.mean()/(a.std(ddof=1)/np.sqrt(len(a))),len(a)
for name,(a,b,sg) in {'LEG1 short 4->9':(4,9,-1),'LEG2 long 9->14':(9,14,1)}.items():
    print('==',name); ws=[]
    for m in M:
        w=windows(data[m],a,b,sg); w['m']=m; ws.append(w); summ(w,m)
    p=pd.concat(ws); summ(p,'POOLED'); print(' monthly-block t, n months',tstat(ws))
    # pooled gross mean
    print(' pooled gross mean bp',p.gross.mean()*1e4)
# start positions, pooled test
print('== SHORT 5-session by start s, pooled TEST')
for s in range(2,21):
    ws=[windows(data[m],s-1,s+4,-1) for m in M]; p=pd.concat(ws); p=p[p.end>='2013-01-01']
    print(s,len(p),round(p.net.mean()*1e4,1))
# roll gaps
print('== roll gap check')
for m in M:
    d=data[m]; x=d.dropna(subset=['r']).copy(); x['a']=x.r.abs(); top=x.nlargest(20,'a')
    print(m,'top20 bd:',sorted(top.bd.tolist()),'dom:',sorted(top.Date.dt.day.tolist()))
    # mean daily return by business-day, and in sessions 5-9
    print('  frac top20 in bd5-9 (sessions 5..9):',np.mean((top.bd>=5)&(top.bd<=9)),'expected ~',np.mean((x.bd>=5)&(x.bd<=9)).round(2))
    print('  top5:',[(str(r.Date.date()),round(r.r,3),r.bd) for r in top.head(5).itertuples()])
    # sessions 5..9 daily returns mean log by bd
    byb=x.groupby('bd').r.mean()*1e4
    print('  mean daily ret bp by bd 1..22:',byb.round(0).loc[1:22].tolist())
    # excluding abs>5% days
    y=x[x.a<0.05]; print('  mean ret bd5-9 sum, all days vs <5% days (bp/day*5):',round(x[(x.bd>=5)&(x.bd<=9)].r.mean()*5e4,1),round(y[(y.bd>=5)&(y.bd<=9)].r.mean()*5e4,1))
# ETFs
print('== ETFs long gross')
F=['USO','UNG','UGA','DBO','BNO','DBE','DBC']
fd={f:load('ETF_'+f) for f in F}
rows=[]
for s in range(2,20):
    ws=[]
    for f in F:
        w=windows(fd[f],s-1,s+4,1); ws.append(w)
    p=pd.concat(ws); rows.append((s,len(p),round(p.gross.mean()*1e4,1)))
print(rows)
for f in F:
    w=windows(fd[f],4,9,1)
    print(f,'n',len(w),'pre2016',round(w[w.end<'2016-01-01'].gross.mean()*1e4,1),len(w[w.end<'2016-01-01']),'post',round(w[w.end>='2016-01-01'].gross.mean()*1e4,1),len(w[w.end>='2016-01-01']),'first',fd[f].Date.iloc[0].date())
