import pandas as pd, numpy as np
R='/home/claude/qlab/'
def st(x):
    x=np.array(x,float);n=len(x)
    if n<2: return f"n={n}"
    return f"n={n:3d} net={x.mean():7.1f}bp hit={np.mean(x>0)*100:4.0f}% t={x.mean()/(x.std(ddof=1)/np.sqrt(n)):5.2f}"
# ---- A
spx=pd.read_csv(R+'data_hist/SPX_yahoo.csv',parse_dates=['Date']).set_index('Date').Close
def load(f):
    d=pd.read_csv(R+f'data_daily/{f}.csv',index_col=0,parse_dates=True).close
    d.index=d.index.tz_localize(None).normalize(); return d
mk={'SPX':spx,'NDX':load('NDX'),'DAX':load('DAX')}
def legs(px,months,tdates):
    d=px.index; lp=np.log(px.values); out=[]
    for y in range(d[0].year,2027):
        for m in months:
            t=pd.Timestamp(y,m,15)
            if tdates is None:
                i=d.searchsorted(t)  # next trading day on/after
            else: i=d.searchsorted(t)
            if i-3<0 or i+3>=len(d) or i>=len(d): continue
            if d[i]-t>pd.Timedelta(days=6): continue
            ent_d=d[i-3]; ent_u=d[i]
            out.append(('D',ent_d,-(lp[i]-lp[i-3])*1e4-0.9-1.9*3))
            out.append(('R',ent_u,(lp[i+3]-lp[i])*1e4-0.9-1.9*3))
    return out
def rep(name,out,periods):
    for leg in 'DR':
        for pn,(a,b) in periods.items():
            x=[v for l,e,v in out if l==leg and pd.Timestamp(a)<=e<=pd.Timestamp(b)]
            print(f"{name} {'DRAIN' if leg=='D' else 'REBND'} {pn:9s}",st(x))
P={'TRAIN':('1950-01-01','1999-12-31'),'TEST':('2000-01-01','2026-09-30'),'T2000-12':('2000-01-01','2012-12-31'),'T2013-26':('2013-01-01','2026-09-30')}
print("== TEST A SPX [months 4,6,9,12]"); rep('SPX',legs(spx,[4,6,9,12],None),P)
print("== placebo months 2,5,7,8,10,11 TEST"); rep('SPX-plc',legs(spx,[2,5,7,8,10,11],None),{'TEST':P['TEST']})
for n in ['NDX','DAX']:
    print('==',n); rep(n,legs(mk[n],[4,6,9,12],None),{'TEST':P['TEST']})
# ---- FX
fx={}
for p in ['EURUSD','GBPUSD','AUDUSD','USDJPY','USDCAD']:
    d=pd.read_csv(R+f'data_daily/{p}.csv',index_col=0,parse_dates=True).close
    idx=(d.index.tz_localize(None)+pd.Timedelta(hours=1)).normalize()
    s=pd.Series(d.values,idx); 
    dup=s.index.duplicated(keep='last').sum()
    wk=(s.index.dayofweek>=5).sum()
    print(p,'dups after shift',dup,'weekend dates',wk)
    s=s[~s.index.duplicated(keep='last')]; s=s[s.index.dayofweek<5]
    fx[p]=s
sign={'EURUSD':-1,'GBPUSD':-1,'AUDUSD':-1,'USDJPY':1,'USDCAD':1}  # long-USD sign
cal=fx['USDJPY'].index
def basket(i0,i1,perpair=False):
    a,b=cal[i0],cal[i1]; r={}
    for p,s in fx.items():
        if a in s.index and b in s.index: r[p]=sign[p]*(np.log(s[b])-np.log(s[a]))*1e4
    return r,(b-a).days
def qend_list(months):
    out=[]
    for y in range(2003,2027):
        for m in months:
            sub=cal[(cal.year==y)&(cal.month==m)]
            if len(sub)==0: continue
            i=cal.get_loc(sub[-1])
            if cal[i]>pd.Timestamp('2026-09-30'): continue
            out.append((y,m,i))
    return out
def trades(months,kind):
    res=[]
    for y,m,i in qend_list(months):
        if kind=='sq': i0,i1,side=i-5,i,1
        elif kind=='rel': i0,i1,side=i,i+3,-1
        elif kind=='short': i0,i1,side=i-5,i,-1
        if i1>=len(cal): continue
        r,cd=basket(i0,i1)
        if not r: continue
        net=np.mean([side*v-1.5-1.0*cd for v in r.values()])
        pp={p:side*v-1.5-1.0*cd for p,v in r.items()}
        res.append((cal[i0],y,m,net,len(r),pp))
    return res
def sel(tr,a,b,mon=None): return [t for t in tr if a<=t[0].year<=b and (mon is None or t[2]==mon)]
print("== TEST B")
for kind,nm in [('sq','SQUEEZE'),('rel','RELEASE')]:
    tr=trades([3,6,9,12],kind)
    for pn,(a,b) in {'TRAIN04-13':(2004,2013),'TEST14-26':(2014,2026),'H14-19':(2014,2019),'H20-26':(2020,2026)}.items():
        print(nm,pn,st([t[3] for t in sel(tr,a,b)]))
    for pn,(a,b) in {'TRAIN04-13':(2004,2013),'TEST14-26':(2014,2026)}.items():
        print(nm,'DEC',pn,st([t[3] for t in sel(tr,a,b,12)]))
print("== TEST C short")
tr=trades([3,6,9,12],'short')
for mon in [12,3,6,9]:
    for pn,(a,b) in ({'04-13':(2004,2013),'14-25':(2014,2025)} if mon==12 else {'04-13':(2004,2013),'14-26':(2014,2026)}).items():
        s=sel(tr,a,b,mon); x=[t[3] for t in s]
        print('SHORT month',mon,pn,st(x),'yrs+',sum(v>0 for v in x),'/',len(x),'npairs',sorted(set(t[4] for t in s)))
s=sel(tr,2004,2013,12)
print('per pair Dec 04-13:')
for p in fx:
    x=[t[5][p] for t in s if p in t[5]]; print(' ',p,st(x))
print('Dec yearly:',[(t[1],round(t[3],1)) for t in sel(tr,2004,2025,12)])
print("== diag")
for y in [2004,2010,2015,2020,2024,2025]:
    sub=cal[(cal.year==y)&(cal.month==12)]; print(y,'last',sub[-1].date(),'bars Dec23-31',[d.day for d in sub if d.day>=23], 'cal5back',cal[cal.get_loc(sub[-1])-5].date())
print('SPX Dec31 2025 / Dec 24,26 present', [d.date() for d in spx.index if d.year==2025 and d.month==12 and d.day>=22])
print('weekday gaps >4 days in cal', [(a.date()) for a,b in zip(cal[:-1],cal[1:]) if (b-a).days>4][:10])
for p,s in fx.items(): print(p,'first',s.index[0].date(),'zero-diff days',(s.diff()==0).sum())
