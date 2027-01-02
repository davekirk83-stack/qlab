import pandas as pd, numpy as np, glob, datetime as dt, sys
D='/home/claude/qlab/'
fs=sorted(glob.glob(D+'data_dukas/JPNIDXJPY_20*_1m.csv.gz'))
parts=[pd.read_csv(f,usecols=['ts','open','high','low','close','vol']) for f in fs]
fill=pd.read_csv(D+'data_dukas/JPNIDXJPY_fill_1m.csv.gz',usecols=['ts','open','high','low','close','vol'])
main=pd.concat(parts); main['src']=0; fill['src']=1
df=pd.concat([main,fill]); df['ts']=pd.to_datetime(df['ts'])
df=df.sort_values(['ts','src']).drop_duplicates('ts',keep='first').set_index('ts')
print('bars',len(df),'main',len(main),'fill used',(df.src==1).sum(),df.index.min(),df.index.max())
day=pd.read_csv(D+'data_daily/N225.csv',index_col=0)
tdays=sorted(set(pd.to_datetime(day.index,utc=True).tz_localize(None).normalize()))
tset=set(tdays); tarr=np.array(tdays,dtype='datetime64[ns]')
print('TSE days',len(tdays),tdays[0],tdays[-1])
last=df.index.max().normalize()
# SQ days
def second_friday(y,m):
    d=pd.Timestamp(y,m,1); d+=pd.Timedelta(days=(4-d.weekday())%7); return d+pd.Timedelta(days=7)
sq={}
for y in range(2013,2027):
    for m in range(1,13):
        f=second_friday(y,m)
        if f>pd.Timestamp(2026,11,30): continue
        d=f
        while d not in tset: d-=pd.Timedelta(days=1)
        sq[d]=(m in (3,6,9,12), f)
def run(d,mode='strict',exit_t='02:24'):
    """returns gross bp (long-direction-adjusted i.e. fade) or reason"""
    day0=d
    ref_w=df.loc[day0-pd.Timedelta(hours=1):day0-pd.Timedelta(minutes=1)]
    sig_t=day0+pd.Timedelta(minutes=4); ent_t=day0+pd.Timedelta(minutes=5)
    ex_t=day0+pd.Timedelta(hours=int(exit_t[:2]),minutes=int(exit_t[3:]))
    if mode=='strict':
        if len(ref_w)==0: return 'noref'
        ref=ref_w.close.iloc[-1]
        if sig_t not in df.index: return 'nosig'
        if ent_t not in df.index: return 'noent'
        if ex_t not in df.index: return 'noexit'
        sig=df.at[sig_t,'close']; ent=df.at[ent_t,'open']; ex=df.at[ex_t,'close']
    else:
        if len(ref_w)==0: return 'noref'
        ref=ref_w.close.iloc[-1]
        a=df.loc[day0:sig_t]
        if len(a)==0: return 'nosig'
        sig=a.close.iloc[-1]
        b=df.loc[ent_t:ent_t+pd.Timedelta(minutes=3)]
        if len(b)==0: return 'noent'
        ent=b.open.iloc[0]
        c=df.loc[ex_t-pd.Timedelta(minutes=10):ex_t]
        if len(c)==0: return 'noexit'
        ex=c.close.iloc[-1]
    s=sig-ref
    if s==0: return 'zero'
    return -np.sign(s)*(ex/ent-1)*1e4
def stats(x,cost=5):
    x=np.array(x)-cost
    n=len(x)
    if n<2: return (n,)
    m=x.mean(); t=m/(x.std(ddof=1)/np.sqrt(n))
    return n,round(m,2),round(t,2),round((x>0).mean()*100,1),round(x.min(),1)
def collect(days,**kw):
    out=[];skip={}
    for d in days:
        r=run(d,**kw)
        if isinstance(r,str): skip.setdefault(r,[]).append(d.date())
        else: out.append((d,r))
    return out,skip
def tab(name,res):
    tr=[r for d,r in res if d.year<=2019]; te=[r for d,r in res if d.year>=2020]
    print(f'{name:28s} ALL',stats([r for d,r in res]),'\n'+' '*28,'TRAIN',stats(tr),'\n'+' '*28,'TEST ',stats(te))
if __name__=='__main__':
    for mode in ['strict','asof']:
        print('=========',mode)
        majd=[d for d,(mj,f) in sq.items() if mj]; alld=list(sq)
        rM,sk=collect(majd,mode=mode); rA,skA=collect(alld,mode=mode)
        tab('MAJOR',rM); tab('ALL12',rA)
        print('skips major',{k:[str(x) for x in v] for k,v in sk.items()})
        print('skips all12',{k:len(v) for k,v in skA.items()})
        if mode=='strict':
            print('by-year major:');
            for y in range(2013,2027):
                x=[r-5 for d,r in rM if d.year==y]; print(y,len(x),round(np.mean(x),1) if x else None)
            for c in (3,8): print('cost',c,'major all',stats([r for d,r in rM],c),'test',stats([r for d,r in rM if d.year>=2020],c))
        sqset=set(sq)
        rng=[d for d in tdays if pd.Timestamp('2013-01-01')<=d<=pd.Timestamp('2026-11-30')]
        oth=[d for d in rng if d not in sqset]
        fri=[d for d in oth if d.weekday()==4]
        rO,skO=collect(oth,mode=mode); rF,skF=collect(fri,mode=mode)
        tab('CONTROL other days',rO); tab('CONTROL other Fridays',rF)
        print('ctrl skips',{k:len(v) for k,v in skO.items()})
